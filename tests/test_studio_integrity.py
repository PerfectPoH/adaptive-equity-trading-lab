"""Small, deterministic counterexamples for the Studio audit."""

import json

import numpy as np
import pandas as pd
import pytest

from dashboard.lab_dashboard_data import _regime_label_by_period
from src.experiments.honest_baselines_trial import HonestBaselinesConfig, run_honest_baselines_trial
from src.experiments.regime_portfolio_studio import (
    component_strategy_family,
    compose_regime_switching_portfolio,
    regime_allowed_components,
    regime_label_by_period,
)
from src.experiments.studio_oos_validation import _capital_simulation, truncate_components
from src.experiments.workbench_portfolio_engine import (
    build_component_return_matrix,
    run_portfolio_diagnostic,
)


def stream(key, values, start="2024-01-01", template="Momentum", cost=100):
    return {
        "component_id": key,
        "template": template,
        "strategy_name": key,
        "decision": "DIAGNOSTIC",
        "trade_count": len(values),
        "net_return_sum": sum(values),
        "cost_bps": cost,
        "inline_returns": [
            {"period": day.date().isoformat(), "net_return": float(value)}
            for day, value in zip(pd.date_range(start, periods=len(values)), values)
        ],
    }


def fixtures(n=100):
    seq = np.arange(n)
    components = [
        stream("A", 0.001 + 0.005 * np.sin(seq)),
        stream("B", 0.002 + 0.004 * np.cos(seq), template="Mean Reversion"),
    ]
    routing = pd.DataFrame([
        {"regime_label": regime, "strategy_family": family, "posture": posture}
        for regime, family, posture in [
            ("UP", "Momentum", "ALLOW_PROXY"),
            ("UP", "Mean Reversion", "BLOCK"),
            ("DOWN", "Momentum", "BLOCK"),
            ("DOWN", "Mean Reversion", "ALLOW_PROXY"),
        ]
    ])
    history = pd.DataFrame({
        "date": pd.date_range("2024-01-01", periods=n),
        "regime_label": np.where(seq % 7 < 4, "UP", "DOWN"),
    })
    return components, routing, history


def trial(n=100, **kwargs):
    cfg = HonestBaselinesConfig(cutoff="2024-03-11", **kwargs)
    return run_honest_baselines_trial(*fixtures(n), config=cfg)


@pytest.mark.parametrize("lookup", [regime_label_by_period, _regime_label_by_period])
def test_no_backfill_from_future_for_early_or_invalid_dates(lookup):
    history = pd.DataFrame({"date": ["2024-02-01"], "regime_label": ["CRASH"]})
    periods = pd.Index(["2024-01-01", "bad", "2024-02-03"])
    labels = lookup(periods, history)
    assert labels == {"2024-01-01": "UNKNOWN", "bad": "UNKNOWN", "2024-02-03": "CRASH"}


def test_missing_router_and_unknown_templates_fail_closed():
    components, router, _ = fixtures()
    allowed, blocked = regime_allowed_components(components, pd.DataFrame(), "UP")
    assert allowed == [] and len(blocked) == 2
    assert component_strategy_family({"template": "Sector momentum"}) == "Momentum"
    assert component_strategy_family({"template": "Other"}) == "Unknown"
    assert not regime_allowed_components([stream("X", [0.1], template="Other")], router, "DOWN")[0]


def test_calendar_alignment_coalesces_iso_dates_and_drops_invalid_observations():
    component = stream("A", [0.01])
    component["inline_returns"].extend([
        {"period": "2024-01-01 15:30:00", "net_return": 0.02},
        {"period": "2024-02-30", "net_return": 3},
        {"period": "step-00001", "net_return": 1},
        {"period": "2024-01-02", "net_return": float("inf")},
        {"period": "2024-01-03", "net_return": None},
    ])
    matrix = build_component_return_matrix([component])
    assert matrix.index.tolist() == ["2024-01-01"]
    assert matrix.iloc[0, 0] == pytest.approx(0.03)
    with pytest.raises(ValueError, match="component_id"):
        build_component_return_matrix([component, component])


def test_settlement_and_training_metadata_are_cut_off_consistently(tmp_path):
    trades = tmp_path / "trades.csv"
    trades.write_text("entry_date,exit_date,net_return\n2024-01-01,2024-01-03,0.2\n"
                      "2024-01-04,2024-01-08,-0.5\n", encoding="utf-8")
    component = {**stream("T", []), "trade_list_path": str(trades),
                 "net_return_sum": -0.3, "trade_count": 2, "decision": "REJECTED_AFTER_TEST"}
    training, = truncate_components([component], pd.Timestamp("2024-01-05"))
    assert training["inline_returns"] == [{"period": "2024-01-03", "net_return": 0.2}]
    assert training["trade_count"] == 1
    assert training["net_return_sum"] == pytest.approx(0.2)
    assert "REJECTED" not in training["decision"]


