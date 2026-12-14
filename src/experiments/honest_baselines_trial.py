"""Out-of-sample comparison for the Studio (protocol revision 2).

The archived June trial used a different calendar and sampling scheme. See
docs/studio-audit.md for the differences. No strategy can be promoted here.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import sys
from typing import Any

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.experiments.regime_portfolio_studio import _basket_parts, regime_label_by_period
from src.experiments.studio_oos_validation import (
    OosConfig,
    _components_from_matrix,
    _vol_normalized_matrix,
    preregistered_rule_baskets,
)
from src.experiments.workbench_portfolio_engine import (
    COMPOUNDING_MAX_ABS_RETURN,
    _drawdown,
    _shared_curves,
    build_component_return_matrix,
)
from src.validation.deflated_sharpe import sample_sharpe_ratio


@dataclass(frozen=True)
class HonestBaselinesConfig:
    cutoff: str = "2025-01-01"
    top_k: int = 5
    cost_matched_max_bps: int = 100
    permutations: int = 200
    permutation_seed: int = 20260611
    alpha: float = 0.05
    min_in_sample_periods: int = 60
    min_oos_periods: int = 20
    vol_normalize: bool = True

    def __post_init__(self):
        if self.top_k < 1 or self.permutations < 1 or not 0 < self.alpha < 1:
            raise ValueError("Check top_k, permutations and alpha")
        if self.min_in_sample_periods < 2 or self.min_oos_periods < 3:
            raise ValueError("Need at least two training and three evaluation dates")
        if self.cost_matched_max_bps < 0 or self.permutation_seed < 0:
            raise ValueError("Cost limit and seed must be non-negative")
        day = pd.Timestamp(self.cutoff)
        if pd.isna(day) or day.tzinfo is not None or day != day.normalize():
            raise ValueError("Cutoff must be a calendar date")


def _unique_columns(training: pd.DataFrame) -> list[str]:
    """Duplicate tests include missingness and dates, never post-cutoff values."""
    return training.round(10).T.drop_duplicates(keep="first").index.tolist()


def dedup_components(
    components: list[dict[str, Any]], *, cutoff: str | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Return unique streams. Pass a boundary for in-sample comparisons."""
    matrix = build_component_return_matrix(components)
    if cutoff is not None:
        matrix = matrix.loc[pd.to_datetime(matrix.index) < pd.Timestamp(cutoff)]
    matrix = matrix.dropna(axis=1, how="all")
    ids = set(_unique_columns(matrix))
    kept = [c for c in components if str(c["component_id"]) in ids]
    return kept, len(matrix.columns) - len(ids)


def _permutation_totals(
    payoffs: pd.DataFrame, codes: np.ndarray, cfg: HonestBaselinesConfig, mode: str,
) -> np.ndarray:
    """Gather precomputed daily payoffs after distinct circular shifts."""
    n = len(codes)
    offsets = np.arange(1, n)
    if len(offsets) > cfg.permutations:
        rng = np.random.default_rng(cfg.permutation_seed)
        offsets = rng.choice(offsets, size=cfg.permutations, replace=False)
    grid = payoffs.to_numpy()
    days = np.arange(n)
    totals = []
    # Bound temporary memory even when all offsets are requested.
    for start in range(0, len(offsets), 128):
        shifted = codes[(days + offsets[start:start + 128, None]) % n]
        returns = grid[days, shifted]
        if mode == "compounded":
            totals.extend((1.0 + returns).prod(axis=1) - 1.0)
        else:
            totals.extend(returns.sum(axis=1))
    return np.asarray(totals)


def _membership_weights(baskets: dict[str, dict[str, Any]]) -> dict[str, float]:
    """Average the frozen baskets, including their uninvested cash."""
    weights: dict[str, float] = {}
    for basket in baskets.values():
        for key, weight in basket["weights"].items():
            weights[key] = weights.get(key, 0.0) + weight / len(baskets)
    return weights


