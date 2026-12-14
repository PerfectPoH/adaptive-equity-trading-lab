"""Assemble the public, offline daily replay from the checked-in panel.

Daily sleeves have explicit capital units. Legacy Workbench streams, which
can be sums of overlapping trades, are intentionally kept in a separate pool.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from dashboard.lab_dashboard_data import (
    FIVE_POINT_DIR,
    PRICE_FILE,
    load_csv,
    strategy_regime_router_payload,
)
from src.experiments.honest_baselines_trial import HonestBaselinesConfig, run_honest_baselines_trial
from src.experiments.stream_extension import CAUSAL_SIGNALS
from src.experiments.workbench_portfolio_engine import _drawdown


ROOT = Path(__file__).resolve().parents[1]
REGIMES = FIVE_POINT_DIR / "etf_largecap_regime_map.csv"
TEMPLATES = {"MOM": "Momentum", "REV": "Mean Reversion", "VOL": "LowVol Tradability"}
HORIZONS = (5, 20, 45, 90)
PROTOCOL = "daily-close-r2"


@dataclass(frozen=True)
class StudioOptions:
    cutoff: str = "2025-01-01"
    top_k: int = 5
    costs: tuple[int, ...] = (0, 100, 375)
    permutations: int = 200
    symbols: tuple[str, ...] = ()

    def __post_init__(self):
        if not self.costs or len(set(self.costs)) != len(self.costs):
            raise ValueError("Provide at least one distinct cost scenario")
        if not all(isinstance(v, int) and 0 <= v <= 1000 for v in self.costs):
            raise ValueError("Costs must be between 0 and 1,000 basis points")
        if not 1 <= self.top_k <= len(TEMPLATES) * len(HORIZONS):
            raise ValueError("Invalid basket size")
        if not 1 <= self.permutations <= 10000:
            raise ValueError("Invalid number of random shifts")


def _checksum(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_inputs(root: Path = ROOT, symbols: tuple[str, ...] = ()) -> tuple[pd.DataFrame, pd.DataFrame]:
    prices, history = load_csv(root / PRICE_FILE), load_csv(root / REGIMES)
    if prices.empty or not {"symbol", "date", "close"}.issubset(prices):
        raise ValueError(f"Missing price panel or required columns in {PRICE_FILE}")
    if history.empty or not {"symbol", "date", "regime_label"}.issubset(history):
        raise ValueError(f"Missing regime map or required columns in {REGIMES}")
    for frame in (prices, history):
        frame["date"] = pd.to_datetime(frame["date"], format="%Y-%m-%d", errors="coerce")
        if frame[["symbol", "date"]].isna().any().any() or frame.duplicated(["symbol", "date"]).any():
            raise ValueError("Invalid or duplicate symbol/date observations")
    if history["regime_label"].isna().any():
        raise ValueError("Missing regime labels")
    if symbols:
        if set(symbols) - set(prices["symbol"]):
            raise ValueError("Unknown symbols in the selected universe")
        prices = prices.loc[prices["symbol"].isin(symbols)]
    panel = prices.pivot(index="date", columns="symbol", values="close").sort_index()
    panel = panel.apply(pd.to_numeric, errors="coerce")
    if panel.empty or panel.isna().any().any() or not np.isfinite(panel).all().all() or (panel <= 0).any().any():
        raise ValueError("This replay needs a complete, positive close for each symbol and date")
    missing = panel.index[:-1].difference(pd.DatetimeIndex(history["date"].unique()))
    if len(missing):
        raise ValueError(f"Missing market regime observations for {len(missing)} price sessions")
    return panel, history.sort_values(["date", "symbol"])


def _daily_streams(panel: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """One position per symbol and sleeve, marked at every close.

    Signals observed through t are acted on at the close of t+1. The first
    price move credited is t+1 to t+2. Positions carry across the boundary
    unchanged. Missing future bars never cancel an entry retrospectively.
    """
    moves = panel.pct_change(fill_method=None).fillna(0.0).to_numpy()
    n, width = moves.shape
    streams = {}
    for family, template in TEMPLATES.items():
        signal = CAUSAL_SIGNALS[template]
        candidates = [
            np.flatnonzero(signal(pd.DataFrame({"Close": panel[s]})).shift(1, fill_value=False))
            for s in panel
        ]
        for holding in HORIZONS:
            active = np.zeros_like(moves, dtype=bool)
            orders = np.zeros_like(moves, dtype=np.int8)
            entries = np.zeros(n, dtype=int)
            for column, indices in enumerate(candidates):
                last_exit = -1
                for pos in indices:
                    if pos <= last_exit:
                        continue
                    last_exit = pos + holding
                    orders[pos, column] = 1
                    entries[pos] += 1
                    active[pos + 1:last_exit + 1, column] = True
                    if last_exit < n:
                        orders[last_exit, column] = 1
            streams[f"{family}-{holding:02d}"] = {
                "template": template,
                "holding": holding,
                "gross": (moves * active).sum(axis=1) / width,
                "turnover": orders.sum(axis=1) / (2 * width),
                "entries": entries,
                "active": active.mean(axis=1),
            }
    return streams


def _window(series: pd.Series) -> dict[str, Any]:
    equity = (1 + series).cumprod() - 1
    return {
        "total": float(equity.iloc[-1]),
        "drawdown": float(_drawdown(equity, "compounded").min()),
        "positive": int((series > 0).sum()),
        "negative": int((series < 0).sum()),
        "flat": int((series == 0).sum()),
    }


def _scenario(
    panel: pd.DataFrame,
    streams: dict[str, dict[str, Any]],
    router: pd.DataFrame,
    regimes: pd.DataFrame,
    options: StudioOptions,
    bps: int,
) -> dict[str, Any]:
    days = panel.index.strftime("%Y-%m-%d").tolist()
    cutoff = pd.Timestamp(options.cutoff)
    components = []
    catalog = []
    mask = panel.index >= cutoff
    if mask.sum() < 20 or (~mask).sum() < 60:
        raise ValueError("Choose a cutoff with at least 60 training and 20 evaluation sessions")
    for key, stream in streams.items():
        net = stream["gross"] - stream["turnover"] * (bps / 10000)
        if np.max(np.abs(net)) > 0.5:
            raise ValueError(f"Recheck the panel for extreme returns in {key}")
        components.append({
            "component_id": key,
            "strategy_name": key,
            "template": stream["template"],
            "cost_bps": bps,
            "inline_returns": [{"period": d, "net_return": float(v)} for d, v in zip(days, net)],
        })
        test = pd.Series(net[mask])
        train = pd.Series(net[~mask])
        catalog.append({
            "key": key,
            "template": stream["template"],
            "holding": stream["holding"],
            "entries": int(stream["entries"][mask].sum()),
            "exposure": float(stream["active"][mask].mean()),
            "returns": [float(x) for x in test],
            "trainSharpe": float(train.mean() / train.std()) if train.std() > 0 else None,
            **_window(test),
        })
    config = HonestBaselinesConfig(
        cutoff=options.cutoff, top_k=options.top_k, permutations=options.permutations,
        vol_normalize=False, cost_matched_max_bps=bps,
    )
    trial = run_honest_baselines_trial(components, router, regimes, config)
    if trial["status"] != "HONEST_BASELINES_TRIAL_COMPLETE":
        raise ValueError(f"Studio could not build a comparable test ({trial['status']})")
    if trial["aggregation_mode"] != "compounded" or len(trial["curves"]) != int(mask.sum()):
        raise ValueError("Replay coverage or units differ from the selected daily window")
    test = pd.DataFrame(trial["curves"]).set_index("period")
    lines = {
        "dynamic": "dynamic_regime_routed",
        "static": "static_cost_matched",
        "top": "unconditional_top5",
        "blend": "membership_blend_static",
        "budget": "equal_weight_same_budget",
    }
    paths = {key: test[col].tolist() for key, col in lines.items()}
    return {
        "fee": bps,
        "catalog": catalog,
        "paths": paths,
        "drawdowns": {key: trial["max_drawdown"][col] for key, col in lines.items()},
        "baskets": {key: row["weights"] for key, row in trial["baskets_frozen"].items()},
        "top": trial["unconditional_top5_ids"],
        "trial": {k: v for k, v in trial.items() if k not in ("curves", "baskets_frozen", "volatility_scales")},
        "regimes": test["regime"].tolist(),
        "days": test.index.tolist(),
    }


def build_studio_data(root: Path = ROOT, options: StudioOptions | None = None) -> dict[str, Any]:
    """Only derived series and reproducibility information enter the export."""
    cfg = options or StudioOptions()
    panel, history = read_inputs(root, cfg.symbols)
    # Construct the router from the specified rules, independent of which
    # labels happen to appear in, or after, the test window.
    router = strategy_regime_router_payload(pd.DataFrame())["matrix"]
    streams = _daily_streams(panel)
    scenarios = [_scenario(panel, streams, router, history, cfg, fee) for fee in cfg.costs]
    days, labels = scenarios[0]["days"], scenarios[0]["regimes"]
    for scenario in scenarios:
        if scenario.pop("days") != days or scenario.pop("regimes") != labels:
            raise ValueError("Mismatched scenario calendars")
    return {
        "protocol": PROTOCOL,
        "promotion_allowed": False,
        "provider_query_performed": False,
        "start": panel.index[0].date().isoformat(),
        "end": panel.index[-1].date().isoformat(),
        "trainingEnd": panel.index[panel.index < pd.Timestamp(cfg.cutoff)][-1].date().isoformat(),
        "cutoff": cfg.cutoff,
        "topK": cfg.top_k,
        "sessions": len(panel),
        "symbols": panel.columns.tolist(),
        "regimeSymbols": int(history["symbol"].nunique()),
        "hashes": {"prices": _checksum(root / PRICE_FILE), "regimes": _checksum(root / REGIMES)},
        "days": days,
        "regimes": labels,
        "scenarios": scenarios,
    }
