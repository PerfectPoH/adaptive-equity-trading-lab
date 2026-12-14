"""Financial identities and time-ordering checks for the public replay."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from dashboard.lab_dashboard_data import (
    PRICE_FILE,
    _factory_component_from_preview,
    _fill_workbench_exit,
    _ranked_entry_indices,
    _resolve_workbench_exit,
    build_workbench_manifest,
    load_csv,
    load_json,
)
from dashboard.studio_data import (
    REGIMES,
    ROOT,
    StudioOptions,
    _daily_streams,
    build_studio_data,
    read_inputs,
)
from dashboard.studio_export import render_report
from src.experiments.regime_portfolio_studio import _basket_parts
from src.risk.index_regime_classifier import validate_regime_predictiveness


@pytest.fixture(scope="module")
def studio():
    return build_studio_data()


def test_studio_covers_actual_dates_and_has_no_go_live_path(studio):
    assert studio["provider_query_performed"] is studio["promotion_allowed"] is False
    assert studio["trainingEnd"] < studio["cutoff"] <= studio["days"][0]
    assert studio["days"][-1] == studio["end"]
    assert studio["days"] == sorted(set(studio["days"]))
    assert all(len(checksum) == 64 for checksum in studio["hashes"].values())
    assert len(studio["days"]) == len(studio["regimes"]) == 249
    assert len(studio["symbols"]) == 6 and studio["sessions"] == 1002
    assert [s["fee"] for s in studio["scenarios"]] == [0, 100, 375]


def test_daily_paths_match_independent_reconstruction(studio):
    for scenario in studio["scenarios"]:
        trial = scenario["trial"]
        assert trial["promotion_allowed"] is False
        assert trial["pool"]["components_after_dedup"] == len(scenario["catalog"]) == 12
        assert trial["pool"]["unmapped_periods"] == 0
        frame = pd.DataFrame({r["key"]: r["returns"] for r in scenario["catalog"]})
        weights = pd.DataFrame(scenario["baskets"]).T.reindex(columns=frame.columns).fillna(0.0)
        assert np.all(weights.sum(axis=1) <= 1 + 1e-10)
        routed = (frame.to_numpy() * weights.loc[studio["regimes"]].to_numpy()).sum(axis=1)
        expected = {
            "dynamic": routed,
            "static": frame.mean(axis=1),
            "top": frame[scenario["top"]].mean(axis=1),
            "blend": frame @ weights.mean(axis=0),
            "budget": frame.mean(axis=1) * weights.loc[studio["regimes"]].sum(axis=1).to_numpy(),
        }
        for key, daily in expected.items():
            wealth = np.cumprod(1 + np.asarray(daily))
            np.testing.assert_allclose(scenario["paths"][key], wealth - 1, atol=1e-12)
            peak = np.maximum.accumulate(np.r_[1.0, wealth])[1:]
            assert scenario["drawdowns"][key] == pytest.approx((wealth / peak - 1).min())
        perm = trial["permutation"]
        assert perm["n"] == len(perm["totals"]) == 200
        assert perm["p_value"] == pytest.approx((perm["exceedances"] + 1) / 201)
        assert trial["config"]["vol_normalize"] is False


def test_costs_only_charge_orders_and_do_not_create_trades(studio):
    free, paid, high = studio["scenarios"]
    for a, b, c in zip(free["catalog"], paid["catalog"], high["catalog"]):
        assert a["entries"] == b["entries"] == c["entries"]
        assert a["total"] >= b["total"] >= c["total"]
        diff = np.subtract(a["returns"], b["returns"])
        np.testing.assert_allclose(np.subtract(a["returns"], c["returns"]), 3.75 * diff, atol=1e-14)
        assert np.all(diff >= -1e-14)


def test_later_prices_never_change_signals_returns_or_orders_already_known():
    panel, _ = read_inputs()
    split = 500
    short, long = _daily_streams(panel.iloc[:split]), _daily_streams(panel)
    assert set(short) == set(long)
    for k in long:
        for field in ("gross", "turnover", "entries", "active"):
            np.testing.assert_allclose(short[k][field], long[k][field][:split])
    signal = pd.Series(np.random.default_rng(42).standard_normal(600))
    initial = _ranked_entry_indices(signal[:300], 299, largest=True, limit=90)
    signal.iloc[299:] = 9999
    full = _ranked_entry_indices(signal, 599, largest=True, limit=90)
    assert initial == [i for i in full if i < 300]


def test_prior_signal_next_close_and_half_fee_per_side(monkeypatch):
    from dashboard.studio_data import CAUSAL_SIGNALS

    panel = pd.DataFrame({"TEST": [10, 20, 40, 60, 90, 90, 90, 45, 50]})
    monkeypatch.setitem(CAUSAL_SIGNALS, "Momentum", lambda data: pd.Series([False, True] + [False] * 7))
    series = _daily_streams(panel)["MOM-05"]
    assert np.flatnonzero(series["entries"]).tolist() == [2]
    assert series["turnover"].tolist() == [0, 0, 0.5, 0, 0, 0, 0, 0.5, 0]
    assert series["gross"].tolist() == [0, 0, 0, 0.5, 0.5, 0, 0, -0.5, 0]


def test_reduce_posture_retains_cash_even_when_only_one_asset_is_alive():
    frame = pd.DataFrame({"a": [0.1, 0.1, np.nan], "b": [0.1, np.nan, np.nan]})
    parts = _basket_parts(frame, {"a": 0.25, "b": 0.25})
    assert parts.sum(axis=1).tolist() == pytest.approx([0.05, 0.05, 0.0])


def test_no_ex_post_trade_appears_at_entry():
    manifest = build_workbench_manifest(
        name="Settlement", template="Momentum", universe="expanded local research sandbox",
        holding_period_days=5, cost_bps=100, allow_provider_query=False,
    )
    trade = {"entry_date": "2024-12-30", "exit_date": "2025-01-08", "net_return": 0.12}
    component = _factory_component_from_preview(manifest, {"trade_rows": [trade]})
    assert component["inline_returns"] == [{"period": "2025-01-08", "net_return": 0.12}]


@pytest.mark.parametrize("opening,reason,fill", [(100, "stop_loss", 90), (85, "stop_loss", 85), (125, "take_profit", 125)])
def test_risk_box_honours_gaps_and_stop_precedence(opening, reason, fill):
    rows = pd.DataFrame({"open": [100, opening], "low": [98, 80], "high": [102, 130], "close": [100, 107]})
    manifest = {"template": "Custom Rule Builder", "custom_rules": {
        "exit_policy": "risk_box", "stop_loss_pct": 10, "take_profit_pct": 20,
    }}
    exit_index, actual = _resolve_workbench_exit(rows, 0, 1, manifest)
    assert actual == reason
    assert _fill_workbench_exit(rows, 0, exit_index, actual, manifest) == pytest.approx(fill)


def test_forward_window_never_crosses_regime_test_boundary():
    n, horizon = 180, 10
    frame = pd.DataFrame({
        "regime": np.resize(["A", "B", "C"], n), "log_return": np.random.default_rng(7).normal(size=n)
    }, index=pd.bdate_range("2020-01-01", periods=n))
    first = validate_regime_predictiveness(frame, forward_horizon=horizon, train_fraction=0.6)
    boundary = int((n - horizon) * 0.6)
    frame.iloc[boundary:, frame.columns.get_loc("log_return")] += 10.0
    second = validate_regime_predictiveness(frame, forward_horizon=horizon, train_fraction=0.6)
    pd.testing.assert_frame_equal(first.train_per_regime, second.train_per_regime)
    assert first.train_split_idx == boundary - horizon
    assert not first.test_per_regime.equals(second.test_per_regime)


def test_missing_panels_unknown_symbols_and_impossible_splits_are_observable(tmp_path):
    with pytest.raises(ValueError, match="price panel"):
        read_inputs(tmp_path)
    with pytest.raises(ValueError, match="Unknown symbols"):
        read_inputs(ROOT, ("UNKNOWN",))
    with pytest.raises(ValueError, match="cutoff"):
        build_studio_data(options=StudioOptions(cutoff="2099-01-01"))
    with pytest.raises(ValueError, match="Costs"):
        StudioOptions(costs=(-10, 250))


def test_input_validation_rejects_duplicate_days_and_partial_panels(tmp_path):
    for relative in (PRICE_FILE, REGIMES):
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).write_bytes((ROOT / relative).read_bytes())
    prices = pd.read_csv(tmp_path / PRICE_FILE)
    pd.concat([prices, prices.iloc[[0]]]).to_csv(tmp_path / PRICE_FILE, index=False)
    with pytest.raises(ValueError, match="duplicate"):
        read_inputs(tmp_path)
    prices.iloc[1:].to_csv(tmp_path / PRICE_FILE, index=False)
    with pytest.raises(ValueError, match="complete"):
        read_inputs(tmp_path)


def test_legacy_encodings_and_empty_reports_are_supported(tmp_path: Path):
    report = tmp_path / "report.json"
    report.write_text('{"metric": NaN, "count": 3}', encoding="utf-16")
    assert load_json(report) == {"metric": None, "count": 3}
    empty = tmp_path / "empty.csv"
    empty.touch()
    assert load_csv(empty).empty


def test_export_contains_data_as_json_and_no_external_assets(studio):
    payload = {**studio, "probe": "</script><script>window.untrusted=true</script>"}
    html = render_report(payload)
    assert '<script src=' not in html and '<link rel="stylesheet"' not in html
    assert "</script><script>window.untrusted" not in html
    embedded = html.split('<script id="data" type="application/json">')[1].split("</script>")[0]
    assert json.loads(embedded) == payload


def test_archived_text_rules_keep_commas_without_silently_repairing_numbers(tmp_path):
    rule = tmp_path / "decision_rule.csv"
    rule.write_text("decision_item,rule\na,Hold, check, then verify.\n", encoding="utf-8")
    assert load_csv(rule).to_dict("records") == [{"decision_item": "a", "rule": "Hold, check, then verify."}]
    rule.write_text("decision_item,rule\na\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Incomplete"):
        load_csv(rule)
    prices = tmp_path / "prices.csv"
    prices.write_text("day,close\nx,1\ny,2,3\n", encoding="utf-8")
    with pytest.raises(pd.errors.ParserError):
        load_csv(prices)


def test_daily_lag_requires_calendar_coverage(tmp_path):
    for relative in (PRICE_FILE, REGIMES):
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).write_bytes((ROOT / relative).read_bytes())
    history = pd.read_csv(tmp_path / REGIMES)
    history.loc[history["date"] != "2025-01-02"].to_csv(tmp_path / REGIMES, index=False)
    with pytest.raises(ValueError, match="Missing market regime"):
        read_inputs(tmp_path)


def test_custom_universe_and_split_are_honoured():
    cfg = StudioOptions(cutoff="2024-07-01", symbols=("AEHR", "IWM"), costs=(75,), top_k=2, permutations=35)
    report = build_studio_data(options=cfg)
    assert report["symbols"] == ["AEHR", "IWM"]
    assert report["days"][0] >= cfg.cutoff
    assert report["trainingEnd"] < cfg.cutoff
    scenario, = report["scenarios"]
    assert scenario["fee"] == 75
    assert len(scenario["top"]) == 2
    assert scenario["trial"]["permutation"]["n"] == 35
    assert all(len(basket) <= 2 for basket in scenario["baskets"].values())
