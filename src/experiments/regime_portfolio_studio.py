"""Regime Portfolio Studio engine.

Per ogni regime di mercato: filtra i componenti ammessi dal router, trova il
basket migliore con la ricerca governata esistente, poi compone un portfolio
regime-switching che usa il basket del regime attivo in ogni periodo.

Tutto resta diagnostico/proxy: nessuna promozione, nessun claim live. La
modalita' di aggregazione (compounded vs additive) viene rilevata onestamente
da ``_aggregate_curve`` e propagata in ogni summary.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from src.experiments.workbench_portfolio_engine import (
    _calendar_days,
    _drawdown,
    _shared_curves,
    _weighted_parts,
    build_component_return_matrix,
    run_portfolio_diagnostic,
)

ALLOWED_POSTURES = {"ALLOW_PROXY", "REDUCE", "RISK_OVERLAY"}

POSTURE_MULTIPLIER = {
    "BLOCK": 0.0,
    "OBSERVE_ONLY": 0.0,
    "REDUCE": 0.5,
    "ALLOW_PROXY": 1.0,
    "RISK_OVERLAY": 1.0,
}


def component_strategy_family(component: dict[str, Any]) -> str:
    """Classifica la famiglia strategica dal template/nome (best effort)."""

    template = str(component.get("template", "")).lower()
    strategy_name = str(component.get("strategy_name", "")).lower()
    haystack = f"{template} {strategy_name}"
    if "regime" in haystack:
        return "Regime Risk Engine"
    if "dollar" in haystack:
        return "Dollar-Bar Microstructure"
    if re.search(r"\borb\b", haystack) or "9:30" in haystack or "opening range" in haystack:
        return "9:30 AM ORB"
    if re.search(r"\bsec\b", haystack) or any(t in haystack for t in ("catalyst", "pead", "form 4", "pdufa", "13d", "insider")):
        return "Event Catalyst"
    if any(token in haystack for token in ("mean reversion", "reversion", "gaprev", "lowvol")):
        return "Mean Reversion"
    if any(token in haystack for token in ("momentum", "xmom")):
        return "Momentum"
    return "Unknown"


def regime_allowed_components(
    components: list[dict[str, Any]],
    router_matrix: pd.DataFrame,
    regime: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split components into (allowed, blocked) for one regime."""

    posture_by_family: dict[str, str] = {}
    if {"regime_label", "strategy_family", "posture"}.issubset(router_matrix):
        rows = router_matrix[router_matrix["regime_label"].astype(str).eq(str(regime))]
        for family, group in rows.groupby("strategy_family"):
            postures = group["posture"].astype(str).unique()
            if len(postures) == 1:
                posture_by_family[str(family)] = postures[0]
    allowed: list[dict[str, Any]] = []
    blocked: list[dict[str, Any]] = []
    for component in components:
        family = component_strategy_family(component)
        posture = posture_by_family.get(family, "OBSERVE_ONLY")
        enriched = {
            **component,
            "regime_family": family,
            "regime_posture": posture,
            "regime_weight_multiplier": POSTURE_MULTIPLIER.get(posture, 0.0),
        }
        (allowed if posture in ALLOWED_POSTURES else blocked).append(enriched)
    return allowed, blocked


def optimize_basket_for_regime(
    components: list[dict[str, Any]],
    router_matrix: pd.DataFrame,
    regime: str,
    *,
    policy: str = "equal_weight",
) -> dict[str, Any]:
    """Best governed basket among the components allowed in this regime."""

    allowed, blocked = regime_allowed_components(components, router_matrix, regime)
    if len(allowed) < 2:
        return {
            "regime": regime,
            "status": "NOT_ENOUGH_ALLOWED_COMPONENTS",
            "allowed_count": len(allowed),
            "blocked_count": len(blocked),
            "basket_component_ids": [],
            "weights": {},
            "summary": {},
            "promotion_allowed": False,
        }
    diagnostic = run_portfolio_diagnostic(allowed, policy=policy)
    search = diagnostic.get("portfolio_search", {})
    if search.get("search_performed") and search.get("best_basket_component_ids"):
        basket_ids = [str(item) for item in search["best_basket_component_ids"]]
        summary = dict(search.get("best_summary", {}))
        weights = search["best_weights"]
    else:
        allocation = diagnostic.get("allocation", [])
        basket_ids = [str(row["component_id"]) for row in allocation]
        weights = {str(row["component_id"]): float(row["weight"]) for row in allocation}
        summary = dict(diagnostic.get("summary", {}))
    summary["evaluated_candidate_count"] = int(search.get("evaluated_candidate_count", 0))
    weights = _posture_weights(weights, allowed)
    return {
        "regime": regime,
        "status": "BASKET_SELECTED_DIAGNOSTIC_ONLY",
        "allowed_count": len(allowed),
        "blocked_count": len(blocked),
        "basket_component_ids": basket_ids,
        "weights": weights,
        "summary": summary,
        "promotion_allowed": False,
    }


def regime_label_by_period(
    periods: pd.Index,
    regime_map: pd.DataFrame,
    *,
    default: str = "UNKNOWN",
    prior_close: bool = False,
) -> dict[str, str]:
    """As-of majority vote. Only retrospective charts may use the same close."""
    keys = pd.Index(periods).astype(str)
    result = dict.fromkeys(keys, default)
    if regime_map.empty or not {"date", "regime_label"}.issubset(regime_map):
        return result
    frame = regime_map[["date", "regime_label"]].dropna().copy()
    frame["date"] = _calendar_days(pd.Index(frame["date"]))
    frame["regime_label"] = frame["regime_label"].astype(str).str.strip()
    frame = frame.dropna().loc[lambda df: df["regime_label"].ne("")]
    if frame.empty:
        return result
    majority = (
        frame.groupby(["date", "regime_label"], as_index=False)
        .size()
        .sort_values(["date", "size", "regime_label"], ascending=[True, False, True])
        .drop_duplicates("date")
    )
    days = _calendar_days(keys)
    valid = days.notna()
    side = "left" if prior_close else "right"
    positions = pd.Index(majority["date"]).searchsorted(days[valid], side=side) - 1
    known = positions >= 0
    result.update(zip(keys[valid][known], majority["regime_label"].to_numpy()[positions[known]]))
    return result