def run_honest_baselines_trial(
    components: list[dict[str, Any]],
    router_matrix: pd.DataFrame,
    regime_map: pd.DataFrame,
    config: HonestBaselinesConfig | None = None,
) -> dict[str, Any]:
    cfg = config or HonestBaselinesConfig()
    cutoff = pd.Timestamp(cfg.cutoff)
    pool = {"submitted": len(components)}
    report = {
        "trial_id": "TRIAL-STUDIO-OOS-008-R2",
        "config": asdict(cfg),
        "pool": pool,
        "promotion_allowed": False,
        "provider_query_performed": False,
        "results": {},
        "curves": [],
        "permutation": {"n": 0, "p_value": None, "totals": []},
        "gates": {},
        "verdict": "INSUFFICIENT_EVIDENCE",
    }

    def blocked(status: str) -> dict[str, Any]:
        return {**report, "status": status}

    matrix = build_component_return_matrix(components)
    dates = pd.to_datetime(matrix.index)
    train = matrix.loc[dates < cutoff]
    if train.empty:
        return blocked("INSUFFICIENT_TRAINING_DATA")
    unique = _unique_columns(train)
    pool["duplicates_removed"] = matrix.shape[1] - len(unique)
    matrix = matrix[unique]
    scales = {}
    if cfg.vol_normalize:
        oos_cfg = OosConfig(cutoff=cfg.cutoff, min_in_sample_periods=cfg.min_in_sample_periods)
        matrix, scales, excluded = _vol_normalized_matrix(matrix, dates, cutoff, oos_cfg)
    else:
        invalid = (train[unique].count() < cfg.min_in_sample_periods) | ~(train[unique].std() > 0)
        excluded = invalid[invalid].index.tolist()
        matrix = matrix.drop(columns=excluded)
    matrix = matrix.dropna(how="all")
    pool.update(components_after_dedup=matrix.shape[1], vol_norm_excluded=len(excluded))
    if matrix.empty:
        return blocked("INSUFFICIENT_TRAINING_DATA")
    dates = pd.to_datetime(matrix.index)
    pre, oos = matrix.loc[dates < cutoff], matrix.loc[dates >= cutoff]
    pool.update(in_sample_periods=len(pre), oos_periods=len(oos))
    if len(oos) < cfg.min_oos_periods:
        return blocked("INSUFFICIENT_OOS_PERIODS")
    in_sample = _components_from_matrix(pre, components)
    baskets = preregistered_rule_baskets(
        in_sample, pre, router_matrix, top_k=cfg.top_k, min_periods=cfg.min_in_sample_periods,
    )
    regime_of = regime_label_by_period(oos.index, regime_map, prior_close=True)
    labels = [regime_of[str(day)] for day in oos.index]
    pool["unmapped_periods"] = sum(label not in baskets for label in labels)
    if not baskets or pool["unmapped_periods"]:
        return blocked("INCOMPLETE_REGIME_COVERAGE")
    # Freeze all choices before any OOS observations enter the calculations.
    ranked = sorted(pre, key=lambda key: sample_sharpe_ratio(pre[key].dropna()), reverse=True)
    top = ranked[:cfg.top_k]
    costs = {str(c["component_id"]): c.get("cost_bps") for c in components}
    cheap = [
        key for key in pre if costs[key] is not None
        and 0 <= float(costs[key]) <= cfg.cost_matched_max_bps
    ]
    pool["low_cost_components"] = len(cheap)
    membership_weights = _membership_weights(baskets)
    if not membership_weights or not any(baskets[label]["weights"] for label in labels):
        return blocked("NO_ROUTABLE_COMPONENTS")
    if not oos[top].notna().any().any() or not oos[list(membership_weights)].notna().any().any():
        return blocked("MISSING_OOS_OBSERVATIONS")
    payoffs = pd.DataFrame({
        label: _basket_parts(oos, basket["weights"]).sum(axis=1)
        for label, basket in baskets.items()
    })
    codes = payoffs.columns.get_indexer(labels)
    returns = pd.DataFrame({
        "dynamic_regime_routed": payoffs.to_numpy()[np.arange(len(oos)), codes],
        "static_all_legacy": oos.mean(axis=1),
        "unconditional_top5": oos[top].mean(axis=1),
        "membership_blend_static": _basket_parts(oos, membership_weights).sum(axis=1),
    }, index=oos.index)
    # A descriptive control isolates the basket budget. Its allocation
    # follows the router but its constituents keep equal weights.
    budgets = {label: sum(row["weights"].values()) for label, row in baskets.items()}
    returns["equal_weight_same_budget"] = returns["static_all_legacy"] * np.array([budgets[r] for r in labels])
    if cheap and oos[cheap].notna().any().any():
        returns["static_cost_matched"] = oos[cheap].mean(axis=1)
    # The null and every comparison share one unit, including extreme paths.
    additive = bool((payoffs.abs() > COMPOUNDING_MAX_ABS_RETURN).any().any())
    paths, mode = _shared_curves(returns, additive=additive)
    totals = paths.iloc[-1].to_dict()
    observed = totals["dynamic_regime_routed"]
    permuted = _permutation_totals(payoffs, codes, cfg, mode)
    ties = np.isclose(permuted, observed, rtol=1e-12, atol=1e-14)
    exceedances = int(((permuted > observed) | ties).sum())
    p_value = (1 + exceedances) / (len(permuted) + 1)
    cost_total = totals.get("static_cost_matched")
    gates = {
        "S1_beats_cost_matched_static": cost_total is not None and observed > cost_total,
        "S2_beats_unconditional_top5": observed > totals["unconditional_top5"],
        "S3_permutation_significant": p_value <= cfg.alpha,
    }
    failed = "_".join(k.split("_")[0] for k, passed in gates.items() if not passed)
    totals["routing_delta_vs_unconditional"] = observed - totals["unconditional_top5"]
    totals["timing_delta_vs_membership"] = observed - totals["membership_blend_static"]
    drawdowns = {k: float(_drawdown(paths[k], mode).min()) for k in paths}
    curves = paths.assign(period=paths.index, regime=labels)
    return {
        **report,
        "status": "HONEST_BASELINES_TRIAL_COMPLETE",
        "aggregation_mode": mode,
        "cash_only_periods": sum(budgets[label] == 0 for label in labels),
        "results": {"static_cost_matched": None, **{k: round(v, 10) for k, v in totals.items()}},
        "max_drawdown": drawdowns,
        "curves": curves.to_dict("records"),
        "baskets_frozen": baskets,
        "volatility_scales": scales,
        "permutation": {
            "n": len(permuted),
            "exceedances": exceedances,
            "p_value": p_value,
            "permuted_mean": float(permuted.mean()),
            "permuted_p95": float(np.quantile(permuted, 0.95)),
            "totals": permuted.tolist(),
        },
        "gates": gates,
        "verdict": f"ROUTING_SKILL_NOT_CONFIRMED__{failed}" if failed else "DIAGNOSTIC_GATES_PASSED",
        "unconditional_top5_ids": top,
    }