def test_drawdown_includes_starting_capital_and_is_relative_to_peak():
    values = [-0.10, 0.40, -0.20]
    components = [stream("A", values)]
    basket = {"R": {"weights": {"A": 1.0}}}
    history = pd.DataFrame({"date": ["2023-12-30"], "regime_label": ["R"]})
    report = compose_regime_switching_portfolio(components, basket, history)
    assert list(report["curves"]["dynamic_drawdown"]) == pytest.approx([-0.1, 0, -0.2])
    assert run_portfolio_diagnostic(components, max_component_weight=1.0)["summary"]["max_drawdown"] == pytest.approx(-0.2)
    assert _capital_simulation(pd.Series([-0.1]), 1, 0.5)["max_drawdown_pct"] == pytest.approx(-10)


def test_contributions_respect_available_weights():
    components = [stream("A", [0.1, 0.2]), stream("B", [0.1], start="2024-01-02")]
    diagnostic = run_portfolio_diagnostic(components)
    parts = {r["component_id"]: r["contribution"] for r in diagnostic["contribution"]}
    assert parts == pytest.approx({"A": 0.2, "B": 0.05})


@pytest.mark.parametrize("n", [70, 71, 72])
def test_insufficient_verification_history_does_not_produce_evidence(n):
    result = trial(n)
    assert result["status"] == "INSUFFICIENT_OOS_PERIODS"
    assert result["promotion_allowed"] is False
    assert result["permutation"]["p_value"] is None
    json.dumps(result, allow_nan=False)


def test_verification_curves_and_numbers_share_the_same_experiment():
    report = trial()
    assert report["status"] == "HONEST_BASELINES_TRIAL_COMPLETE"
    assert report["promotion_allowed"] is False
    curves = report["curves"]
    assert len(curves) == 30
    assert curves[0]["period"] == "2024-03-11"
    assert curves[0]["regime"] == "DOWN"  # label at the previous close, not today's UP
    for series in ("dynamic_regime_routed", "static_cost_matched", "static_all_legacy",
                   "unconditional_top5", "membership_blend_static"):
        assert curves[-1][series] == pytest.approx(report["results"][series], abs=1e-6)
    assert report["permutation"]["n"] == 29  # all valid, non-zero circular offsets
    assert report["permutation"]["p_value"] >= 1 / 30 - 0.00005
    assert trial() == report
    json.dumps(report, allow_nan=False)


def test_oos_disagreement_does_not_change_training_deduplication():
    components, router, history = fixtures()
    clone = stream("Z", [r["net_return"] for r in components[0]["inline_returns"]])
    clone["inline_returns"][-1]["net_return"] = 0.25
    cfg = HonestBaselinesConfig(cutoff="2024-03-11")
    a = run_honest_baselines_trial(components, router, history, cfg)
    b = run_honest_baselines_trial([*components, clone], router, history, cfg)
    assert b["pool"]["duplicates_removed"] == 1
    assert a["results"] == b["results"]


def test_missing_comparator_never_passes_a_gate_and_parameters_are_checked():
    result = trial(cost_matched_max_bps=1)
    assert result["results"]["static_cost_matched"] is None
    assert result["gates"]["S1_beats_cost_matched_static"] is False
    for kwargs in ({"permutations": 0}, {"top_k": 0}, {"alpha": 1.2}):
        with pytest.raises(ValueError):
            trial(**kwargs)


def test_infeasible_caps_leave_cash_and_small_trade_sums_stay_additive():
    component = {**stream("T", [0.1, 0.1]), "return_kind": "trade_sum"}
    result = run_portfolio_diagnostic([component], max_component_weight=0.4)
    assert result["summary"]["cash_weight"] == pytest.approx(0.6)
    assert result["summary"]["aggregation_mode"] == "additive"
    assert result["summary"]["max_drawdown_pct"] is None
    assert result["equity_curve"][-1]["cumulative_net_return"] == pytest.approx(0.08)


def test_one_constant_regime_cannot_manufacture_timing_significance():
    components, matrix, labels = fixtures()
    labels["regime_label"] = "UP"
    result = run_honest_baselines_trial(components, matrix, labels, HonestBaselinesConfig(cutoff="2024-03-11"))
    assert result["permutation"]["p_value"] == 1
    assert result["gates"]["S3_permutation_significant"] is False


def test_training_only_metadata_is_frozen_after_a_late_shock():
    components, router, history = fixtures()
    cfg = HonestBaselinesConfig(cutoff="2024-03-11", top_k=1)
    first = run_honest_baselines_trial(components, router, history, cfg)
    components[0]["inline_returns"][-1]["net_return"] = 0.9
    second = run_honest_baselines_trial(components, router, history, cfg)
    for field in ("baskets_frozen", "volatility_scales", "unconditional_top5_ids"):
        assert first[field] == second[field]
    assert second["aggregation_mode"] == "additive"