def _posture_weights(weights: dict[str, float], allowed: list[dict[str, Any]]) -> dict[str, float]:
    """A REDUCE sleeve leaves half its target in cash, even if all are reduced."""
    multipliers = {str(c["component_id"]): c["regime_weight_multiplier"] for c in allowed}
    return {key: w * multipliers[key] for key, w in weights.items() if key in multipliers and w > 0}


def _basket_parts(matrix: pd.DataFrame, weights: dict[str, float]) -> pd.DataFrame:
    """Redistribute missing sleeves within the chosen exposure only."""
    active = pd.Series({k: w for k, w in weights.items() if k in matrix and w > 0}, dtype=float)
    if active.empty:
        return pd.DataFrame(index=matrix.index)
    exposure = min(1.0, sum(weights.values()))
    return _weighted_parts(matrix, active) * exposure


def _replay_parts(
    matrix: pd.DataFrame,
    baskets: dict[str, dict[str, Any]],
    regime_of: dict[str, str],
) -> tuple[pd.DataFrame, pd.Series]:
    labels = pd.Series([regime_of.get(str(p), "UNKNOWN") for p in matrix.index], index=matrix.index)
    parts = pd.DataFrame(0.0, index=matrix.index, columns=matrix.columns)
    counts = pd.Series(0, index=matrix.index)
    for label, rows in labels.groupby(labels, sort=False):
        weights = baskets.get(label, {}).get("weights", {})
        sub = matrix.loc[rows.index]
        block = _basket_parts(sub, weights)
        if not block.empty:
            parts.loc[rows.index, block.columns] = block.to_numpy()
            counts.loc[rows.index] = sub[block.columns].notna().sum(axis=1)
    return parts, counts


def compose_regime_switching_portfolio(
    components: list[dict[str, Any]],
    baskets_by_regime: dict[str, dict[str, Any]],
    regime_map: pd.DataFrame,
) -> dict[str, Any]:
    """Replay: in ogni periodo usa il basket del regime attivo.

    Confronta il path dinamico con la baseline statica equal-weight su tutti i
    componenti vivi. Aggregazione onesta via ``_aggregate_curve``.
    """

    matrix = build_component_return_matrix(components)
    if matrix.empty:
        return {"status": "NO_RETURN_STREAMS", "summary": {}, "curves": pd.DataFrame(), "promotion_allowed": False}
    regime_of = regime_label_by_period(matrix.index, regime_map)
    parts, used_components = _replay_parts(matrix, baskets_by_regime, regime_of)
    active_regimes = [regime_of[str(day)] for day in matrix.index]
    paths, mode = _shared_curves(
        pd.DataFrame({"dynamic": parts.sum(axis=1), "static": matrix.mean(axis=1, skipna=True)}),
        additive=any(c.get("return_kind") == "trade_sum" for c in components),
    )
    dynamic_curve, static_curve = paths["dynamic"], paths["static"]
    dynamic_dd = _drawdown(dynamic_curve, mode)
    static_dd = _drawdown(static_curve, mode)
    curves = pd.DataFrame(
        {
            "period": [str(p) for p in matrix.index],
            "regime": active_regimes,
            "alive_components": used_components.to_numpy(),
            "dynamic": dynamic_curve.to_numpy(),
            "static": static_curve.to_numpy(),
            "dynamic_drawdown": dynamic_dd.to_numpy(),
            "static_drawdown": static_dd.to_numpy(),
        }
    )
    usage = curves.groupby("regime", as_index=False).agg(periods=("regime", "size"), avg_components=("alive_components", "mean"))
    summary = {
        "aggregation_mode": mode,
        "period_count": int(len(matrix)),
        "component_count": int(matrix.shape[1]),
        "dynamic_total": round(float(dynamic_curve.iloc[-1]), 8),
        "static_total": round(float(static_curve.iloc[-1]), 8),
        "dynamic_vs_static_delta": round(float(dynamic_curve.iloc[-1] - static_curve.iloc[-1]), 8),
        "dynamic_max_drawdown": round(float(dynamic_dd.min()), 8),
        "static_max_drawdown": round(float(static_dd.min()), 8),
    }
    return {
        "status": "REGIME_STUDIO_DIAGNOSTIC_ONLY",
        "summary": summary,
        "curves": curves,
        "regime_usage": usage,
        "promotion_allowed": False,
        "provider_query_performed": False,
        "backtest_performed": False,
    }


def run_regime_studio(
    components: list[dict[str, Any]],
    router_matrix: pd.DataFrame,
    regime_map: pd.DataFrame,
    *,
    policy: str = "equal_weight",
) -> dict[str, Any]:
    """Pipeline completa: best basket per ogni regime + composizione finale."""

    regimes = (
        sorted(router_matrix["regime_label"].astype(str).unique())
        if not router_matrix.empty and "regime_label" in router_matrix.columns
        else []
    )
    baskets = {regime: optimize_basket_for_regime(components, router_matrix, regime, policy=policy) for regime in regimes}
    composition = compose_regime_switching_portfolio(components, baskets, regime_map)
    return {
        "status": "REGIME_STUDIO_DIAGNOSTIC_ONLY",
        "baskets_by_regime": baskets,
        "composition": composition,
        "promotion_allowed": False,
    }