def main() -> int:
    import argparse
    import json
    from datetime import datetime

    repo = Path(__file__).resolve().parents[2]
    from dashboard.lab_dashboard_data import (
        build_strategy_factory_components,
        FIVE_POINT_DIR,
        load_csv,
        strategy_regime_router_payload,
        load_portfolio_lab_components,
    )

    parser = argparse.ArgumentParser()
    parser.add_argument("--extend-streams", action="store_true", help="RISK-044: estende gli stream con dati freschi (causale)")
    args = parser.parse_args()

    components = load_portfolio_lab_components(root=repo, limit=60) + build_strategy_factory_components(root=repo, max_variants=48)
    extension_coverage = None
    if args.extend_streams:
        from src.experiments.stream_extension import (
            LEDGER_PATH, PANEL_DIR, component_recipe, extend_components, refresh_panel,
        )

        symbols: set[str] = set()
        for component in components:
            recipe = component_recipe(component)
            if recipe:
                symbols.update(recipe.symbols)
        print(f"RISK-044: refresh panel per {len(symbols)} simboli...", flush=True)
        provider_audit = {}
        panels, panel_status = refresh_panel(symbols, panel_dir=repo / PANEL_DIR, audit=provider_audit)
        stale = [s for s, st in panel_status.items() if st != "ok"]
        if stale:
            print(f"RISK-044: simboli stale/no_data (regola delisting attiva): {stale}", flush=True)
        components, extension_coverage = extend_components(components, panels, panel_status, ledger_path=repo / LEDGER_PATH)
        print(f"RISK-044 coverage: {extension_coverage}", flush=True)
    regime_map = load_csv(repo / FIVE_POINT_DIR / "etf_largecap_regime_map.csv")
    router = strategy_regime_router_payload(pd.DataFrame())["matrix"]
    result = run_honest_baselines_trial(components, router, regime_map)
    if extension_coverage is not None:
        result["stream_extension_coverage"] = extension_coverage
        result.update(provider_audit)
    out_dir = repo / "experiments/runs" / f"honest_baselines_008_r2_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "result.json").write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print("ARTIFACTS:", out_dir)
    print("VERDICT:", result["verdict"])
    print(json.dumps({k: result[k] for k in ("status", "pool", "results", "gates")}, indent=2, default=str))
    return 0 if result["status"] == "HONEST_BASELINES_TRIAL_COMPLETE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
