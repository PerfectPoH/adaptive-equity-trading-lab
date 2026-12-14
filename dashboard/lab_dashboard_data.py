from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.experiments.workbench_portfolio_engine import (
    _active_period_mean,
    _drawdown,
    _shared_curves,
    build_component_return_matrix,
    load_workbench_portfolio_components,
    persist_portfolio_diagnostic,
    run_portfolio_diagnostic,
)


EXECUTION_OUTPUTS_DIR = Path("experiments/provider_aware_research/execution_outputs")
FINAL_STATUS_DIR = EXECUTION_OUTPUTS_DIR / "LAB-FINAL-STATUS-PACK-RUN-001"
FIVE_POINT_DIR = EXECUTION_OUTPUTS_DIR / "TRANSITION-FIVE-POINT-BATCH-RUN-001"
PRICE_FILE = Path("experiments/provider_aware_research/data_inputs/databento_xmom_20260520/prices.csv")
LARGECAP_PRICE_FILE = Path("experiments/runs/20260508_173235_news_thr60/signals.csv")
WORKBENCH_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "USER-STRATEGY-WORKBENCH"
PORTFOLIO_PREREG_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "USER-STRATEGY-PORTFOLIO-PREREG"
PORTFOLIO_TRIAL_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "USER-STRATEGY-PORTFOLIO-TRIALS"
PORTFOLIO_FROZEN_RECIPE_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "USER-STRATEGY-PORTFOLIO-FROZEN-RECIPES"
PORTFOLIO_EXTERNAL_DATA_GATE_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "USER-STRATEGY-PORTFOLIO-EXTERNAL-DATA-GATES"
PORTFOLIO_MANUAL_COMPOSITE_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "PORTFOLIO-MANUAL-COMPOSITE-001"
PORTFOLIO_CANDIDATE_COMPARISON_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "PORTFOLIO-CANDIDATE-COMPARISON-001"
PORTFOLIO_PRIMARY_RESEARCH_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "PORTFOLIO-CANDIDATE-002-PRIMARY-RESEARCH"
PORTFOLIO_TRUE_BACKTEST_SPEC_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "PORTFOLIO-CANDIDATE-002-TRUE-BACKTEST-SPEC"
PORTFOLIO_MOCK_ADMISSIBLE_BUNDLE_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "PORTFOLIO-CANDIDATE-002-MOCK-ADMISSIBLE-BUNDLE"
PORTFOLIO_MANUAL_PARTIAL_BUNDLE_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "PORTFOLIO-CANDIDATE-002-MANUAL-PARTIAL-BUNDLE"
DELISTED_DATA_SOURCE_GATE_DIR = Path("experiments/provider_aware_research/delisted_data_source_gate_20260525")
ORB_930_OUTPUT_DIR = EXECUTION_OUTPUTS_DIR / "ORB-930-CROSS-ASSET-BACKTEST-001"
WORKBENCH_CONFIGURED_LARGECAP_SYMBOLS = {
    "SPY", "QQQ", "IWM", "DIA", "VTI", "VOO", "IVV", "RSP", "XLK", "XLF", "XLE", "XLY", "XLP", "XLV", "XLI", "XLU", "XLB", "XLRE", "XLC",
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "GOOG", "META", "TSLA", "AVGO", "BRK.B", "JPM", "LLY", "V", "UNH", "XOM", "MA", "COST",
    "WMT", "NFLX", "PG", "JNJ", "HD", "ORCL", "ABBV", "BAC", "KO", "CRM", "CVX", "AMD", "MRK", "PEP", "TMO", "ADBE", "MCD", "CSCO",
    "GE", "LIN", "ABT", "QCOM", "IBM", "INTU", "DHR", "AMAT", "TXN", "CMCSA", "VZ", "NOW", "ISRG", "CAT", "PM", "DIS", "UBER", "GS",
    "RTX", "SPGI", "LOW", "PFE", "BKNG", "T", "HON", "NKE", "UNP", "COP", "MS", "LMT", "PLD", "DE", "ELV", "AMGN", "SYK", "ADP",
    "GILD", "C", "MDLZ", "PANW", "ADI", "MMC", "CB", "BMY", "SCHW", "SO", "UPS", "FI", "MU", "KLAC", "REGN", "ZTS", "EQIX", "APD",
    "ICE", "CME", "VRTX", "SNPS", "CDNS", "PGR", "AON", "HCA", "ETN", "MCO", "SHW", "BSX", "WM", "GD", "CL", "MCK", "TDG", "EOG",
}
WORKBENCH_CONFIGURED_SMALLCAP_SYMBOLS = {
    "AEHR", "ARRY", "CABA", "CRMD", "IOVA", "SAVA", "BLUE", "EDIT", "BEAM", "NTLA", "CRSP", "VERV", "FATE", "RLAY", "KYMR", "ADAP",
    "KURA", "VCYT", "TGTX", "IMTX", "ARVN", "CGEN", "VSTM", "XFOR", "KOD", "KPTI", "VYGR", "PDSB", "ADMA", "AKBA", "ALDX", "ALLO",
    "ANAB", "APLT", "AQST", "ARCT", "AUPH", "AXSM", "BCRX", "BNGO", "CERS", "CLDX", "CMPS", "CYTK", "DMTK", "DNLI", "EBS", "EYPT",
    "FGEN", "FOLD", "GERN", "GLUE", "HRTX", "IBRX", "INO", "KALA", "KNSA", "LQDA", "LXRX", "MCRB", "MIRM", "MRSN", "NERV", "NVAX",
    "OMER", "OPK", "PBYI", "PGEN", "PIRS", "PLRX", "PRTA", "PTGX", "RAPT", "RIGL", "RVNC", "SAGE", "SANA", "SNDX", "SRPT", "TERN",
    "TNGX", "TNYA", "TSVT", "VCEL", "VERA", "VKTX", "XENE", "XERS", "ZYME", "ZYXI", "BLFS", "CDNA", "CERT", "DCPH", "EOLS", "EVLO",
    "GH", "HCAT", "HLIT", "IRTC", "LUNG", "MODV", "NTRA", "OMCL", "PACB", "PGNY", "RARE", "RXRX", "SDGR", "TDOC", "TWST", "MARA",
    "RIOT", "HIMS", "UPST", "OPEN", "SOFI", "DNA", "IONQ", "RKLB", "ASTS", "JOBY", "ACHR", "ENVX", "QS", "CHPT", "BLNK", "RUN",
}
WORKBENCH_LARGECAP_ETF_SYMBOLS = WORKBENCH_CONFIGURED_LARGECAP_SYMBOLS


@dataclass(frozen=True)
class StrategyProfile:
    key: str
    name: str
    family: str
    thesis: str
    mechanism: str
    demonstration: list[str]
    decision_pattern: str


STRATEGY_PROFILES: list[StrategyProfile] = [
    StrategyProfile(
        key="xmom",
        name="XMOM / Active-Only Momentum",
        family="Price momentum",
        thesis="Buy the strongest recent small-cap runner and hold the move long-only.",
        mechanism="Ranks symbols by trailing return, enters the top candidate, then tests whether gross momentum survives 500 bps round-trip cost and outlier removal.",
        demonstration=["Archived prices", "63d momentum rank", "Top-1 long", "21d hold", "Cost + robustness gate", "No promotion"],
        decision_pattern="MOMENTUM",
    ),
    StrategyProfile(
        key="gaprev",
        name="GapRev RTH Reversion",
        family="Intraday mean reversion",
        thesis="Buy extreme regular-hours gap-down events after evidence of reclaim/reversion.",
        mechanism="Rejects daily gap illusions, remaps events to RTH-native timestamps, then checks whether the intraday gross move survives realistic taker costs.",
        demonstration=["Daily gap candidate", "RTH timestamp repair", "Opening dislocation", "Reclaim probe", "500 bps cost gate", "Archive"],
        decision_pattern="GAPREV",
    ),
    StrategyProfile(
        key="sec8k",
        name="SEC 8-K Regime / Tape Oracle",
        family="Event-driven volatility",
        thesis="Use Item 2.02 filings as a volatility regime and infer direction from the opening tape.",
        mechanism="Maps SEC event timing, confirms volume/absolute-return lift, then tests whether the first RTH tape direction predicts the rest of session.",
        demonstration=["SEC 8-K Item 2.02", "Event timestamp", "RTH reaction window", "Tape direction", "Cost/sample gate", "Volatility only"],
        decision_pattern="SEC8K",
    ),
    StrategyProfile(
        key="pead",
        name="PEAD / Earnings Surprise",
        family="Academic anomaly",
        thesis="Trade post-earnings drift in the direction of point-in-time earnings surprise.",
        mechanism="Requires actual EPS, consensus EPS, report timing, and revision metadata. Free sources were blocked when PIT quality was missing.",
        demonstration=["Earnings date", "Consensus EPS", "Actual EPS", "SUE direction", "Drift window", "Blocked by PIT data"],
        decision_pattern="PEAD",
    ),
    StrategyProfile(
        key="lowvol",
        name="LowVol / Tradability Filter",
        family="Liquidity and tradability",
        thesis="Prefer more tradable low-volatility small caps to reduce execution damage.",
        mechanism="Filters candidates by volatility/tradability and measures whether the selected panel has positive gross and net return after cost realism.",
        demonstration=["Small-cap panel", "Low-vol filter", "Tradability screen", "Long-only panel", "Median/cost gate", "Archive"],
        decision_pattern="LOWVOL",
    ),
    StrategyProfile(
        key="form4",
        name="Form 4 Cluster Buying",
        family="SEC insider events",
        thesis="Follow clustered open-market insider buys when multiple insiders commit capital in a tight window.",
        mechanism="Queries bounded SEC filings, parses Form 4 transactions, requires clusters and minimum trade count, then blocks when the mini-universe is data-starved.",
        demonstration=["SEC Form 4", "Open-market buy code", "Cluster window", "Liquidity filter", "90-180d hold", "Data-starved archive"],
        decision_pattern="FORM4",
    ),
    StrategyProfile(
        key="dollarbar",
        name="Dollar Bars / Micro-Reversion",
        family="Microstructure data layer",
        thesis="Normalize sampling by traded dollars, then test whether cleaner bars reveal short-horizon reversion.",
        mechanism="Transforms time bars into dollar bars, validates distribution stability, and separately rejects directional micro-reversion when net edge is negative.",
        demonstration=["Intraday bars", "Dollar bucket", "Variance stabilization", "Micro-reversion probe", "Cost gate", "No strategy"],
        decision_pattern="DOLLARBAR",
    ),
    StrategyProfile(
        key="orb930",
        name="9:30 AM Opening Range Breakout",
        family="Cross-asset intraday",
        thesis="Mark the first 5m/15m New York range, trade the first breakout before 11:00, and exit by target, stop, or 16:00.",
        mechanism="Tests 5m and 15m opening ranges on gold, EUR/USD, and bitcoin with 1R, 3R, and 4R targets. Same-bar collisions are pessimistic, no-entry days stop at 11:00, and any open trade exits at the 16:00 New York session boundary.",
        demonstration=["09:30 NY anchor", "Opening range high/low", "Breakout before 11:00", "Stop opposite range", "1R/3R/4R target", "Median gate archive"],
        decision_pattern="ORB_930",
    ),
    StrategyProfile(
        key="regime",
        name="Regime Map / Risk Engine",
        family="Risk and governance",
        thesis="Stop looking for universal alpha; classify market regimes and restrict which research tracks are allowed.",
        mechanism="Maps volatility/trend/drawdown states, replays archived failures through risk overlays, and freezes small-cap free-data alpha hunting.",
        demonstration=["Local artifacts", "Regime labels", "Risk overlay", "Operating rules", "Final ledger", "Risk engine only"],
        decision_pattern="REGIME",
    ),
]


WORKBENCH_TEMPLATES: dict[str, dict[str, Any]] = {
    "Momentum": {
        "signal": "Rank symbols by trailing return and test top-N long-only continuation.",
        "entry_rule": "Enter the strongest candidate after the ranking window closes.",
        "exit_rule": "Exit after the declared holding period or when the robustness gate fails.",
        "failure_mode": "Outlier dependency and survivorship bias.",
        "required_data": ["daily OHLCV", "survivorship-aware universe", "corporate action adjustment"],
        "default_gate": "outlier_dependency_gate",
        "chart_hint": "The chart must show the ranking window, the entry candle, and the exit candle.",
    },
    "Mean Reversion": {
        "signal": "Find extreme dislocations and test bounded reversion after a confirmation trigger.",
        "entry_rule": "Enter only after a reclaim/confirmation event, not on the falling move itself.",
        "exit_rule": "Exit at the predeclared intraday or multi-day reversion horizon.",
        "failure_mode": "Daily gap illusion, adverse continuation, and cost destruction.",
        "required_data": ["RTH timestamped bars", "spread/slippage proxy", "event purge rules"],
        "default_gate": "cost_realism_gate",
        "chart_hint": "The chart must mark the dislocation, reclaim trigger, entry, and cost gate.",
    },
    "Catalyst": {
        "signal": "Map an external event to a reaction window and require a separate direction source.",
        "entry_rule": "Enter only after event timing and direction source are both known point-in-time.",
        "exit_rule": "Exit inside the declared reaction window; do not hold unmanaged binary risk.",
        "failure_mode": "Volatility without direction and look-ahead contamination.",
        "required_data": ["event timestamp", "reaction session mapping", "point-in-time direction source"],
        "default_gate": "lookahead_bias_gate",
        "chart_hint": "The chart must mark event timestamp, reaction window, and direction source.",
    },
    "PEAD": {
        "signal": "Trade post-earnings drift in the direction of standardized unexpected earnings.",
        "entry_rule": "Enter after the earnings event only when PIT actual-vs-consensus surprise is valid.",
        "exit_rule": "Exit after the drift window defined in the preregistration.",
        "failure_mode": "Missing PIT consensus metadata.",
        "required_data": ["earnings timestamp", "actual EPS", "consensus EPS", "revision metadata"],
        "default_gate": "earnings_pit_quality_gate",
        "chart_hint": "The chart must separate the announcement reaction from the later drift window.",
    },
    "Form 4 Cluster Buying": {
        "signal": "Follow clustered open-market insider purchases after SEC Form 4 validation.",
        "entry_rule": "Enter only after multiple qualified open-market buys appear in the cluster window.",
        "exit_rule": "Exit after a 90-180 day evidence window or when liquidity gates fail.",
        "failure_mode": "Data starvation and low liquidity.",
        "required_data": ["SEC Form 4", "transaction code P", "insider role", "liquidity panel"],
        "default_gate": "event_count_gate",
        "chart_hint": "The chart must mark each insider filing date and the cluster confirmation date.",
    },
    "LowVol Tradability": {
        "signal": "Select tradable, lower-volatility candidates and test whether friction drops enough.",
        "entry_rule": "Enter the filtered basket only when volatility and dollar-volume filters pass.",
        "exit_rule": "Exit on the declared rebalance date.",
        "failure_mode": "Negative gross edge despite better tradability.",
        "required_data": ["daily OHLCV", "dollar volume", "spread proxy", "volatility features"],
        "default_gate": "median_return_gate",
        "chart_hint": "The chart must show why the candidate looked tradable and where the gate rejected it.",
    },
    "Dollar-Bar Microstructure": {
        "signal": "Transform time bars into dollar bars and test whether cleaner sampling reveals edge.",
        "entry_rule": "Enter only after the dollar bucket and micro-reversion trigger both complete.",
        "exit_rule": "Exit at the short-horizon microstructure window.",
        "failure_mode": "Cleaner sampling without directional edge.",
        "required_data": ["intraday bars", "dollar volume", "bucket threshold", "cost model"],
        "default_gate": "sampling_stability_gate",
        "chart_hint": "The chart must explain the conversion from clock time to traded-dollar time.",
    },
    "Regime Filter": {
        "signal": "Classify market state first, then allow or block strategy families by context.",
        "entry_rule": "This is a risk overlay: it permits, blocks, or sizes another strategy.",
        "exit_rule": "Deactivate when the regime label changes or confidence falls below threshold.",
        "failure_mode": "Using a risk map as if it were a standalone alpha signal.",
        "required_data": ["daily OHLCV", "volatility features", "drawdown features"],
        "default_gate": "regime_scope_gate",
        "chart_hint": "The chart must show regime segments and which strategy families are allowed.",
    },
    "PDUFA Run-Up": {
        "signal": "Buy speculative biotech anticipation before a known FDA decision date, then exit before the binary event.",
        "entry_rule": "Enter only inside a preregistered pre-event window with liquidity and catalyst validation.",
        "exit_rule": "Exit before the FDA decision; no overnight binary hold through the event.",
        "failure_mode": "Calendar quality, survivorship bias, and biotech gap risk.",
        "required_data": ["FDA/PDUFA calendar", "biotech universe", "daily OHLCV", "liquidity screen"],
        "default_gate": "binary_event_exit_gate",
        "chart_hint": "The chart must mark entry window, final exit date, and forbidden binary event zone.",
    },
    "13D Activist Follow-On": {
        "signal": "Follow activist 13D filings when Item 4 describes a concrete value-unlocking campaign.",
        "entry_rule": "Enter after Schedule 13D validation and Item 4 classification.",
        "exit_rule": "Exit on the preregistered campaign horizon or when the thesis loses filing support.",
        "failure_mode": "Narrative-only activism and stale filing interpretation.",
        "required_data": ["Schedule 13D", "Item 4 text", "daily OHLCV", "liquidity screen"],
        "default_gate": "filing_intent_gate",
        "chart_hint": "The chart must mark the 13D filing, media reaction, and follow-on horizon.",
    },
    "Custom Rule Builder": {
        "signal": "User-defined local rule over archived OHLCV features.",
        "entry_rule": "Enter windows selected by the chosen user signal and selection direction.",
        "exit_rule": "Exit after the declared holding period.",
        "failure_mode": "Overfitting, tiny local panels, and proxy-data misuse.",
        "required_data": ["daily OHLCV", "user rule manifest", "local price coverage"],
        "default_gate": "custom_rule_manifest_gate",
        "chart_hint": "The chart must show the custom signal window, entry candle, exit candle, and robustness gate.",
    },
    "9:30 AM ORB": {
        "signal": "Mark the first 5m or 15m New York opening range and trade the first breakout before 11:00.",
        "entry_rule": "Enter long on a 5m close above the opening-range high, or short on a 5m close below the opening-range low, before 11:00 ET.",
        "exit_rule": "Stop at the opposite side of the opening range; target at the frozen R multiple or exit at the session close.",
        "failure_mode": "Session anchoring ambiguity on 24h assets, false breakouts, and Yahoo intraday data limits.",
        "required_data": ["5m OHLCV", "America/New_York session mapping", "opening range high/low", "cost model"],
        "default_gate": "orb_session_mapping_gate",
        "chart_hint": "The chart must mark 09:30 opening range high/low, breakout close, stop, target, and 11:00 no-entry cutoff.",
    },
}

FACTORY_DATA_BLOCKED_TEMPLATES: dict[str, dict[str, str]] = {
    "Catalyst": {
        "reason_code": "requires_point_in_time_direction_source",
        "reason": "Generic catalyst strategies need a verified event timestamp plus a separate point-in-time direction source. The lab has regime evidence, not durable direction data.",
        "unlock_condition": "Provide a pre-registered event panel with PIT direction labels and complete local price coverage.",
    },
    "PEAD": {
        "reason_code": "requires_pit_earnings_consensus",
        "reason": "PEAD needs point-in-time actual EPS, consensus EPS, report timing, and revision metadata. Intrinio was blocked and Alpha Vantage lacked PIT metadata.",
        "unlock_condition": "Provide an institutional earnings source with PIT consensus and revision metadata.",
    },
    "Form 4 Cluster Buying": {
        "reason_code": "requires_larger_sec_form4_panel",
        "reason": "The tested mini-universe produced zero tradable Form 4 clusters. A factory search over this proxy surface would only optimize data starvation.",
        "unlock_condition": "Provide a larger SEC Form 4 panel with parsed open-market buys, roles, cluster windows, and liquidity coverage.",
    },
    "PDUFA Run-Up": {
        "reason_code": "requires_larger_clean_catalyst_panel",
        "reason": "The tradable-only PDUFA sleeve stayed positive but failed ex-top1 and ex-top3 robustness. It is not admissible for portfolio optimization yet.",
        "unlock_condition": "Reach a larger clean tradable-only catalyst panel and pass convex gates: ex-top1 positive, ex-top3 non-catastrophic, no single event >50% of profit.",
    },
    "13D Activist Follow-On": {
        "reason_code": "requires_13d_item4_panel",
        "reason": "13D follow-on needs PIT Schedule 13D filings, Item 4 classification, and date-aware symbol coverage. That panel has not been built.",
        "unlock_condition": "Provide a pre-registered Schedule 13D Item 4 panel with complete local price coverage.",
    },
}


def build_factory_data_eligibility_report() -> dict[str, Any]:
    """Explain which strategy templates are allowed into generated portfolio search."""

    eligible_templates: list[dict[str, Any]] = []
    excluded_templates: list[dict[str, Any]] = []
    for template, spec in WORKBENCH_TEMPLATES.items():
        blocked = FACTORY_DATA_BLOCKED_TEMPLATES.get(template)
        if blocked:
            excluded_templates.append(
                {
                    "template": template,
                    "factory_search_allowed": False,
                    "reason_code": blocked["reason_code"],
                    "reason": blocked["reason"],
                    "unlock_condition": blocked["unlock_condition"],
                    "required_data": spec.get("required_data", []),
                }
            )
            continue
        eligible_templates.append(
            {
                "template": template,
                "factory_search_allowed": True,
                "reason_code": "local_proxy_surface_available",
                "reason": "The Workbench can produce local diagnostic returns without requiring unavailable provider data.",
                "required_data": spec.get("required_data", []),
            }
        )
    return {
        "policy": "exclude_untestable_data_requirements_from_factory_search",
        "eligible_count": len(eligible_templates),
        "excluded_count": len(excluded_templates),
        "eligible_templates": eligible_templates,
        "excluded_templates": excluded_templates,
        "promotion_allowed": False,
    }


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    # A legacy PowerShell export is UTF-16. The bytes API detects its BOM.
    return json.loads(path.read_bytes(), parse_constant=lambda _: None)


_RULE_HEADERS = {
    ("decision_item", "rule"),
    ("decision_item", "status", "rule"),
    ("evidence_id", "required_for_gate_pass", "why_required"),
    ("scope_item", "status", "limit", "notes"),
    ("action", "reason"),
}


def _archived_notes(path: Path) -> pd.DataFrame | None:
    """Recover unquoted commas exclusively in a final free-text field.

    These older governance sheets use identifiers in all preceding fields.
    Preserve the archive bytes and never guess a numeric or price schema.
    """
    if path.name not in {"decision_rule.csv", "required_evidence.csv", "run_scope.csv", "blocked_actions.csv"}:
        return None
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if tuple(header) not in _RULE_HEADERS:
            return None
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) < len(header):
                raise ValueError(f"Incomplete row {reader.line_num} in {path.name}")
            rows.append(row[:len(header)-1] + [",".join(row[len(header)-1:])])
    return pd.DataFrame(rows, columns=header)


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    notes = _archived_notes(path)
    if notes is not None:
        return notes
    try:
        return pd.read_csv(path, low_memory=False)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def load_dashboard_payload(root: Path = Path(".")) -> dict[str, Any]:
    final_dir = root / FINAL_STATUS_DIR
    five_dir = root / FIVE_POINT_DIR
    ledger = load_csv(final_dir / "research_phase_closure_ledger.csv")
    phase_summary = load_json(final_dir / "research_phase_summary.json")
    operating_rules = load_json(final_dir / "risk_regime_operating_rules.json")
    final_decision = load_json(final_dir / "final_decision.json")
    regime_map = load_csv(five_dir / "etf_largecap_regime_map.csv")
    allocation = load_csv(five_dir / "portfolio_allocation_smoke.csv")
    smallcap_microstructure = load_csv(five_dir / "smallcap_microstructure_diagnostic.csv")
    data_matrix = load_csv(five_dir / "data_upgrade_decision_matrix.csv")
    orb_payload = orb_930_backtest_payload(root)
    if orb_payload["decision"]:
        orb_row = pd.DataFrame(
            [
                {
                    "trial_id": "ORB-930-CROSS-ASSET-BACKTEST-001",
                    "run_id": "ORB_930_CROSS_ASSET_BACKTEST",
                    "decision": orb_payload["decision"].get("decision", "UNKNOWN"),
                    "provider_query_performed": True,
                    "market_data_download_performed": True,
                    "backtest_performed": True,
                    "promotion_allowed": orb_payload["decision"].get("promotion_allowed", False),
                }
            ]
        )
        ledger = pd.concat([ledger, orb_row], ignore_index=True) if not ledger.empty else orb_row
    return {
        "ledger": ledger,
        "phase_summary": phase_summary,
        "operating_rules": operating_rules,
        "final_decision": final_decision,
        "regime_map": regime_map,
        "allocation": allocation,
        "smallcap_microstructure": smallcap_microstructure,
        "data_matrix": data_matrix,
        "orb_930": orb_payload,
        "data_readiness": provider_data_readiness_payload(root),
        "strategy_regime_router": strategy_regime_router_payload(regime_map),
        "current_market_regime": infer_current_market_regime(regime_map),
    }


def provider_data_readiness_payload(root: Path = Path(".")) -> dict[str, Any]:
    """Summarize provider probe evidence without making provider calls."""

    probes = [
        {
            "provider": "Tiingo",
            "role": "Best verified free component",
            "artifact": EXECUTION_OUTPUTS_DIR / "CANDIDATE-016-TIINGO-MICRO-PROBE-002" / "tiingo_micro_probe_result.json",
            "admissibility": "component_pass",
            "coverage": {
                "active_ohlcv": "PASS",
                "corporate_actions": "PASS",
                "identity_continuity": "PASS",
                "delisted_terminal": "PASS",
                "benchmarks": "PASS",
                "pit_universe": "MISSING",
            },
            "interpretation": "Strongest free component so far, but not a complete survivorship-free research dataset by itself.",
            "next_action": "Use as a price component only after a separate data-build gate joins it to PIT universe membership.",
        },
        {
            "provider": "EODHD",
            "role": "Rejected delisted/terminal component",
            "artifact": EXECUTION_OUTPUTS_DIR / "CANDIDATE-017-EODHD-MICRO-PROBE-004" / "eodhd_micro_probe_result.json",
            "admissibility": "not_admissible",
            "coverage": {
                "active_ohlcv": "BLOCK",
                "corporate_actions": "UNKNOWN",
                "identity_continuity": "UNKNOWN",
                "delisted_terminal": "BLOCK",
                "benchmarks": "UNKNOWN",
                "pit_universe": "MISSING",
            },
            "interpretation": "Key works, but the tested endpoints did not return valid dated adjusted OHLCV rows.",
            "next_action": "Do not use for Candidate 012 unless entitlement/endpoint family changes and a new gate is approved.",
        },
        {
            "provider": "FMP",
            "role": "Partial delisted-list component",
            "artifact": EXECUTION_OUTPUTS_DIR / "CANDIDATE-018-FMP-MICRO-PROBE-002" / "fmp_micro_probe_result.json",
            "admissibility": "partial_not_admissible",
            "coverage": {
                "active_ohlcv": "PARTIAL",
                "corporate_actions": "UNKNOWN",
                "identity_continuity": "UNKNOWN",
                "delisted_terminal": "BLOCK",
                "benchmarks": "PARTIAL",
                "pit_universe": "MISSING",
            },
            "interpretation": "Stable endpoints return some OHLCV and a delisted list, but adjusted fields, IWM, and terminal BBBY access are blocked or incomplete.",
            "next_action": "Can inform provider research, but cannot unlock the true backtest data bundle.",
        },
        {
            "provider": "Norgate Trial",
            "role": "Best local structure, insufficient history",
            "artifact": EXECUTION_OUTPUTS_DIR / "CANDIDATE-014-NORGATE-FRESH-DATA-AUDIT-001" / "final_decision.json",
            "admissibility": "blocked_history_depth",
            "coverage": {
                "active_ohlcv": "PASS",
                "corporate_actions": "PASS",
                "identity_continuity": "PASS",
                "delisted_terminal": "PASS",
                "benchmarks": "PASS",
                "pit_universe": "PARTIAL",
            },
            "interpretation": "The trial has the right kind of data, but the two-year history is below the minimum for this research phase.",
            "next_action": "Full-history Norgate remains the cleanest retail path if capital becomes available.",
        },
        {
            "provider": "Databento Historical + Reference",
            "role": "High-quality prices, reference entitlement blocked",
            "artifact": EXECUTION_OUTPUTS_DIR / "CANDIDATE-013-DATABENTO-FRESH-DATA-ENTITLEMENT-001" / "final_decision.json",
            "admissibility": "blocked_reference_entitlement",
            "coverage": {
                "active_ohlcv": "PASS",
                "corporate_actions": "BLOCK",
                "identity_continuity": "BLOCK",
                "delisted_terminal": "UNKNOWN",
                "benchmarks": "PASS",
                "pit_universe": "MISSING",
            },
            "interpretation": "Historical price access exists, but Reference data needed for the survivorship-aware contract is not entitled.",
            "next_action": "Retry only if Reference entitlement changes.",
        },
    ]
    rows = []
    for probe in probes:
        artifact_path = root / probe["artifact"]
        result = load_json(artifact_path)
        final = result.get("final_decision", result)
        coverage = probe["coverage"]
        pass_like = sum(1 for value in coverage.values() if value in {"PASS", "PARTIAL"})
        hard_blocks = sum(1 for value in coverage.values() if value == "BLOCK")
        rows.append(
            {
                "provider": probe["provider"],
                "role": probe["role"],
                "decision": final.get("decision", "ARTIFACT_MISSING"),
                "admissibility": probe["admissibility"],
                "coverage_score": round(pass_like / max(len(coverage), 1), 3),
                "hard_blocks": hard_blocks,
                "active_ohlcv": coverage["active_ohlcv"],
                "corporate_actions": coverage["corporate_actions"],
                "identity_continuity": coverage["identity_continuity"],
                "delisted_terminal": coverage["delisted_terminal"],
                "benchmarks": coverage["benchmarks"],
                "pit_universe": coverage["pit_universe"],
                "interpretation": probe["interpretation"],
                "next_action": probe["next_action"],
                "artifact": str(probe["artifact"]),
            }
        )
    table = pd.DataFrame(rows)
    free_mesh_usable = False
    blockers = [
        "no_free_provider_combo_satisfies_survivorship_free_pit_universe",
        "delisted_terminal_ohlcv_not_reliably_available_across_free_components",
        "corporate_action_and_identity_contract_not_complete_without_paid_reference_layer",
    ]
    return {
        "status": "FREE_DATA_MESH_NOT_ADMISSIBLE_FOR_TRUE_BACKTEST",
        "table": table,
        "free_mesh_usable": free_mesh_usable,
        "blockers": blockers,
        "candidate_012_backtest_allowed": False,
        "next_best_paths": [
            "Use Tiingo only as a component in future data-build experiments, not as a standalone backtest source.",
            "Wait for full-history Norgate, CRSP/WRDS, or a paid reference layer before Candidate 012 true backtest.",
            "Keep improving Portfolio Lab, regime routing, and user strategy UX with proxy outputs marked non-promotable.",
        ],
    }


def strategy_regime_router_payload(regime_map: pd.DataFrame) -> dict[str, Any]:
    """Build a diagnostic-only map of which strategy families fit each regime."""

    fallback_regimes = [
        "DRAWDOWN_STRESS",
        "RANGE_NORMAL",
        "TREND_DOWN_OR_CHOP",
        "TREND_UP_HIGH_VOL",
        "TREND_UP_LOW_VOL",
    ]
    if not regime_map.empty and "regime_label" in regime_map.columns:
        regimes = sorted(str(item) for item in regime_map["regime_label"].dropna().unique())
    else:
        regimes = fallback_regimes
    if "INSUFFICIENT_HISTORY" in regimes:
        regimes = [item for item in regimes if item != "INSUFFICIENT_HISTORY"] + ["INSUFFICIENT_HISTORY"]

    profiles = {
        "Momentum": {
            "strategies": "XMOM, active-only momentum, factory momentum",
            "default_failure": "outlier dependency and cost drag",
            "rule": {
                "TREND_UP_LOW_VOL": ("REDUCE", 0.45, "Only usable as a small sleeve; archived runs were outlier-sensitive."),
                "TREND_UP_HIGH_VOL": ("REDUCE", 0.40, "Trend exists, but high volatility magnifies false winners and drawdown."),
                "RANGE_NORMAL": ("BLOCK", 0.10, "Range markets usually mean-revert against delayed momentum entries."),
                "TREND_DOWN_OR_CHOP": ("BLOCK", 0.05, "Chop and downtrend turn continuation into falling-knife exposure."),
                "DRAWDOWN_STRESS": ("BLOCK", 0.00, "Risk engine should preserve cash during stress."),
                "INSUFFICIENT_HISTORY": ("BLOCK", 0.00, "No regime confidence."),
            },
        },
        "Mean Reversion": {
            "strategies": "GapRev, local reversion, factory mean reversion",
            "default_failure": "daily-gap illusion, adverse continuation, and spread damage",
            "rule": {
                "RANGE_NORMAL": ("ALLOW_PROXY", 0.60, "Best conceptual fit: bounded moves can revert when trend pressure is weak."),
                "TREND_UP_LOW_VOL": ("OBSERVE_ONLY", 0.30, "May work on shallow pullbacks, but not validated enough to size normally."),
                "TREND_UP_HIGH_VOL": ("REDUCE", 0.35, "Can catch overshoots, but volatility makes stops and costs unstable."),
                "TREND_DOWN_OR_CHOP": ("BLOCK", 0.10, "The lab repeatedly saw continuation risk in weak tapes."),
                "DRAWDOWN_STRESS": ("BLOCK", 0.00, "Stress regimes punish dip-buying."),
                "INSUFFICIENT_HISTORY": ("BLOCK", 0.00, "No regime confidence."),
            },
        },
        "Event Catalyst": {
            "strategies": "SEC 8-K, PEAD, Form 4, PDUFA, 13D",
            "default_failure": "real volatility without admissible point-in-time direction",
            "rule": {
                "TREND_UP_HIGH_VOL": ("OBSERVE_ONLY", 0.35, "Catalysts can explain volatility, but direction source is still missing."),
                "TREND_UP_LOW_VOL": ("OBSERVE_ONLY", 0.30, "Use as watchlist context until PIT event data exists."),
                "RANGE_NORMAL": ("OBSERVE_ONLY", 0.25, "Event days are distinct, but not tradable from regime alone."),
                "TREND_DOWN_OR_CHOP": ("BLOCK", 0.05, "Negative context plus no direction source is not admissible."),
                "DRAWDOWN_STRESS": ("BLOCK", 0.00, "Binary/event risk should not be added in stress."),
                "INSUFFICIENT_HISTORY": ("BLOCK", 0.00, "No regime confidence."),
            },
        },
        "Dollar-Bar Microstructure": {
            "strategies": "Dollar bars, micro-reversion diagnostics",
            "default_failure": "cleaner sampling is not standalone alpha",
            "rule": {
                "TREND_UP_HIGH_VOL": ("RISK_OVERLAY", 0.55, "Useful as a sampling layer when clock-time bars are distorted."),
                "RANGE_NORMAL": ("RISK_OVERLAY", 0.50, "Useful to stabilize diagnostics before testing reversion."),
                "TREND_UP_LOW_VOL": ("RISK_OVERLAY", 0.45, "Can improve measurement quality, not direction."),
                "TREND_DOWN_OR_CHOP": ("RISK_OVERLAY", 0.35, "Measurement layer only; do not use as entry logic."),
                "DRAWDOWN_STRESS": ("OBSERVE_ONLY", 0.20, "Use for diagnostics, not deployment."),
                "INSUFFICIENT_HISTORY": ("BLOCK", 0.00, "No regime confidence."),
            },
        },
        "9:30 AM ORB": {
            "strategies": "Opening range breakout on gold, EUR/USD, bitcoin",
            "default_failure": "false breakouts and negative median net",
            "rule": {
                "TREND_UP_HIGH_VOL": ("REDUCE", 0.40, "Breakouts need movement, but the archived ORB median gate failed."),
                "RANGE_NORMAL": ("BLOCK", 0.15, "Range conditions usually mean failed breakouts."),
                "TREND_UP_LOW_VOL": ("OBSERVE_ONLY", 0.25, "Cleaner trend context, but not enough evidence."),
                "TREND_DOWN_OR_CHOP": ("BLOCK", 0.05, "Chop is hostile to first-breakout systems."),
                "DRAWDOWN_STRESS": ("BLOCK", 0.00, "Do not add intraday breakout risk during stress."),
                "INSUFFICIENT_HISTORY": ("BLOCK", 0.00, "No regime confidence."),
            },
        },
        "Regime Risk Engine": {
            "strategies": "Market-state router, cash/risk throttle",
            "default_failure": "not alpha; only governs exposure",
            "rule": {
                "TREND_UP_LOW_VOL": ("RISK_OVERLAY", 0.80, "Permit only the sleeves whose own gates survive."),
                "TREND_UP_HIGH_VOL": ("RISK_OVERLAY", 0.75, "Scale risk down and demand stronger confirmation."),
                "RANGE_NORMAL": ("RISK_OVERLAY", 0.70, "Favor bounded/reversion experiments, still non-promotable."),
                "TREND_DOWN_OR_CHOP": ("RISK_OVERLAY", 0.85, "Block long-only continuation and reduce gross exposure."),
                "DRAWDOWN_STRESS": ("RISK_OVERLAY", 0.95, "Primary job is to force cash or defensive sizing."),
                "INSUFFICIENT_HISTORY": ("RISK_OVERLAY", 0.50, "Delay decisions until enough history accumulates."),
            },
        },
    }

    rows: list[dict[str, Any]] = []
    posture_rank = {
        "BLOCK": 0,
        "OBSERVE_ONLY": 1,
        "REDUCE": 2,
        "ALLOW_PROXY": 3,
        "RISK_OVERLAY": 4,
    }
    for family, spec in profiles.items():
        for regime in regimes:
            posture, score, explanation = spec["rule"].get(
                regime,
                ("OBSERVE_ONLY", 0.20, "Regime label is known locally, but no specific sleeve rule has been validated."),
            )
            rows.append(
                {
                    "strategy_family": family,
                    "strategies": spec["strategies"],
                    "regime_label": regime,
                    "posture": posture,
                    "score": score,
                    "posture_rank": posture_rank[posture],
                    "why": explanation,
                    "main_failure_mode": spec["default_failure"],
                    "allowed_use": _regime_posture_allowed_use(posture),
                }
            )
    matrix = pd.DataFrame(rows)
    summary = []
    for family, family_rows in matrix.groupby("strategy_family", sort=False):
        best = family_rows.sort_values(["score", "posture_rank"], ascending=False).iloc[0]
        blocked = int((family_rows["posture"] == "BLOCK").sum())
        summary.append(
            {
                "strategy_family": family,
                "best_regime": best["regime_label"],
                "best_posture": best["posture"],
                "blocked_regimes": blocked,
                "operating_rule": _family_operating_rule(family),
            }
        )
    return {
        "status": "STRATEGY_REGIME_ROUTER_DIAGNOSTIC_ONLY",
        "matrix": matrix,
        "summary": pd.DataFrame(summary),
        "promotion_allowed": False,
        "backtest_performed": False,
        "provider_query_performed": False,
        "regimes_mapped": len(regimes),
        "families_mapped": len(profiles),
        "interpretation": (
            "This is a risk-routing map derived from local artifacts and documented failure modes. "
            "It can explain when to block, reduce, observe, or use a sleeve as an overlay, but it is not a promoted strategy."
        ),
    }


def infer_current_market_regime(regime_map: pd.DataFrame) -> dict[str, Any]:
    """Infer the current market regime from the latest local regime-map date."""

    if regime_map.empty or not {"date", "regime_label"}.issubset(regime_map.columns):
        return {
            "status": "CURRENT_REGIME_UNAVAILABLE",
            "regime_label": "RANGE_NORMAL",
            "as_of_date": "",
            "confidence": 0.0,
            "symbol_count": 0,
            "provider_query_performed": False,
            "backtest_performed": False,
            "promotion_allowed": False,
        }
    frame = regime_map.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame = frame.dropna(subset=["date", "regime_label"])
    if frame.empty:
        return {
            "status": "CURRENT_REGIME_UNAVAILABLE",
            "regime_label": "RANGE_NORMAL",
            "as_of_date": "",
            "confidence": 0.0,
            "symbol_count": 0,
            "provider_query_performed": False,
            "backtest_performed": False,
            "promotion_allowed": False,
        }
    latest_date = frame["date"].max()
    latest = frame[frame["date"].eq(latest_date)]
    counts = latest["regime_label"].astype(str).value_counts()
    top_label = str(counts.index[0])
    top_count = int(counts.iloc[0])
    symbol_count = int(len(latest))
    confidence = float(top_count / symbol_count) if symbol_count else 0.0
    distribution = [
        {"regime_label": str(label), "symbol_days": int(count)}
        for label, count in counts.items()
    ]
    return {
        "status": "CURRENT_REGIME_INFERRED_FROM_LOCAL_MAP",
        "regime_label": top_label,
        "as_of_date": latest_date.strftime("%Y-%m-%d"),
        "confidence": confidence,
        "symbol_count": symbol_count,
        "distribution": distribution,
        "interpretation": (
            "Latest-date majority vote across the local large-cap/ETF regime map. "
            "This chooses the default router state before portfolio diagnostics; it is not learned from portfolio returns."
        ),
        "provider_query_performed": False,
        "backtest_performed": False,
        "promotion_allowed": False,
    }


def _regime_posture_allowed_use(posture: str) -> str:
    return {
        "BLOCK": "Do not route capital or proxy research through this family in this regime.",
        "OBSERVE_ONLY": "Use only as context or watchlist evidence; no sizing decision.",
        "REDUCE": "If tested, use smaller sizing and stricter gates than normal.",
        "ALLOW_PROXY": "May be explored locally, but remains non-promotable until true data gates pass.",
        "RISK_OVERLAY": "Can govern exposure or sampling quality; not a standalone alpha sleeve.",
    }[posture]


def _family_operating_rule(family: str) -> str:
    return {
        "Momentum": "Use only in clean uptrends and cap exposure; archived evidence is outlier-sensitive.",
        "Mean Reversion": "Only range-like regimes are conceptually friendly; block stress dip-buying.",
        "Event Catalyst": "Treat as volatility/risk context until PIT direction data is admissible.",
        "Dollar-Bar Microstructure": "Use as a measurement layer before testing alpha, not as a signal.",
        "9:30 AM ORB": "Keep as exploratory intraday research; median gate must improve before sizing.",
        "Regime Risk Engine": "Always allowed as governance because it blocks or reduces risk rather than adding alpha.",
    }[family]


def build_regime_aware_portfolio_component_set(
    components: list[dict[str, Any]],
    strategy_router: dict[str, Any],
    active_regime: str,
) -> dict[str, Any]:
    """Filter portfolio components through the diagnostic regime router."""

    matrix = strategy_router.get("matrix", pd.DataFrame()) if isinstance(strategy_router, dict) else pd.DataFrame()
    if not isinstance(matrix, pd.DataFrame) or matrix.empty or not {"regime_label", "strategy_family", "posture"}.issubset(matrix):
        return {
            "status": "REGIME_AWARE_COMPONENT_FILTER_UNAVAILABLE",
            "active_regime": active_regime,
            "allowed_components": [],
            "blocked_components": list(components),
            "contract_rows": [],
            "promotion_allowed": False,
            "provider_query_performed": False,
            "backtest_performed": False,
        }
    regime_rows = matrix[matrix["regime_label"].astype(str).eq(str(active_regime))].copy()
    posture_by_family = {
        str(row["strategy_family"]): row.to_dict()
        for _, row in regime_rows.iterrows()
    }
    allowed_components: list[dict[str, Any]] = []
    blocked_components: list[dict[str, Any]] = []
    contract_rows: list[dict[str, Any]] = []
    allowed_postures = {"REDUCE", "ALLOW_PROXY", "RISK_OVERLAY"}
    for component in components:
        family = _portfolio_component_strategy_family(component)
        router_row = posture_by_family.get(family, {})
        posture = str(router_row.get("posture", "OBSERVE_ONLY"))
        action = "ALLOW" if posture in allowed_postures else "BLOCK"
        enriched = {
            **component,
            "regime_family": family,
            "regime_posture": posture,
            "regime_weight_multiplier": _regime_weight_multiplier(posture),
            "regime_filter_reason": router_row.get("why", "No explicit regime rule; defaulting to observe-only."),
        }
        if action == "ALLOW":
            allowed_components.append(enriched)
        else:
            blocked_components.append(enriched)
        contract_rows.append(
            {
                "component_id": component.get("component_id"),
                "strategy_name": component.get("strategy_name"),
                "template": component.get("template"),
                "strategy_family": family,
                "active_regime": active_regime,
                "router_posture": posture,
                "portfolio_action": action,
                "weight_multiplier": _regime_weight_multiplier(posture),
                "reason": enriched["regime_filter_reason"],
            }
        )
    return {
        "status": "REGIME_AWARE_COMPONENT_FILTER_COMPLETE",
        "active_regime": active_regime,
        "allowed_components": allowed_components,
        "blocked_components": blocked_components,
        "contract_rows": contract_rows,
        "promotion_allowed": False,
        "provider_query_performed": False,
        "backtest_performed": False,
    }


def build_regime_switching_portfolio_diagnostic(
    components: list[dict[str, Any]],
    regime_map: pd.DataFrame,
    strategy_router: dict[str, Any],
) -> dict[str, Any]:
    """Replay a local/proxy portfolio that changes sleeve eligibility by regime."""

    return_matrix = build_component_return_matrix(components)
    if return_matrix.empty:
        return {
            "status": "REGIME_SWITCHING_PORTFOLIO_UNAVAILABLE",
            "summary": {
                "dynamic_total_net_return": 0.0,
                "static_total_net_return": 0.0,
                "dynamic_max_drawdown": 0.0,
                "static_max_drawdown": 0.0,
                "period_count": 0,
            },
            "dynamic_curve": [],
            "static_curve": [],
            "regime_usage": [],
            "promotion_allowed": False,
            "provider_query_performed": False,
            "backtest_performed": False,
        }
    regime_by_period = _regime_label_by_period(return_matrix.index, regime_map)
    component_ids = [str(component.get("component_id")) for component in components]
    component_by_id = {str(component.get("component_id")): component for component in components}
    # Static baseline: equal weight over components ACTUALLY ALIVE in each
    # period. Components that didn't exist in a period drop out of both the
    # numerator and the denominator instead of being treated as 0% returns.
    present_ids = [cid for cid in component_ids if cid in return_matrix.columns]
    static_returns = _active_period_mean(return_matrix.reindex(columns=present_ids)).fillna(0.0)
    dynamic_returns: list[float] = []
    dynamic_curve: list[dict[str, Any]] = []
    usage: dict[str, dict[str, int]] = {}
    filter_by_regime = {
        regime: build_regime_aware_portfolio_component_set(components, strategy_router, regime)
        for regime in sorted(set(regime_by_period.values()))
    }
    for period in return_matrix.index:
        active_regime = regime_by_period.get(str(period), "RANGE_NORMAL")
        filtered = filter_by_regime[active_regime]
        allowed = list(filtered.get("allowed_components", []))
        blocked = list(filtered.get("blocked_components", []))
        weighted_ids = [
            (str(component.get("component_id")), float(component.get("regime_weight_multiplier", 1.0) or 0.0))
            for component in allowed
            if str(component.get("component_id")) in return_matrix.columns and float(component.get("regime_weight_multiplier", 1.0) or 0.0) > 0
        ]
        # NaN-aware weighting: only count components alive in this period.
        alive_weighted = [
            (component_id, multiplier)
            for component_id, multiplier in weighted_ids
            if pd.notna(return_matrix.loc[period, component_id])
        ]
        active_total = sum(multiplier for _, multiplier in alive_weighted)
        if active_total > 0:
            period_return = sum(
                float(return_matrix.loc[period, component_id]) * (multiplier / len(alive_weighted))
                for component_id, multiplier in alive_weighted
            )
        else:
            period_return = 0.0
        dynamic_returns.append(period_return)
        usage_row = usage.setdefault(active_regime, {"periods": 0, "allowed": 0, "blocked": 0})
        usage_row["periods"] += 1
        usage_row["allowed"] += len(allowed)
        usage_row["blocked"] += len(blocked)
        dynamic_curve.append(
            {
                "period": str(period),
                "active_regime": active_regime,
                "portfolio_return": round(float(period_return), 8),
                "allowed_component_ids": [component_id for component_id, _ in weighted_ids],
                "blocked_component_ids": [str(component.get("component_id")) for component in blocked if str(component.get("component_id")) in component_by_id],
            }
        )
    dynamic = pd.Series(dynamic_returns, index=return_matrix.index, dtype=float)
    paths, aggregation_mode = _shared_curves(
        pd.DataFrame({"dynamic": dynamic, "static": static_returns}),
        additive=any(c.get("return_kind") == "trade_sum" for c in components),
    )
    dynamic_cumulative, static_cumulative = paths["dynamic"], paths["static"]
    dynamic_drawdown = _drawdown(dynamic_cumulative, aggregation_mode)
    static_drawdown = _drawdown(static_cumulative, aggregation_mode)
    for row in dynamic_curve:
        period = row["period"]
        row["cumulative_net_return"] = round(float(dynamic_cumulative.loc[period]), 8)
        row["drawdown"] = round(float(dynamic_drawdown.loc[period]), 8)
    static_curve = [
        {
            "period": str(period),
            "portfolio_return": round(float(static_returns.loc[period]), 8),
            "cumulative_net_return": round(float(static_cumulative.loc[period]), 8),
            "drawdown": round(float(static_drawdown.loc[period]), 8),
        }
        for period in return_matrix.index
    ]
    regime_usage = [
        {
            "regime_label": regime,
            "periods": values["periods"],
            "average_allowed_components": round(values["allowed"] / max(values["periods"], 1), 4),
            "average_blocked_components": round(values["blocked"] / max(values["periods"], 1), 4),
        }
        for regime, values in sorted(usage.items())
    ]
    # Report compounded totals so dynamic/static delta is a portfolio
    # return, not a sum of per-period stream values.
    dynamic_total = float(dynamic_cumulative.iloc[-1]) if not dynamic_cumulative.empty else 0.0
    static_total = float(static_cumulative.iloc[-1]) if not static_cumulative.empty else 0.0
    return {
        "status": "REGIME_SWITCHING_PORTFOLIO_DIAGNOSTIC_ONLY",
        "summary": {
            "aggregation_mode": aggregation_mode,
            "dynamic_total_net_return": round(dynamic_total, 8),
            "static_total_net_return": round(static_total, 8),
            "dynamic_vs_static_delta": round(dynamic_total - static_total, 8),
            "dynamic_max_drawdown": round(float(dynamic_drawdown.min() if not dynamic_drawdown.empty else 0.0), 8),
            "static_max_drawdown": round(float(static_drawdown.min() if not static_drawdown.empty else 0.0), 8),
            "period_count": int(len(return_matrix)),
            "component_count": int(len(components)),
        },
        "dynamic_curve": dynamic_curve,
        "static_curve": static_curve,
        "regime_usage": regime_usage,
        "interpretation": (
            "Local/proxy replay of a portfolio that changes eligible strategy sleeves by market regime. "
            "The regime rule is applied before returns are read, so this is a governance diagnostic rather than optimization evidence."
        ),
        "promotion_allowed": False,
        "provider_query_performed": False,
        "backtest_performed": False,
    }


def _regime_label_by_period(periods: pd.Index, regime_map: pd.DataFrame) -> dict[str, str]:
    from src.experiments.regime_portfolio_studio import regime_label_by_period

    return regime_label_by_period(periods, regime_map)


def _portfolio_component_strategy_family(component: dict[str, Any]) -> str:
    from src.experiments.regime_portfolio_studio import component_strategy_family

    return component_strategy_family(component)


def _regime_weight_multiplier(posture: str) -> float:
    return {
        "BLOCK": 0.0,
        "OBSERVE_ONLY": 0.0,
        "REDUCE": 0.5,
        "ALLOW_PROXY": 1.0,
        "RISK_OVERLAY": 1.0,
    }.get(str(posture), 0.0)


def strategy_rows(ledger: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for profile in STRATEGY_PROFILES:
        matched = _match_strategy_rows(ledger, profile)
        decisions = matched["decision"].dropna().astype(str).tolist() if not matched.empty else []
        promoted = bool(matched["promotion_allowed"].astype(str).str.lower().eq("true").any()) if "promotion_allowed" in matched else False
        rows.append(
            {
                "key": profile.key,
                "name": profile.name,
                "family": profile.family,
                "runs": int(len(matched)),
                "status": classify_strategy_status(decisions, promoted),
                "thesis": profile.thesis,
                "mechanism": profile.mechanism,
                "primary_decision": decisions[-1] if decisions else "NOT_RUN_IN_LEDGER",
            }
        )
    return pd.DataFrame(rows)


def strategy_detail(profile_key: str, ledger: pd.DataFrame) -> dict[str, Any]:
    profile = next(item for item in STRATEGY_PROFILES if item.key == profile_key)
    matched = _match_strategy_rows(ledger, profile)
    return {
        "profile": profile,
        "runs": matched,
        "status": strategy_rows(ledger).set_index("key").loc[profile_key, "status"],
        "flow_nodes": profile.demonstration,
        "flow_edges": list(zip(profile.demonstration[:-1], profile.demonstration[1:])),
    }


def classify_strategy_status(decisions: list[str], promoted: bool) -> str:
    joined = " ".join(decisions).upper()
    if promoted:
        return "PROMOTED"
    if "BLOCK" in joined or "INSUFFICIENT" in joined:
        return "BLOCKED"
    if "ARCHIVE" in joined or "NO_PROMOTION" in joined or "NO_STRATEGY" in joined:
        return "ARCHIVED"
    if decisions:
        return "DIAGNOSTIC"
    return "NOT RUN"


def governance_metrics(payload: dict[str, Any]) -> dict[str, Any]:
    ledger = payload["ledger"]
    phase = payload["phase_summary"]
    final_decision = payload["final_decision"]
    if ledger.empty:
        return {
            "decision_count": 0,
            "promoted_strategy_count": 0,
            "provider_query_rows": 0,
            "backtest_rows": 0,
            "final_policy": "UNKNOWN",
            "completed_points": 0,
        }
    return {
        "decision_count": int(phase.get("decision_count", len(ledger))),
        "promoted_strategy_count": int(phase.get("promoted_strategy_count", 0)),
        "provider_query_rows": int(phase.get("provider_query_rows", 0)),
        "backtest_rows": int(phase.get("backtest_rows", 0)),
        "final_policy": str(phase.get("final_policy", "UNKNOWN")),
        "completed_points": int(final_decision.get("completed_points", 0)),
    }


def project_capability_rows() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"area": "Governance", "capability": "Pre-run gates, blocked actions, explicit final decisions", "state": "active"},
            {"area": "Validation", "capability": "CPCV, DSR, Neff, outlier/top-k dependency checks", "state": "active"},
            {"area": "Data Quality", "capability": "Provider entitlement checks, PIT/revision metadata blocking", "state": "active"},
            {"area": "Cost Realism", "capability": "500 bps taker model and median/cost gates", "state": "active"},
            {"area": "Microstructure", "capability": "RTH remapping, dollar bars, SEC event timing, liquidity diagnostics", "state": "active"},
            {"area": "Execution Safety", "capability": "No paper/live trading, no short selling, no promotion without gate", "state": "locked"},
            {"area": "Future UX", "capability": "User strategy builder and result explorer", "state": "planned"},
        ]
    )


def orb_930_backtest_payload(root: Path = Path(".")) -> dict[str, Any]:
    output_dir = root / ORB_930_OUTPUT_DIR
    decision = load_json(output_dir / "final_decision.json")
    summary = load_csv(output_dir / "summary.csv")
    trades = load_csv(output_dir / "trades.csv")
    report_path = output_dir / "orb_930_report.md"
    best = decision.get("best_configuration", {}) if decision else {}
    by_symbol = pd.DataFrame()
    if not trades.empty and "symbol" in trades.columns:
        by_symbol = trades.groupby("symbol", as_index=False).size().rename(columns={"size": "trades"})
    return {
        "available": bool(decision),
        "decision": decision,
        "summary": summary,
        "trades": trades,
        "by_symbol": by_symbol,
        "best": best,
        "report_path": str(report_path),
        "report_text": report_path.read_text(encoding="utf-8") if report_path.exists() else "",
    }


def delisted_data_source_gate_payload(root: Path = Path(".")) -> dict[str, Any]:
    gate_dir = root / DELISTED_DATA_SOURCE_GATE_DIR
    manifest = load_json(gate_dir / "delisted_data_source_gate_manifest.json")
    matrix = load_csv(gate_dir / "candidate_source_matrix.csv")
    requirements = load_csv(gate_dir / "pdufa_real_backtest_unlock_requirements.csv")
    decision_rule = load_csv(gate_dir / "source_decision_rule.csv")
    admissible = []
    if not matrix.empty and "gate_status" in matrix.columns:
        admissible = matrix[matrix["gate_status"].astype(str).str.lower().eq("admissible")]["provider"].astype(str).tolist()
    return {
        "manifest": manifest,
        "candidate_source_matrix": matrix,
        "unlock_requirements": requirements,
        "decision_rule": decision_rule,
        "admissible_sources": admissible,
    }


def project_lifecycle_rows() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "phase": "1. Infrastructure hardening",
                "idea_source": "Initial trading lab architecture",
                "what_happened": "The project first built the research skeleton: reproducible runs, local artifacts, provider-aware data loading, final decisions, and testable gates.",
                "lesson": "Before looking for alpha, the lab needed a way to make every result auditable and repeatable.",
            },
            {
                "phase": "2. Momentum falsification",
                "idea_source": "XMOM and active-only momentum",
                "what_happened": "The first promising curves depended on a tiny number of extreme winners. Removing the top trades flipped the result.",
                "lesson": "A strategy that survives only because of a few outliers is not a durable edge; it is lottery exposure.",
            },
            {
                "phase": "3. Catalyst and gap probes",
                "idea_source": "Earnings, SEC 8-K, GapRev, RTH remapping",
                "what_happened": "The lab found real volatility regimes, especially around SEC 8-K events, but long-only direction and daily-gap assumptions failed under timestamp and cost realism.",
                "lesson": "Market shocks are real, but volatility is not direction. RTH-native timing matters more than appealing daily candles.",
            },
            {
                "phase": "4. Data-quality wall",
                "idea_source": "PEAD, Alpha Vantage, Intrinio, SEC EDGAR",
                "what_happened": "PEAD remained theoretically attractive, but free data could not provide point-in-time consensus metadata with enough audit quality.",
                "lesson": "A correct hypothesis must still be blocked when the data cannot prove what was knowable at the time.",
            },
            {
                "phase": "5. Microstructure and SEC event expansion",
                "idea_source": "Dollar bars, Form 4, insider clusters, active-only Polygon universe",
                "what_happened": "Dollar bars improved data stability, but directional probes still failed. Form 4 cluster buying was data-starved in the mini-universe. Active-only exploration was marked non-promotable.",
                "lesson": "Cleaner data representation helps the lab see better, but it does not manufacture alpha.",
            },
            {
                "phase": "6. Strategic closure",
                "idea_source": "Regime map and risk-engine transition",
                "what_happened": "After repeated honest archives, the lab stopped trying to promote small-cap/free-data directional alpha and reframed itself as a risk-regime engine and strategy validation platform.",
                "lesson": "The project did not fail to find a story; it succeeded at refusing weak stories.",
            },
        ]
    )


def build_workbench_manifest(
    *,
    name: str,
    template: str,
    universe: str,
    holding_period_days: int,
    cost_bps: int,
    allow_provider_query: bool,
    strategy_mode: str = "Auto",
    custom_rules: dict[str, Any] | None = None,
) -> dict[str, Any]:
    selected = WORKBENCH_TEMPLATES.get(template, WORKBENCH_TEMPLATES["Momentum"])
    holding = int(holding_period_days)
    requested_mode = strategy_mode if strategy_mode in {"Auto", "Trading", "Investment"} else "Auto"
    analysis_mode = "Investment" if (requested_mode == "Investment" or (requested_mode == "Auto" and holding > 30)) else "Trading"
    normalized_custom_rules = _normalize_workbench_custom_rules(custom_rules)
    return {
        "strategy_name": name.strip() or "UNTITLED_STRATEGY",
        "template": template,
        "universe": universe,
        "holding_period_days": holding,
        "requested_mode": requested_mode,
        "analysis_mode": analysis_mode,
        "cost_bps": int(cost_bps),
        "provider_query_allowed": bool(allow_provider_query),
        "promotion_allowed": False,
        "custom_rules": normalized_custom_rules,
        "signal_contract": selected["signal"],
        "entry_rule": selected["entry_rule"],
        "exit_rule": selected["exit_rule"],
        "known_failure_mode": selected["failure_mode"],
        "required_data": selected["required_data"],
        "first_gate": selected["default_gate"],
        "chart_requirement": selected["chart_hint"],
        "next_step": "Generate a pre-run gate before any backtest or provider query.",
    }


def _normalize_workbench_custom_rules(custom_rules: dict[str, Any] | None) -> dict[str, Any]:
    rules = custom_rules or {}
    allowed_signals = {"momentum_21d", "momentum_5d", "dip_2d", "low_vol_5d", "volume_shock", "dollar_volume_shock"}
    allowed_filters = {"none", "positive_5d", "negative_5d", "volume_above_20d", "low_volatility_20d"}
    allowed_exits = {"holding_period", "risk_box"}
    signal = str(rules.get("signal", "momentum_21d")).strip().lower()
    if signal not in allowed_signals:
        signal = "momentum_21d"
    selection = str(rules.get("selection", "top")).strip().lower()
    if selection not in {"top", "bottom"}:
        selection = "top"
    try:
        entries_per_symbol = int(rules.get("entries_per_symbol", 20))
    except (TypeError, ValueError):
        entries_per_symbol = 20
    entries_per_symbol = max(1, min(200, entries_per_symbol))
    raw_allowed = rules.get("allowed_symbols", [])
    if isinstance(raw_allowed, str):
        allowed_symbols = [symbol.strip().upper() for symbol in raw_allowed.replace("\n", ",").split(",")]
    elif isinstance(raw_allowed, list):
        allowed_symbols = [str(symbol).strip().upper() for symbol in raw_allowed]
    else:
        allowed_symbols = []
    allowed_symbols = sorted({symbol for symbol in allowed_symbols if symbol})
    market_filter = str(rules.get("market_filter", "none")).strip().lower()
    if market_filter not in allowed_filters:
        market_filter = "none"
    exit_policy = str(rules.get("exit_policy", "holding_period")).strip().lower()
    if exit_policy not in allowed_exits:
        exit_policy = "holding_period"
    try:
        stop_loss_pct = float(rules.get("stop_loss_pct", 15))
    except (TypeError, ValueError):
        stop_loss_pct = 15.0
    try:
        take_profit_pct = float(rules.get("take_profit_pct", 30))
    except (TypeError, ValueError):
        take_profit_pct = 30.0
    stop_loss_pct = round(max(1.0, min(80.0, stop_loss_pct)), 2)
    take_profit_pct = round(max(1.0, min(500.0, take_profit_pct)), 2)
    return {
        "signal": signal,
        "selection": selection,
        "entries_per_symbol": entries_per_symbol,
        "allowed_symbols": allowed_symbols,
        "market_filter": market_filter,
        "exit_policy": exit_policy,
        "stop_loss_pct": stop_loss_pct,
        "take_profit_pct": take_profit_pct,
    }


def build_workbench_flow_nodes(manifest: dict[str, Any]) -> list[str]:
    return [
        f"Template: {manifest['template']}",
        "Data contract",
        "Entry rule",
        "Exit rule",
        f"Gate: {manifest['first_gate']}",
        "Pre-run manifest",
    ]


def build_workbench_chart_story(manifest: dict[str, Any], *, price_file: str | Path = PRICE_FILE) -> dict[str, Any]:
    template_to_profile = {
        "Momentum": "xmom",
        "Mean Reversion": "gaprev",
        "Catalyst": "sec8k",
        "PEAD": "pead",
        "Form 4 Cluster Buying": "form4",
        "LowVol Tradability": "lowvol",
        "Dollar-Bar Microstructure": "dollarbar",
        "Regime Filter": "regime",
        "PDUFA Run-Up": "sec8k",
        "13D Activist Follow-On": "form4",
        "9:30 AM ORB": "gaprev",
    }
    story = build_strategy_chart_story(template_to_profile.get(str(manifest["template"]), "xmom"), price_file=price_file)
    story["title"] = f"Chart preview: {manifest['strategy_name']} on {story['symbol']}"
    story["explanation"] = manifest["chart_requirement"]
    labels = ["ENTRY: " + manifest["entry_rule"], "EXIT: " + manifest["exit_rule"], "GATE: " + manifest["first_gate"]]
    markers = story.get("markers", [])
    for index, label in enumerate(labels):
        if index < len(markers):
            markers[index]["label"] = label
    story["markers"] = markers
    return story


def validate_workbench_manifest(manifest: dict[str, Any]) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    strategy_name = str(manifest.get("strategy_name", "")).strip()
    universe = str(manifest.get("universe", ""))
    template = str(manifest.get("template", ""))
    provider_allowed = bool(manifest.get("provider_query_allowed", False))
    required_data = [str(item).lower() for item in manifest.get("required_data", [])]
    cost_bps = int(manifest.get("cost_bps", 0))
    holding_period = int(manifest.get("holding_period_days", 0))

    rows.append(_validation_row("Named hypothesis", bool(strategy_name and strategy_name != "UNTITLED_STRATEGY"), "Strategy needs a stable ledger name."))
    rows.append(_validation_row("Cost model declared", cost_bps >= 0, f"{cost_bps} bps round-trip cost is part of the hypothesis."))
    rows.append(_validation_row("Holding period declared", holding_period > 0, f"{holding_period} days declared before any result is seen."))

    needs_external = any(token in " ".join(required_data) for token in ["event timestamp", "consensus eps", "fda", "schedule 13d", "sec form 4"])
    if needs_external and not provider_allowed:
        rows.append({"check": "Provider permission", "status": "BLOCK", "detail": f"{template} needs external/event data; provider query is not allowed."})
    else:
        rows.append({"check": "Provider permission", "status": "PASS", "detail": "No external query needed, or the query is explicitly allowed after a gate."})

    if "active-only" in universe:
        rows.append({"check": "Universe bias", "status": "WARN", "detail": "Active-only universe is exploratory and cannot promote without delisted/PIT coverage."})
    elif "custom universe pending" in universe:
        rows.append({"check": "Universe bias", "status": "BLOCK", "detail": "Custom universe must be validated before a controlled backtest."})
    else:
        rows.append({"check": "Universe bias", "status": "PASS", "detail": "Universe is compatible with a controlled local dry-run."})

    rows.append({"check": "Promotion lock", "status": "PASS", "detail": "Promotion remains false until all downstream gates pass."})
    return pd.DataFrame(rows)


def workbench_gate_is_valid(validation_rows: pd.DataFrame) -> bool:
    if validation_rows.empty or "status" not in validation_rows.columns:
        return False
    return not validation_rows["status"].astype(str).eq("BLOCK").any()


def build_workbench_pre_run_gate(manifest: dict[str, Any], validation_rows: pd.DataFrame) -> dict[str, Any]:
    return {
        "gate_id": "USER-STRATEGY-PRE-RUN-GATE-DRAFT",
        "strategy_name": manifest["strategy_name"],
        "template": manifest["template"],
        "analysis_mode": manifest.get("analysis_mode", "Trading"),
        "provider_query_allowed": manifest["provider_query_allowed"],
        "promotion_allowed": False,
        "gate_valid": workbench_gate_is_valid(validation_rows),
        "checks": validation_rows.to_dict("records"),
        "blocked_actions": ["live_trading", "paper_trading", "promotion_without_final_decision"],
        "next_allowed_action": "controlled_local_dry_run" if workbench_gate_is_valid(validation_rows) else "fix_blocking_validation_rows",
    }


def workbench_manifest_signature(manifest: dict[str, Any]) -> str:
    signature_fields = {
        "simulation_version": "trailing-close-r2",
        "strategy_name": manifest.get("strategy_name"),
        "template": manifest.get("template"),
        "universe": manifest.get("universe"),
        "holding_period_days": manifest.get("holding_period_days"),
        "requested_mode": manifest.get("requested_mode"),
        "analysis_mode": manifest.get("analysis_mode"),
        "cost_bps": manifest.get("cost_bps"),
        "provider_query_allowed": manifest.get("provider_query_allowed"),
        "signal_contract": manifest.get("signal_contract"),
        "entry_rule": manifest.get("entry_rule"),
        "exit_rule": manifest.get("exit_rule"),
        "first_gate": manifest.get("first_gate"),
        "custom_rules": manifest.get("custom_rules"),
    }
    payload = json.dumps(signature_fields, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _validation_summary(validation_rows: pd.DataFrame) -> dict[str, int]:
    if validation_rows.empty or "status" not in validation_rows.columns:
        return {"pass": 0, "warn": 0, "block": 1}
    counts = validation_rows["status"].astype(str).str.upper().value_counts().to_dict()
    return {
        "pass": int(counts.get("PASS", 0)),
        "warn": int(counts.get("WARN", 0)),
        "block": int(counts.get("BLOCK", 0)),
    }


def build_controlled_backtest_preview(
    manifest: dict[str, Any],
    validation_rows: pd.DataFrame,
    *,
    price_file: str | Path = PRICE_FILE,
    _panel: pd.DataFrame | None = None,
    _trade_cache: dict | None = None,
) -> dict[str, Any]:
    manifest_signature = workbench_manifest_signature(manifest)
    validation_summary = _validation_summary(validation_rows)
    panel = _load_workbench_price_panel(manifest, price_file=price_file) if _panel is None else _panel
    data_scope_preview = build_workbench_data_scope_preview(manifest, price_file=price_file, _panel=panel)
    base_report = {
        "manifest_signature": manifest_signature,
        "strategy_name": manifest["strategy_name"],
        "template": manifest["template"],
        "universe": manifest["universe"],
        "holding_period_days": int(manifest["holding_period_days"]),
        "requested_mode": manifest.get("requested_mode", "Auto"),
        "analysis_mode": manifest.get("analysis_mode", "Trading"),
        "cost_bps": int(manifest["cost_bps"]),
        "provider_query_allowed": bool(manifest["provider_query_allowed"]),
        "validation_summary": validation_summary,
        "data_scope_preview": data_scope_preview,
        "promotion_allowed": False,
    }
    if not workbench_gate_is_valid(validation_rows):
        return {
            **base_report,
            "status": "BLOCKED",
            "reason": "Validation panel contains blocking rows.",
            "trades": 0,
            "decision": "DRY_RUN_BLOCKED",
            "why": "The workbench refuses to simulate a strategy while any pre-run validation row is BLOCK.",
            "risk_notes": [
                "Fix the blocking rows before any local preview.",
                "No provider query, paper trade, live trade, or promotion is allowed from this state.",
            ],
            "next_actions": ["Resolve BLOCK checks", "Re-run the controlled dry-run on the updated manifest"],
            "dry_run_rows": validation_rows.to_dict("records"),
        }
    # Only the cost changes across fee tiers for a factory recipe. Reuse
    # entries/exits for the duration of this call's factory, never across roots.
    cache_key = (manifest["universe"], manifest["template"], int(manifest["holding_period_days"]))
    if _trade_cache is not None and cache_key in _trade_cache:
        gross_trades, local_summary = _trade_cache[cache_key]
        fee = round(int(manifest["cost_bps"]) / 10_000, 6)
        local_trades = [
            {**trade, "cost_return": fee, "net_return": round(trade["gross_return"] - fee, 6)}
            for trade in gross_trades
        ]
    else:
        local_trades, local_summary = _build_local_workbench_trades(manifest, price_file=price_file, _panel=panel)
        if _trade_cache is not None:
            _trade_cache[cache_key] = (local_trades, local_summary)
    if not local_trades:
        return {
            **base_report,
            "status": "BLOCKED",
            "reason": "No local archived price rows were available for this manifest.",
            "trades": 0,
            "decision": "LOCAL_DRY_RUN_BLOCKED_NO_DATA",
            "why": "The workbench can only run a controlled local dry-run when the archived price panel has enough rows per symbol.",
            "risk_notes": ["No provider query was attempted.", "No synthetic trades were invented to fill the gap."],
            "next_actions": ["Attach a valid local price panel", "Re-run the controlled dry-run"],
            "dry_run_rows": [{"metric": "Local data", "value": "missing_or_insufficient", "interpretation": "The runner refused to fabricate trades."}],
        }
    gross_return_sum = round(sum(float(row["gross_return"]) for row in local_trades), 6)
    net_return_sum = round(sum(float(row["net_return"]) for row in local_trades), 6)
    average_net_return = round(net_return_sum / len(local_trades), 6)
    cost_drag = round(int(manifest["cost_bps"]) / 10000, 6)
    net_edge_proxy = average_net_return
    diagnostic_score = round(average_net_return * 100, 4)
    equity_curve = _build_workbench_equity_curve(local_trades)
    analysis_mode = str(manifest.get("analysis_mode", "Trading"))
    portfolio_diagnostics = _build_workbench_portfolio_diagnostics(local_trades, equity_curve, int(manifest["holding_period_days"]), analysis_mode)
    bias_warnings = _build_workbench_bias_warnings(manifest, local_summary, portfolio_diagnostics)
    robustness_panel = _build_workbench_robustness_panel(local_trades, int(manifest["cost_bps"]), analysis_mode=analysis_mode, portfolio_diagnostics=portfolio_diagnostics)
    automatic_verdict = _build_workbench_verdict(robustness_panel, validation_summary, analysis_mode=analysis_mode, portfolio_diagnostics=portfolio_diagnostics, bias_warnings=bias_warnings)
    markdown_report = _build_workbench_markdown_report(manifest, local_summary, robustness_panel, automatic_verdict, local_trades, portfolio_diagnostics, bias_warnings)
    visual_diagnostics = build_workbench_visual_diagnostics(
        {
            "trade_rows": local_trades,
            "equity_curve": equity_curve,
            "robustness_panel": robustness_panel,
            "automatic_verdict": automatic_verdict,
            "cost_breakdown": {
                "round_trip_cost_bps": int(manifest["cost_bps"]),
                "cost_drag_proxy": cost_drag,
                "gross_return_sum": gross_return_sum,
                "net_return_sum": net_return_sum,
                "average_net_return": average_net_return,
                "net_edge_proxy": net_edge_proxy,
            },
        }
    )
    decision = "DRY_RUN_READY"
    if validation_summary["warn"] > 0:
        decision = "LOCAL_DRY_RUN_COMPLETE_WITH_WARNINGS"
    else:
        decision = "LOCAL_DRY_RUN_COMPLETE_NO_PROMOTION"
    return {
        **base_report,
        "status": "DRY_RUN_READY",
        "scope": "local archived price runner",
        "simulated_trades": len(local_trades),
        "diagnostic_score": diagnostic_score,
        "decision": decision,
        "gross_edge_proxy": gross_return_sum,
        "cost_drag_proxy": cost_drag,
        "time_drag_proxy": 0,
        "net_edge_proxy": net_edge_proxy,
        "why": _workbench_why_text(manifest, automatic_verdict),
        "local_data_summary": local_summary,
        "trade_rows": local_trades,
        "equity_curve": equity_curve,
        "portfolio_diagnostics": portfolio_diagnostics,
        "bias_warnings": bias_warnings,
        "robustness_panel": robustness_panel,
        "automatic_verdict": automatic_verdict,
        "visual_diagnostics": visual_diagnostics,
        "markdown_report": markdown_report,
        "assumptions": [
            f"Template: {manifest['template']}",
            f"Universe: {manifest['universe']}",
            f"Analysis mode: {analysis_mode}",
            f"Holding period frozen before result: {manifest['holding_period_days']} days",
            f"Round-trip cost frozen before result: {manifest['cost_bps']} bps",
        ],
        "cost_breakdown": {
            "round_trip_cost_bps": int(manifest["cost_bps"]),
            "cost_drag_proxy": cost_drag,
            "gross_return_sum": gross_return_sum,
            "net_return_sum": net_return_sum,
            "average_net_return": average_net_return,
            "net_edge_proxy": net_edge_proxy,
        },
        "risk_notes": [
            "Dry-run uses archived local prices and simplified template rules.",
            "Event-heavy templates remain proxy simulations until real point-in-time event calendars are attached.",
            *[f"{warning['warning_id']}: {warning['message']}" for warning in bias_warnings],
            "Promotion remains false even when the dry-run is ready.",
            "A real backtest still requires a persisted pre-run gate and an approved runner.",
        ],
        "next_actions": [
            "Persist a real pre-run gate if this manifest is worth testing.",
            "Attach a real data source and backtest runner only after the gate exists.",
            "Review cost, sample-size, outlier, and PIT gates before any promotion decision.",
        ],
        "dry_run_rows": [
            {"metric": "Manifest signature", "value": manifest_signature, "interpretation": "Changes whenever name/template/universe/cost/holding/provider contract changes."},
            {"metric": "Validation PASS/WARN/BLOCK", "value": f"{validation_summary['pass']}/{validation_summary['warn']}/{validation_summary['block']}", "interpretation": "Any BLOCK disables the simulated run."},
            {"metric": "Local symbols", "value": local_summary["symbols"], "interpretation": "Symbols found in the archived price panel."},
            {"metric": "Gross return sum", "value": gross_return_sum, "interpretation": "Sum of local template-rule trade returns before costs."},
            {"metric": "Cost drag proxy", "value": cost_drag, "interpretation": "Cost model translated into a visible friction component."},
            {"metric": "Net return sum", "value": net_return_sum, "interpretation": "Local gross return sum after the declared round-trip cost model."},
            {"metric": "portfolio_diagnostics", "value": portfolio_diagnostics["mode"], "interpretation": "Portfolio-level diagnostics used when the strategy is evaluated as Investment/Convex Basket."},
        ],
        "next_step": "Persist a real pre-run gate before connecting this to the backtest runner.",
    }


def persist_workbench_run_bundle(
    manifest: dict[str, Any],
    validation_rows: pd.DataFrame,
    preview: dict[str, Any],
    *,
    root: Path = Path("."),
) -> dict[str, str]:
    signature = workbench_manifest_signature(manifest)
    artifact_dir = root / WORKBENCH_OUTPUT_DIR / signature
    artifact_dir.mkdir(parents=True, exist_ok=True)
    gate = build_workbench_pre_run_gate(manifest, validation_rows)
    manifest_path = artifact_dir / "strategy_manifest.json"
    gate_path = artifact_dir / "pre_run_gate.json"
    result_path = artifact_dir / "dry_run_result.json"
    trade_list_path = artifact_dir / "trade_list.csv"
    equity_curve_path = artifact_dir / "equity_curve.csv"
    markdown_report_path = artifact_dir / "dry_run_report.md"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    gate_path.write_text(json.dumps(gate, indent=2, sort_keys=True), encoding="utf-8")
    result_path.write_text(json.dumps(_json_safe(preview), indent=2, sort_keys=True), encoding="utf-8")
    pd.DataFrame(preview.get("trade_rows", [])).to_csv(trade_list_path, index=False)
    pd.DataFrame(preview.get("equity_curve", [])).to_csv(equity_curve_path, index=False)
    markdown_report_path.write_text(str(preview.get("markdown_report", "")), encoding="utf-8")
    return {
        "artifact_dir": str(artifact_dir),
        "manifest_path": str(manifest_path),
        "gate_path": str(gate_path),
        "result_path": str(result_path),
        "trade_list_path": str(trade_list_path),
        "equity_curve_path": str(equity_curve_path),
        "markdown_report_path": str(markdown_report_path),
    }


def build_workbench_strategy_package(manifest: dict[str, Any], validation_rows: pd.DataFrame, preview: dict[str, Any]) -> dict[str, Any]:
    signature = workbench_manifest_signature(manifest)
    gate = build_workbench_pre_run_gate(manifest, validation_rows)
    data_scope = build_workbench_data_scope_preview(manifest)
    readiness = build_workbench_backtest_readiness(manifest, validation_rows, preview)
    package_readme = "\n".join(
        [
            f"# Strategy Package: {manifest['strategy_name']}",
            "",
            "## Purpose",
            "",
            "This package is a governed bridge from Workbench dry-run to a future real backtest.",
            "It does not authorize paper trading, live trading, provider queries, or strategy promotion.",
            "",
            "## Current Status",
            "",
            f"- manifest_signature: `{signature}`",
            f"- template: `{manifest['template']}`",
            f"- analysis_mode: `{manifest.get('analysis_mode', 'Trading')}`",
            f"- readiness: `{readiness['overall_status']}`",
            f"- promotion_allowed: `false`",
            "",
            "## Required Next Step",
            "",
            readiness["next_user_action"],
            "",
            "## Files",
            "",
            "- `strategy_manifest.json`: frozen user hypothesis.",
            "- `pre_run_gate.json`: validation and blocked actions.",
            "- `data_contract.json`: required data, local coverage, and provider permissions.",
            "- `command_spec.json`: future runner contract; execution remains disabled.",
            "- `risk_policy.json`: cost, gate, and promotion rules.",
            "- `dry_run_report.md`: local diagnostic report.",
        ]
    )
    return {
        "strategy_manifest.json": manifest,
        "pre_run_gate.json": gate,
        "data_contract.json": {
            "manifest_signature": signature,
            "strategy_name": manifest["strategy_name"],
            "template": manifest["template"],
            "required_data": manifest.get("required_data", []),
            "universe": manifest.get("universe", ""),
            "data_scope": data_scope,
            "provider_query_allowed": bool(manifest.get("provider_query_allowed", False)),
            "raw_payload_retention_allowed": False,
            "pit_or_survivorship_warning": any("active-only" in str(manifest.get("universe", "")).lower() for _ in [0]),
            "missing_data_action": "block_real_backtest_or_mark_proxy_only",
        },
        "command_spec.json": {
            "manifest_signature": signature,
            "command_type": "future_governed_backtest_package",
            "module": "UNASSIGNED_UNTIL_PRE_RUN_GATE_COMMITTED",
            "arguments": [],
            "execution_allowed": False,
            "provider_query_allowed": bool(manifest.get("provider_query_allowed", False)),
            "forbidden_flags": ["--paper", "--live", "--promote", "--retain-raw-response", "--sweep"],
            "next_allowed_action": "commit_package_then_select_or_build_a_governed_runner",
        },
        "risk_policy.json": {
            "manifest_signature": signature,
            "analysis_mode": manifest.get("analysis_mode", "Trading"),
            "holding_period_days": int(manifest.get("holding_period_days", 0)),
            "round_trip_cost_bps": int(manifest.get("cost_bps", 0)),
            "first_gate": manifest.get("first_gate", ""),
            "promotion_allowed": False,
            "required_gates_before_promotion": [
                "data_quality_gate",
                "sample_size_gate",
                "cost_realism_gate",
                "outlier_dependency_gate",
                "median_or_portfolio_gate",
                "final_decision_gate",
            ],
            "paper_live_policy": "forbidden_from_workbench_package",
        },
        "README.md": package_readme,
        "dry_run_report.md": str(preview.get("markdown_report", "")),
    }


def persist_workbench_strategy_package(
    manifest: dict[str, Any],
    validation_rows: pd.DataFrame,
    preview: dict[str, Any],
    *,
    root: Path = Path("."),
) -> dict[str, Any]:
    signature = workbench_manifest_signature(manifest)
    package_dir = root / WORKBENCH_OUTPUT_DIR / signature / "strategy_package"
    package_dir.mkdir(parents=True, exist_ok=True)
    package = build_workbench_strategy_package(manifest, validation_rows, preview)
    files: dict[str, str] = {}
    for filename, payload in package.items():
        path = package_dir / filename
        if filename.endswith(".json"):
            path.write_text(json.dumps(_json_safe(payload), indent=2, sort_keys=True), encoding="utf-8")
        else:
            path.write_text(str(payload), encoding="utf-8")
        files[filename] = str(path)
    return {
        "package_dir": str(package_dir),
        "manifest_signature": signature,
        "files": files,
    }


def load_workbench_strategy_packages(*, root: Path = Path("."), limit: int = 12) -> list[dict[str, Any]]:
    output_root = root / WORKBENCH_OUTPUT_DIR
    if not output_root.exists():
        return []
    packages: list[dict[str, Any]] = []
    for package_dir in sorted(output_root.glob("*/strategy_package"), key=lambda path: path.stat().st_mtime, reverse=True):
        inspection = inspect_workbench_strategy_package(package_dir)
        manifest = inspection.get("manifest", {})
        command = inspection.get("command_spec", {})
        risk = inspection.get("risk_policy", {})
        packages.append(
            {
                "strategy_name": str(manifest.get("strategy_name", package_dir.parent.name)),
                "template": str(manifest.get("template", "unknown")),
                "analysis_mode": str(risk.get("analysis_mode", manifest.get("analysis_mode", "unknown"))),
                "status": inspection["status"],
                "execution_allowed": bool(command.get("execution_allowed", False)),
                "promotion_allowed": bool(risk.get("promotion_allowed", False)),
                "package_dir": str(package_dir),
                "manifest_signature": str(command.get("manifest_signature", package_dir.parent.name)),
            }
        )
        if len(packages) >= limit:
            break
    return packages


def inspect_workbench_strategy_package(package_dir: Path) -> dict[str, Any]:
    package_dir = Path(package_dir)
    filenames = [
        "strategy_manifest.json",
        "pre_run_gate.json",
        "data_contract.json",
        "command_spec.json",
        "risk_policy.json",
        "README.md",
        "dry_run_report.md",
    ]
    files_present = {filename: (package_dir / filename).exists() for filename in filenames}
    manifest = load_json(package_dir / "strategy_manifest.json")
    gate = load_json(package_dir / "pre_run_gate.json")
    data_contract = load_json(package_dir / "data_contract.json")
    command_spec = load_json(package_dir / "command_spec.json")
    risk_policy = load_json(package_dir / "risk_policy.json")
    readme = (package_dir / "README.md").read_text(encoding="utf-8") if (package_dir / "README.md").exists() else ""
    dry_report = (package_dir / "dry_run_report.md").read_text(encoding="utf-8") if (package_dir / "dry_run_report.md").exists() else ""
    runner_dir = package_dir / "diagnostic_runner"
    runner_decision = load_json(runner_dir / "final_decision.json")
    runner_summary = load_json(runner_dir / "summary.json")
    runner_audit = load_json(runner_dir / "runner_audit.json")
    readiness_rows = [
        {
            "check": "execution_allowed",
            "status": "PASS" if command_spec.get("execution_allowed") is False else "BLOCK",
            "detail": "Package inspection must not enable execution.",
        },
        {
            "check": "promotion_allowed",
            "status": "PASS" if risk_policy.get("promotion_allowed") is False and gate.get("promotion_allowed") is False else "BLOCK",
            "detail": "Promotion must stay locked in package inspector.",
        },
        {
            "check": "required_files",
            "status": "PASS" if all(files_present.values()) else "BLOCK",
            "detail": f"missing={[name for name, present in files_present.items() if not present]}",
        },
        {
            "check": "forbidden_flags",
            "status": "PASS" if {"--paper", "--live", "--promote"}.issubset(set(command_spec.get("forbidden_flags", []))) else "BLOCK",
            "detail": "Command spec must keep paper/live/promote forbidden.",
        },
    ]
    status = "READY_FOR_RUNNER_BUILD" if all(row["status"] == "PASS" for row in readiness_rows) else "PACKAGE_BLOCKED"
    return {
        "package_dir": str(package_dir),
        "status": status,
        "files_present": files_present,
        "readiness_rows": readiness_rows,
        "manifest": manifest,
        "pre_run_gate": gate,
        "data_contract": data_contract,
        "command_spec": command_spec,
        "risk_policy": risk_policy,
        "readme": readme,
        "dry_run_report": dry_report,
        "runner_available": bool(runner_decision),
        "runner_output_dir": str(runner_dir),
        "runner_decision": runner_decision,
        "runner_summary": runner_summary,
        "runner_audit": runner_audit,
    }


def display_safe_records(records: list[dict[str, Any]]) -> list[dict[str, str]]:
    safe_rows: list[dict[str, str]] = []
    for row in records:
        safe_row: dict[str, str] = {}
        for key, value in row.items():
            if isinstance(value, (dict, list)):
                safe_row[str(key)] = json.dumps(_json_safe(value), sort_keys=True)
            else:
                safe_row[str(key)] = str(_json_safe(value))
        safe_rows.append(safe_row)
    return safe_rows


def build_workbench_result_summary(preview: dict[str, Any]) -> dict[str, str]:
    verdict = dict(preview.get("automatic_verdict", {}))
    cost_breakdown = dict(preview.get("cost_breakdown", {}))
    diagnostics = dict(preview.get("portfolio_diagnostics", {}))
    net_sum = float(cost_breakdown.get("net_return_sum", diagnostics.get("total_net_return", 0.0)) or 0.0)
    gross_sum = float(cost_breakdown.get("gross_return_sum", diagnostics.get("total_gross_return", 0.0)) or 0.0)
    trade_count = int(preview.get("simulated_trades", diagnostics.get("trade_count", 0)) or 0)
    blockers = list(verdict.get("blockers", []))
    primary_blocker = str(blockers[0]) if blockers else "none"
    decision = str(verdict.get("decision", preview.get("decision", "DRY_RUN_READY")))
    direction = "positive" if net_sum > 0 else "negative" if net_sum < 0 else "flat"
    net_percent = f"{net_sum * 100:.2f}%"
    gross_percent = f"{gross_sum * 100:.2f}%"
    if primary_blocker == "none":
        next_action = "Use this as a research candidate only after a real pre-run gate and data-quality review."
    elif primary_blocker == "trade_count_gate":
        next_action = "Increase breadth or attach more local history before trusting the result."
    elif primary_blocker == "outlier_dependency_gate":
        next_action = "Broaden the universe and inspect whether the result survives without the largest winners."
    elif primary_blocker == "cost_stress_gate":
        next_action = "Reduce execution friction, switch to a maker-style assumption, or discard the rule."
    else:
        next_action = "Inspect the blocking gate before changing parameters."
    plain_result = (
        f"The local dry-run produced a {direction} net sum of {net_percent} across {trade_count} trades "
        f"after costs, versus {gross_percent} gross before costs. Promotion remains locked false."
    )
    return {
        "headline": decision.replace("_", " ").title(),
        "plain_result": plain_result,
        "primary_blocker": primary_blocker,
        "next_best_action": next_action,
        "net_return_percent": net_percent,
        "gross_return_percent": gross_percent,
        "trade_count": str(trade_count),
    }


def load_workbench_strategy_cards(*, root: Path = Path("."), limit: int = 12) -> list[dict[str, Any]]:
    output_root = root / WORKBENCH_OUTPUT_DIR
    if not output_root.exists():
        return []
    cards: list[dict[str, Any]] = []
    for result_path in sorted(output_root.glob("*/dry_run_result.json"), key=lambda path: path.stat().st_mtime, reverse=True):
        result = load_json(result_path)
        manifest = load_json(result_path.parent / "strategy_manifest.json")
        cost_breakdown = dict(result.get("cost_breakdown", {}))
        verdict = dict(result.get("automatic_verdict", {}))
        cards.append(
            {
                "strategy_name": str(result.get("strategy_name") or manifest.get("strategy_name") or result_path.parent.name),
                "template": str(result.get("template") or manifest.get("template") or "unknown"),
                "analysis_mode": str(result.get("analysis_mode") or manifest.get("analysis_mode") or "unknown"),
                "decision": str(verdict.get("decision", result.get("decision", "unknown"))),
                "simulated_trades": int(result.get("simulated_trades", 0) or 0),
                "net_return_sum": float(cost_breakdown.get("net_return_sum", 0.0) or 0.0),
                "artifact_dir": str(result_path.parent),
                "manifest_signature": str(result.get("manifest_signature", result_path.parent.name)),
            }
        )
        if len(cards) >= limit:
            break
    return cards


def build_workbench_comparison_table(cards: list[dict[str, Any]]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for card in cards:
        net_return = float(card.get("net_return_sum", 0.0) or 0.0)
        rows.append(
            {
                "strategy_name": str(card.get("strategy_name", "")),
                "template": str(card.get("template", "")),
                "decision": str(card.get("decision", "")),
                "simulated_trades": int(card.get("simulated_trades", 0) or 0),
                "net_return_percent": round(net_return * 100, 2),
                "artifact_dir": str(card.get("artifact_dir", "")),
                "governance_note": "Promotion locked; compare diagnostics only.",
            }
        )
    if not rows:
        return pd.DataFrame(columns=["strategy_name", "template", "decision", "simulated_trades", "net_return_percent", "artifact_dir", "governance_note"])
    return pd.DataFrame(rows).sort_values(["net_return_percent", "simulated_trades"], ascending=[False, False]).reset_index(drop=True)


def build_workbench_data_scope_preview(
    manifest: dict[str, Any], *, price_file: str | Path = PRICE_FILE, _panel: pd.DataFrame | None = None,
) -> dict[str, Any]:
    prices = _load_workbench_price_panel(manifest, price_file=price_file) if _panel is None else _panel
    configured_symbols = _configured_symbols_for_universe(str(manifest.get("universe", "")))
    if prices.empty or "symbol" not in prices.columns:
        return {
            "data_scope": "missing_local_price_panel",
            "scope_explanation": "No local price panel is available for this universe.",
            "selected_symbols": [],
            "rows": 0,
            "symbols": 0,
            "configured_symbols": len(configured_symbols),
            "local_price_symbols": 0,
            "price_file": str(price_file),
        }
    filtered, scope = _filter_prices_for_workbench_universe(prices, str(manifest.get("universe", "")))
    filtered = _apply_custom_symbol_filter(filtered, manifest)
    selected_symbols = sorted(str(symbol) for symbol in filtered["symbol"].unique()) if not filtered.empty else []
    return {
        "data_scope": scope["data_scope"],
        "scope_explanation": scope["scope_explanation"],
        "selected_symbols": selected_symbols,
        "rows": int(len(filtered)),
        "symbols": int(len(selected_symbols)),
        "configured_symbols": len(configured_symbols),
        "local_price_symbols": int(len(selected_symbols)),
        "price_file": str(price_file),
    }


def build_workbench_strategy_narrative(manifest: dict[str, Any], data_scope_preview: dict[str, Any]) -> dict[str, Any]:
    template = str(manifest.get("template", "Momentum"))
    holding = int(manifest.get("holding_period_days", 0))
    cost_bps = int(manifest.get("cost_bps", 0))
    mode = str(manifest.get("analysis_mode", "Trading"))
    custom_rules = _normalize_workbench_custom_rules(manifest.get("custom_rules", {}))
    signal_labels = {
        "momentum_21d": "21-day momentum",
        "momentum_5d": "5-day momentum",
        "dip_2d": "2-day dip",
        "low_vol_5d": "5-day low-volatility",
        "volume_shock": "volume shock",
        "dollar_volume_shock": "dollar-volume shock",
    }
    filter_labels = {
        "none": "no additional market filter",
        "positive_5d": "positive 5-day trend filter",
        "negative_5d": "negative 5-day stress filter",
        "volume_above_20d": "above-average 20-day volume filter",
        "low_volatility_20d": "below-median 20-day volatility filter",
    }
    if template == "Custom Rule Builder":
        direction = "highest" if custom_rules["selection"] == "top" else "lowest"
        plain_rule = (
            f"Buy the {direction}-ranked local windows by {signal_labels[custom_rules['signal']]} "
            f"for each routed symbol, capped at {custom_rules['entries_per_symbol']} windows per symbol, "
            f"with {filter_labels[custom_rules['market_filter']]}."
        )
    else:
        plain_rule = f"Buy according to the {template} contract: {manifest.get('entry_rule', '')}"
    exit_rule = f"Exit after {holding} calendar days using the frozen local dry-run holding period."
    if template == "Custom Rule Builder" and custom_rules["exit_policy"] == "risk_box":
        exit_rule = (
            f"Exit after {holding} calendar days, or earlier if the local window touches "
            f"{custom_rules['stop_loss_pct']:g}% stop loss or {custom_rules['take_profit_pct']:g}% take profit."
        )
    data_coverage = {
        "configured_symbols": int(data_scope_preview.get("configured_symbols", 0)),
        "local_price_symbols": int(data_scope_preview.get("local_price_symbols", data_scope_preview.get("symbols", 0))),
        "local_rows": int(data_scope_preview.get("rows", 0)),
        "selected_symbols": data_scope_preview.get("selected_symbols", []),
        "coverage_ratio": round(
            int(data_scope_preview.get("local_price_symbols", data_scope_preview.get("symbols", 0))) / max(1, int(data_scope_preview.get("configured_symbols", 0))),
            6,
        ),
    }
    guardrails = [
        f"Cost model is frozen at {cost_bps} bps round-trip before seeing the result.",
        f"Analysis mode is {mode}; promotion remains locked false.",
        "No provider query is allowed unless the manifest explicitly enables it and a pre-run gate exists.",
        "Missing local prices are reported as unavailable, never fabricated.",
    ]
    if "active-only" in str(manifest.get("universe", "")):
        guardrails.append("Active-only universes are exploratory because delisted/PIT coverage is incomplete.")
    return {
        "plain_english_rule": plain_rule,
        "exit_plain_english": exit_rule,
        "failure_plain_english": f"The first blocker is {manifest.get('first_gate')}: {manifest.get('known_failure_mode')}",
        "data_coverage": data_coverage,
        "guardrails": guardrails,
    }


def build_workbench_rule_flow(manifest: dict[str, Any]) -> list[dict[str, str]]:
    custom_rules = _normalize_workbench_custom_rules(manifest.get("custom_rules", {}))
    signal_labels = {
        "momentum_21d": "21-day momentum",
        "momentum_5d": "5-day momentum",
        "dip_2d": "2-day dip",
        "low_vol_5d": "5-day low-volatility",
        "volume_shock": "volume shock",
        "dollar_volume_shock": "dollar-volume shock",
    }
    filter_labels = {
        "none": "No additional market filter.",
        "positive_5d": "Require positive 5-day trend before ranking.",
        "negative_5d": "Require negative 5-day stress before ranking.",
        "volume_above_20d": "Require above-average 20-day volume.",
        "low_volatility_20d": "Require below-median 20-day volatility.",
    }
    if str(manifest.get("template")) == "Custom Rule Builder":
        signal = signal_labels.get(custom_rules["signal"], custom_rules["signal"])
        entry = f"Rank windows by {signal}; choose the {custom_rules['selection']} {custom_rules['entries_per_symbol']} per symbol."
        risk = (
            f"{custom_rules['stop_loss_pct']:g}% stop and {custom_rules['take_profit_pct']:g}% take profit."
            if custom_rules["exit_policy"] == "risk_box"
            else "No intratrade stop/take-profit in the local dry-run; horizon exit only."
        )
        exit_text = (
            "Exit at risk-box touch or holding horizon."
            if custom_rules["exit_policy"] == "risk_box"
            else f"Exit after {int(manifest.get('holding_period_days', 0))} days."
        )
        filter_text = filter_labels.get(custom_rules["market_filter"], custom_rules["market_filter"])
    else:
        entry = str(manifest.get("entry_rule", "Template entry rule."))
        filter_text = "Template-level filters only; no custom filter selected."
        risk = f"{int(manifest.get('cost_bps', 0))} bps cost model; template failure mode: {manifest.get('known_failure_mode', '')}"
        exit_text = str(manifest.get("exit_rule", "Template exit rule."))
    return [
        {"block": "Universe", "description": str(manifest.get("universe", ""))},
        {"block": "Signal", "description": str(manifest.get("signal", WORKBENCH_TEMPLATES.get(str(manifest.get("template")), {}).get("signal", "")))},
        {"block": "Filter", "description": filter_text},
        {"block": "Entry", "description": entry},
        {"block": "Risk", "description": risk},
        {"block": "Exit", "description": exit_text},
        {"block": "Gates", "description": f"First gate: {manifest.get('first_gate')}; promotion_allowed=false."},
    ]


def build_workbench_trade_annotation_story(manifest: dict[str, Any], preview: dict[str, Any], *, price_file: str | Path = PRICE_FILE) -> dict[str, Any]:
    trades = list(preview.get("trade_rows", []))
    if not trades:
        return {
            "available": False,
            "reason": "No dry-run trade rows available.",
            "prices": pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"]),
            "markers": [],
            "risk_box": {},
        }
    trade = sorted(trades, key=lambda row: abs(float(row.get("net_return", 0.0))), reverse=True)[0]
    prices = _load_workbench_price_panel(manifest, price_file=price_file)
    prices, _scope = _filter_prices_for_workbench_universe(prices, str(manifest.get("universe", "")))
    prices = _apply_custom_symbol_filter(prices, manifest)
    symbol = str(trade.get("symbol", "")).upper()
    symbol_prices = prices[prices["symbol"].astype(str).str.upper() == symbol].copy()
    if symbol_prices.empty:
        return {
            "available": False,
            "reason": f"No local price rows found for {symbol}.",
            "prices": pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"]),
            "markers": [],
            "risk_box": {},
        }
    symbol_prices["date"] = pd.to_datetime(symbol_prices["date"])
    entry_date = pd.Timestamp(str(trade["entry_date"]))
    exit_date = pd.Timestamp(str(trade["exit_date"]))
    window = symbol_prices[(symbol_prices["date"] >= entry_date - pd.Timedelta(days=8)) & (symbol_prices["date"] <= exit_date + pd.Timedelta(days=8))].copy()
    if len(window) < 4:
        window = symbol_prices.head(min(40, len(symbol_prices))).copy()
    entry_price = float(trade.get("entry_price", 0.0))
    exit_price = float(trade.get("exit_price", 0.0))
    risk_box: dict[str, float] = {"entry_price": round(entry_price, 6)}
    custom_rules = _normalize_workbench_custom_rules(manifest.get("custom_rules", {}))
    if custom_rules["exit_policy"] == "risk_box" and entry_price > 0:
        risk_box["stop_price"] = round(entry_price * (1 - float(custom_rules["stop_loss_pct"]) / 100), 6)
        risk_box["take_profit_price"] = round(entry_price * (1 + float(custom_rules["take_profit_pct"]) / 100), 6)
    return {
        "available": True,
        "title": f"Annotated dry-run trade: {symbol}",
        "symbol": symbol,
        "prices": window[["date", "open", "high", "low", "close", "volume"]].reset_index(drop=True),
        "markers": [
            {"date": entry_date.date().isoformat(), "price": entry_price, "label": f"ENTRY: {manifest.get('entry_rule', '')}", "kind": "entry"},
            {"date": exit_date.date().isoformat(), "price": exit_price, "label": f"EXIT: {trade.get('exit_reason', 'exit')} net={float(trade.get('net_return', 0.0)):.2%}", "kind": "exit"},
        ],
        "risk_box": risk_box,
        "trade": trade,
        "explanation": "This chart annotates one generated local dry-run trade so the user can inspect what the rule actually did on a real local price path.",
    }


def write_workbench_phase_report(*, root: Path = Path(".")) -> Path:
    output_dir = root / WORKBENCH_OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "WORKBENCH-V2-PHASE-REPORT.md"
    path.write_text(
        "\n".join(
            [
                "# Strategy Workbench V2",
                "",
                "## Scope",
                "",
                "- Added composable rule flow blocks: Universe, Signal, Filter, Entry, Risk, Exit, Gates.",
                "- Added Chart Annotator for generated dry-run trades.",
                "- Added readiness, blueprint, and metric glossary surfaces.",
                "",
                "# Strategy Workbench V3",
                "",
                "## Scope",
                "",
                "- Added governed strategy package generation.",
                "- Package includes strategy manifest, pre-run gate, data contract, command spec, risk policy, README, and dry-run report.",
                "- Package generation remains non-executing and cannot authorize paper/live trading.",
                "- Added Package Inspector to review saved packages before building any real runner.",
                "- Added first local diagnostic package runner that consumes a saved package and emits final_decision.json.",
                "",
                "## Governance",
                "",
                "- `promotion_allowed` remains false inside the Workbench.",
                "- Dry-runs remain local and diagnostic.",
                "- Real backtests still require a committed pre-run gate, data contract, and separate governed runner.",
                "- Strategy packages keep `execution_allowed=false` and `promotion_allowed=false`.",
                "- Package Inspector can mark a package ready for runner build, but not ready for execution.",
                "- Diagnostic runner performs local artifact generation only; provider, paper, live, and promotion remain forbidden.",
                "",
                "## Next Phase",
                "",
                "- Convert approved strategy blueprints into real pre-run gate packages.",
                "- Connect only selected strategies to real backtest runners after the gate exists.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def build_workbench_backtest_readiness(manifest: dict[str, Any], validation_rows: pd.DataFrame, preview: dict[str, Any] | None = None) -> dict[str, Any]:
    validation_summary = _validation_summary(validation_rows)
    data_scope = build_workbench_data_scope_preview(manifest)
    preview = preview or {}
    simulated_trades = int(preview.get("simulated_trades", 0) or 0)
    has_dry_run = bool(preview and preview.get("status") == "DRY_RUN_READY")
    provider_allowed = bool(manifest.get("provider_query_allowed", False))
    required_data = [str(item).lower() for item in manifest.get("required_data", [])]
    event_like = any(token in " ".join(required_data) for token in ["sec", "fda", "event", "earnings", "schedule", "form 4", "pdufa"])
    stages = [
        {
            "stage": "Manifest",
            "status": "PASS" if validation_summary["block"] == 0 else "BLOCK",
            "meaning": "The user idea has a stable name, frozen cost, holding period, universe, and first gate.",
            "next_step": "Fix validation rows first." if validation_summary["block"] else "Manifest can be dry-run locally.",
        },
        {
            "stage": "Local data",
            "status": "PASS" if int(data_scope.get("local_price_symbols", 0)) > 0 else "BLOCK",
            "meaning": f"{data_scope.get('local_price_symbols', 0)} local symbols and {data_scope.get('rows', 0)} OHLCV rows are available.",
            "next_step": "Attach a local price panel." if int(data_scope.get("local_price_symbols", 0)) == 0 else "Dry-run may use only these local rows.",
        },
        {
            "stage": "Dry-run",
            "status": "PASS" if has_dry_run else "WAIT",
            "meaning": "The local simulator produced an auditable preview." if has_dry_run else "No dry-run has been generated for this exact manifest yet.",
            "next_step": "Review robustness gates." if has_dry_run else "Press the controlled local dry-run button.",
        },
        {
            "stage": "Provider/data contract",
            "status": "WARN" if event_like and not provider_allowed else "PASS",
            "meaning": "Event strategies need an explicit provider gate before real data calls." if event_like else "This rule can be evaluated on local OHLCV unless the user adds external data.",
            "next_step": "Enable provider permission only after writing a real pre-run gate." if event_like and not provider_allowed else "Keep raw payload retention disabled unless a protocol says otherwise.",
        },
        {
            "stage": "Sample and robustness",
            "status": "PASS" if simulated_trades >= 30 else "WARN",
            "meaning": f"{simulated_trades} dry-run trades were generated. Below 30 remains weak evidence.",
            "next_step": "Increase universe/history before trusting robustness." if simulated_trades < 30 else "Inspect top-winner and cost-stress gates.",
        },
        {
            "stage": "Promotion",
            "status": "LOCKED",
            "meaning": "The workbench cannot promote, paper trade, or live trade.",
            "next_step": "Create a separate governed backtest runner if the dry-run is worth escalation.",
        },
    ]
    blocking = [stage for stage in stages if stage["status"] == "BLOCK"]
    warnings = [stage for stage in stages if stage["status"] in {"WARN", "WAIT"}]
    if blocking:
        overall = "BLOCKED_BEFORE_DRY_RUN"
        next_action = blocking[0]["next_step"]
    elif not has_dry_run:
        overall = "DRY_RUN_PENDING"
        next_action = "Run the controlled local dry-run for this exact manifest."
    elif warnings:
        overall = "DRY_RUN_READY_REAL_BACKTEST_LOCKED"
        next_action = warnings[0]["next_step"]
    else:
        overall = "REAL_BACKTEST_PREP_REQUIRED"
        next_action = "Write and commit a real pre-run gate before connecting a provider or runner."
    return {
        "overall_status": overall,
        "promotion_allowed": False,
        "stages": stages,
        "next_user_action": next_action,
    }


def build_workbench_strategy_blueprint(manifest: dict[str, Any], preview: dict[str, Any] | None = None) -> dict[str, Any]:
    data_scope = build_workbench_data_scope_preview(manifest)
    narrative = build_workbench_strategy_narrative(manifest, data_scope)
    preview = preview or {}
    return {
        "strategy_name": str(manifest.get("strategy_name", "")),
        "template": str(manifest.get("template", "")),
        "analysis_mode": str(manifest.get("analysis_mode", "Trading")),
        "what_the_user_built": narrative["plain_english_rule"],
        "how_it_exits": narrative["exit_plain_english"],
        "first_blocker": narrative["failure_plain_english"],
        "data_available": narrative["data_coverage"],
        "frozen_assumptions": {
            "holding_period_days": int(manifest.get("holding_period_days", 0)),
            "cost_bps": int(manifest.get("cost_bps", 0)),
            "provider_query_allowed": bool(manifest.get("provider_query_allowed", False)),
            "promotion_allowed": False,
        },
        "latest_dry_run": {
            "available": bool(preview),
            "decision": preview.get("automatic_verdict", {}).get("decision", preview.get("decision", "not_run")) if preview else "not_run",
            "simulated_trades": int(preview.get("simulated_trades", 0) or 0),
            "net_return_sum": preview.get("cost_breakdown", {}).get("net_return_sum") if preview else None,
        },
        "real_backtest_unlock": [
            "Commit a pre-run gate for this exact manifest signature.",
            "Attach the real data provider or approved local panel declared in the data contract.",
            "Run a separate governed backtest runner, not the UI dry-run.",
            "Archive final_decision.json with promotion_allowed=false unless all gates pass.",
        ],
    }


def build_workbench_metric_glossary(preview: dict[str, Any]) -> list[dict[str, str]]:
    cost = dict(preview.get("cost_breakdown", {}))
    diagnostics = dict(preview.get("portfolio_diagnostics", {}))
    verdict = dict(preview.get("automatic_verdict", {}))
    return [
        {
            "metric": "Net return sum",
            "value": str(cost.get("net_return_sum", diagnostics.get("total_net_return", "n/a"))),
            "plain_meaning": "Additive total of all local dry-run trades after the declared round-trip cost. 0.45 means roughly +45% additive, not guaranteed portfolio CAGR.",
        },
        {
            "metric": "Average net",
            "value": str(cost.get("average_net_return", "n/a")),
            "plain_meaning": "The average trade after costs. This can look good even when the typical trade is weak if a few winners dominate.",
        },
        {
            "metric": "Median / typical trade",
            "value": str(diagnostics.get("median_net_return", verdict.get("median_net_return", "see robustness table"))),
            "plain_meaning": "The middle trade in the distribution. The lab cares about this because it resists jackpot illusion better than the mean.",
        },
        {
            "metric": "Top winner contribution",
            "value": str(diagnostics.get("top_decile_contribution", "see chart")),
            "plain_meaning": "How much of the positive result comes from the biggest winners. High values mean the strategy may depend on rare outliers.",
        },
        {
            "metric": "Promotion allowed",
            "value": str(preview.get("promotion_allowed", False)),
            "plain_meaning": "Always false in the Workbench. A dry-run can teach, but it cannot authorize paper/live trading.",
        },
    ]


def build_workbench_visual_diagnostics(preview: dict[str, Any]) -> dict[str, Any]:
    trades = list(preview.get("trade_rows", []))
    equity_curve = list(preview.get("equity_curve", []))
    robustness_panel = dict(preview.get("robustness_panel", {}))
    verdict = dict(preview.get("automatic_verdict", {}))
    net_returns = [float(row.get("net_return", 0.0)) for row in trades]
    distribution = _workbench_trade_distribution(net_returns)
    positive_total = sum(value for value in net_returns if value > 0)
    top_winners: list[dict[str, Any]] = []
    for row in sorted(trades, key=lambda item: float(item.get("net_return", 0.0)), reverse=True)[:10]:
        net_return = round(float(row.get("net_return", 0.0)), 6)
        top_winners.append(
            {
                "symbol": row.get("symbol", ""),
                "entry_date": row.get("entry_date", ""),
                "exit_date": row.get("exit_date", ""),
                "net_return": net_return,
                "share_of_positive_net": round(net_return / positive_total, 6) if positive_total > 0 and net_return > 0 else 0.0,
            }
        )
    verdict_blocks = [
        {
            "gate": gate_name,
            "status": gate_payload.get("status"),
            "detail": gate_payload.get("detail"),
        }
        for gate_name, gate_payload in robustness_panel.items()
        if gate_payload.get("status") in {"BLOCK", "WARN", "INFO"}
    ]
    headline = str(verdict.get("decision", preview.get("decision", "DRY_RUN_READY")))
    blockers = verdict.get("blockers", [])
    warnings = verdict.get("warnings", [])
    if blockers:
        explanation = f"Blocked by {', '.join(blockers)}. The dry-run is useful diagnostically, but not promotable."
    elif warnings:
        explanation = f"Passed hard blockers with warnings: {', '.join(warnings)}. This is still not a promoted strategy."
    else:
        explanation = "No hard blocker fired in the local dry-run, but promotion remains false until a real governed backtest exists."
    return {
        "result_explainer": {
            "headline": headline,
            "explanation": explanation,
            "promotion_allowed": bool(verdict.get("promotion_allowed", False)),
        },
        "trade_distribution": distribution,
        "top_winners": top_winners,
        "equity_curve": equity_curve,
        "verdict_blocks": verdict_blocks,
    }


def _workbench_trade_distribution(net_returns: list[float]) -> list[dict[str, Any]]:
    if not net_returns:
        return []
    buckets = [
        ("<= -20%", None, -0.20),
        ("-20% to -10%", -0.20, -0.10),
        ("-10% to 0%", -0.10, 0.0),
        ("0% to 10%", 0.0, 0.10),
        ("10% to 25%", 0.10, 0.25),
        ("> 25%", 0.25, None),
    ]
    rows: list[dict[str, Any]] = []
    for label, lower, upper in buckets:
        count = 0
        for value in net_returns:
            lower_ok = True if lower is None else value > lower
            upper_ok = True if upper is None else value <= upper
            if lower_ok and upper_ok:
                count += 1
        rows.append({"bucket": label, "trade_count": count})
    return rows


def _build_local_workbench_trades(
    manifest: dict[str, Any], *, price_file: str | Path, _panel: pd.DataFrame | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    prices = _load_workbench_price_panel(manifest, price_file=price_file) if _panel is None else _panel
    if prices.empty or not {"symbol", "date", "close"}.issubset(prices.columns):
        return [], {"symbols": 0, "rows": 0, "price_file": str(price_file)}
    prices = prices.copy()
    prices, scope = _filter_prices_for_workbench_universe(prices, str(manifest.get("universe", "")))
    prices = _apply_custom_symbol_filter(prices, manifest)
    configured_symbols = _configured_symbols_for_universe(str(manifest.get("universe", "")))
    custom_allowed_symbols = _custom_allowed_symbols(manifest)
    if prices.empty:
        return [], {
            "symbols": 0,
            "rows": 0,
            "price_file": str(price_file),
            "data_scope": scope["data_scope"],
            "scope_explanation": scope["scope_explanation"],
            "selected_symbols": [],
            "configured_symbols": len(configured_symbols),
            "local_price_symbols": 0,
            "custom_allowed_symbols": custom_allowed_symbols,
        }
    prices["date"] = pd.to_datetime(prices["date"])
    holding = max(1, int(manifest["holding_period_days"]))
    cost_return = round(int(manifest["cost_bps"]) / 10000, 6)
    entry_step = max(5, holding // 2)
    template_rule_profile = _workbench_template_rule_profile(str(manifest["template"]), manifest.get("custom_rules", {}))
    trades: list[dict[str, Any]] = []
    for symbol, group in prices.groupby("symbol"):
        symbol_prices = group.sort_values("date").reset_index(drop=True)
        if len(symbol_prices) <= holding + 1:
            continue
        for entry_index in _select_workbench_entry_indices(symbol_prices, str(manifest["template"]), holding, step=entry_step, custom_rules=manifest.get("custom_rules", {})):
            exit_index, exit_reason = _resolve_workbench_exit(symbol_prices, entry_index, holding, manifest)
            if exit_index <= entry_index:
                continue
            entry_price = float(symbol_prices.loc[entry_index, "close"])
            exit_price = _fill_workbench_exit(symbol_prices, entry_index, exit_index, exit_reason, manifest)
            if entry_price <= 0:
                continue
            gross_return = round((exit_price / entry_price) - 1, 6)
            net_return = round(gross_return - cost_return, 6)
            trades.append(
                {
                    "symbol": str(symbol),
                    "entry_date": symbol_prices.loc[entry_index, "date"].date().isoformat(),
                    "exit_date": symbol_prices.loc[exit_index, "date"].date().isoformat(),
                    "entry_price": round(entry_price, 6),
                    "exit_price": round(exit_price, 6),
                    "gross_return": gross_return,
                    "cost_return": cost_return,
                    "net_return": net_return,
                    "holding_days": int((symbol_prices.loc[exit_index, "date"] - symbol_prices.loc[entry_index, "date"]).days),
                    "exit_reason": exit_reason,
                    "rule": str(manifest["template"]),
                    "template_rule_profile": template_rule_profile,
                    "entry_window_index": int(entry_index),
                }
            )
    summary = {
        "symbols": int(prices["symbol"].nunique()),
        "rows": int(len(prices)),
        "price_file": str(price_file),
        "eligible_trades": len(trades),
        "template_rule_profile": template_rule_profile,
        "data_scope": scope["data_scope"],
        "scope_explanation": scope["scope_explanation"],
        "selected_symbols": sorted(str(symbol) for symbol in prices["symbol"].unique()),
        "configured_symbols": len(configured_symbols),
        "local_price_symbols": int(prices["symbol"].nunique()),
        "custom_allowed_symbols": custom_allowed_symbols,
    }
    return trades, summary


def _load_workbench_price_panel(
    manifest: dict[str, Any], *, price_file: str | Path = PRICE_FILE, root: Path = Path(".")
) -> pd.DataFrame:
    universe = str(manifest.get("universe", "")).lower()
    price_file = Path(price_file)
    local_file = root / price_file
    large_file = root / LARGECAP_PRICE_FILE
    if price_file == PRICE_FILE and large_file.is_file():
        if "large-cap / etf" in universe:
            return _normalize_price_columns(load_csv(large_file))
        if "expanded local research" in universe:
            small = _normalize_price_columns(load_csv(local_file))
            large = _normalize_price_columns(load_csv(large_file))
            return pd.concat([small, large], ignore_index=True).drop_duplicates(["symbol", "date"])
    return _normalize_price_columns(load_csv(local_file))


def _normalize_price_columns(prices: pd.DataFrame) -> pd.DataFrame:
    if prices.empty:
        return prices
    rename_map = {column: column.lower().replace(" ", "_") for column in prices.columns}
    prices = prices.rename(columns=rename_map)
    if "date" not in prices.columns and "Date" in prices.columns:
        prices = prices.rename(columns={"Date": "date"})
    required = ["symbol", "date", "open", "high", "low", "close", "volume"]
    available = [column for column in required if column in prices.columns]
    normalized = prices[available].copy()
    for column in ["open", "high", "low", "close", "volume"]:
        if column in normalized.columns:
            normalized[column] = pd.to_numeric(normalized[column], errors="coerce")
    if "symbol" in normalized.columns:
        normalized["symbol"] = normalized["symbol"].astype(str).str.upper()
    return normalized.dropna(subset=[column for column in ["symbol", "date", "close"] if column in normalized.columns])


def _filter_prices_for_workbench_universe(prices: pd.DataFrame, universe: str) -> tuple[pd.DataFrame, dict[str, str]]:
    symbols = prices["symbol"].astype(str).str.upper()
    if "large-cap / etf" in universe.lower():
        selected = prices[symbols.isin(WORKBENCH_LARGECAP_ETF_SYMBOLS)].copy()
        if selected["symbol"].nunique() < 3 and prices["symbol"].nunique() >= 3:
            fallback_symbols = (
                prices.assign(_symbol=prices["symbol"].astype(str))
                .groupby("_symbol")["volume"]
                .mean()
                .sort_values(ascending=False)
                .head(3)
                .index.tolist()
            )
            selected = prices[prices["symbol"].astype(str).isin(fallback_symbols)].copy()
            return selected, {
                "data_scope": "largecap_etf_broadened_demo_scope",
                "scope_explanation": "Local panel has fewer than 3 large-cap/ETF proxy symbols, so the preview broadens to the most liquid available symbols and remains non-promotable demo research.",
            }
        return selected, {
            "data_scope": "largecap_etf_clean_scope",
            "scope_explanation": "Uses only large-cap/ETF proxy symbols available in the local panel.",
        }
    if "small-cap active-only" in universe.lower():
        selected = prices[~symbols.isin(WORKBENCH_LARGECAP_ETF_SYMBOLS)].copy()
        return selected, {
            "data_scope": "smallcap_active_only_scope",
            "scope_explanation": "Uses active small-cap symbols only; results remain non-promotable without delisted/PIT coverage.",
        }
    if "expanded local research" in universe.lower():
        return prices.copy(), {
            "data_scope": "expanded_local_research_scope",
            "scope_explanation": "Combines every locally archived price panel available to increase breadth without making a provider query.",
        }
    if "local archived databento" in universe.lower():
        return prices.copy(), {
            "data_scope": "full_local_archived_panel",
            "scope_explanation": "Uses every symbol in the archived local Databento price panel.",
        }
    return prices.iloc[0:0].copy(), {
        "data_scope": "unresolved_custom_scope",
        "scope_explanation": "Custom universe has no approved local routing and must be validated first.",
    }


def _configured_symbols_for_universe(universe: str) -> set[str]:
    lowered = universe.lower()
    if "large-cap / etf" in lowered:
        return set(WORKBENCH_CONFIGURED_LARGECAP_SYMBOLS)
    if "small-cap active-only" in lowered:
        return set(WORKBENCH_CONFIGURED_SMALLCAP_SYMBOLS)
    if "expanded local research" in lowered:
        return set(WORKBENCH_CONFIGURED_LARGECAP_SYMBOLS) | set(WORKBENCH_CONFIGURED_SMALLCAP_SYMBOLS)
    if "local archived databento" in lowered:
        return {"AEHR", "ARRY", "CABA", "CRMD", "IOVA", "IWM"}
    return set()


def _custom_allowed_symbols(manifest: dict[str, Any]) -> list[str]:
    custom_rules = manifest.get("custom_rules", {})
    symbols = custom_rules.get("allowed_symbols", []) if isinstance(custom_rules, dict) else []
    return sorted({str(symbol).strip().upper() for symbol in symbols if str(symbol).strip()})


def _apply_custom_symbol_filter(prices: pd.DataFrame, manifest: dict[str, Any]) -> pd.DataFrame:
    if str(manifest.get("template")) != "Custom Rule Builder":
        return prices
    allowed_symbols = _custom_allowed_symbols(manifest)
    if not allowed_symbols or prices.empty or "symbol" not in prices.columns:
        return prices
    return prices[prices["symbol"].astype(str).str.upper().isin(allowed_symbols)].copy()


def _select_workbench_entry_indices(symbol_prices: pd.DataFrame, template: str, holding: int, *, step: int, custom_rules: dict[str, Any] | None = None) -> list[int]:
    max_entry = max(0, len(symbol_prices) - holding - 1)
    if max_entry < 1:
        return []
    base_indices = list(range(1, max_entry + 1, step))
    close = symbol_prices["close"].astype(float)
    volume = symbol_prices["volume"].astype(float) if "volume" in symbol_prices.columns else pd.Series(1.0, index=symbol_prices.index)
    one_day_return = close.pct_change()
    two_day_return = close.pct_change(2)
    five_day_return = close.pct_change(5)
    ten_day_return = close.pct_change(10)
    twenty_one_day_return = close.pct_change(21)
    volatility = one_day_return.rolling(5).std()
    dollar_volume = close * volume
    volume_ratio = volume / volume.rolling(20, min_periods=3).mean()

    if template == "Custom Rule Builder":
        normalized = _normalize_workbench_custom_rules(custom_rules)
        signal = _custom_workbench_signal_series(symbol_prices, normalized["signal"])
        signal = _apply_custom_market_filter(symbol_prices, signal, normalized["market_filter"])
        ranked = _ranked_entry_indices(signal, max_entry, largest=normalized["selection"] == "top", limit=100)
        return ranked[:int(normalized["entries_per_symbol"])]
    if template == "Momentum":
        return _ranked_entry_indices(twenty_one_day_return, max_entry, largest=True, limit=90)
    if template in {"Mean Reversion", "GapRev RTH Reversion"}:
        return _ranked_entry_indices(two_day_return, max_entry, largest=False, limit=70)
    if template == "Catalyst":
        event_pressure = one_day_return.abs() * volume_ratio.fillna(1.0)
        return _ranked_entry_indices(event_pressure, max_entry, largest=True, limit=55)
    if template == "PEAD":
        earnings_proxy = one_day_return.where(one_day_return > 0) * volume_ratio.fillna(1.0)
        return _ranked_entry_indices(earnings_proxy, max_entry, largest=True, limit=45)
    if template == "Form 4 Cluster Buying":
        accumulation_proxy = five_day_return.where(five_day_return > 0) / volatility.replace(0, pd.NA)
        return _ranked_entry_indices(accumulation_proxy, max_entry, largest=True, limit=35)
    if template == "LowVol Tradability":
        return _ranked_entry_indices(volatility, max_entry, largest=False, limit=60)
    if template == "Dollar-Bar Microstructure":
        micro_reversion_proxy = dollar_volume.pct_change().where(one_day_return < 0)
        return _ranked_entry_indices(micro_reversion_proxy, max_entry, largest=True, limit=65)
    if template == "Regime Filter":
        regime_proxy = ten_day_return.where(volatility <= volatility.rolling(60, min_periods=10).median())
        return _ranked_entry_indices(regime_proxy, max_entry, largest=True, limit=50)
    if template == "PDUFA Run-Up":
        biotech_symbols = {"CABA", "CRMD", "IOVA"}
        if str(symbol_prices["symbol"].iloc[0]).upper() not in biotech_symbols:
            return []
        return _ranked_entry_indices(twenty_one_day_return.where(twenty_one_day_return > 0), max_entry, largest=True, limit=40)
    if template == "13D Activist Follow-On":
        activist_proxy = twenty_one_day_return.where(volume_ratio > 1.15)
        return _ranked_entry_indices(activist_proxy, max_entry, largest=True, limit=30)
    if template == "9:30 AM ORB":
        return _ranked_entry_indices((one_day_return.abs() * volume_ratio.fillna(1.0)), max_entry, largest=True, limit=55)
    return base_indices


def _custom_workbench_signal_series(symbol_prices: pd.DataFrame, signal: str) -> pd.Series:
    close = symbol_prices["close"].astype(float)
    volume = symbol_prices["volume"].astype(float) if "volume" in symbol_prices.columns else pd.Series(1.0, index=symbol_prices.index)
    one_day_return = close.pct_change()
    if signal == "momentum_5d":
        return close.pct_change(5)
    if signal == "dip_2d":
        return close.pct_change(2)
    if signal == "low_vol_5d":
        return one_day_return.rolling(5).std()
    if signal == "volume_shock":
        return volume / volume.rolling(20, min_periods=3).mean()
    if signal == "dollar_volume_shock":
        dollar_volume = close * volume
        return dollar_volume / dollar_volume.rolling(20, min_periods=3).mean()
    return close.pct_change(21)


def _apply_custom_market_filter(symbol_prices: pd.DataFrame, signal: pd.Series, market_filter: str) -> pd.Series:
    close = symbol_prices["close"].astype(float)
    volume = symbol_prices["volume"].astype(float) if "volume" in symbol_prices.columns else pd.Series(1.0, index=symbol_prices.index)
    one_day_return = close.pct_change()
    five_day_return = close.pct_change(5)
    volatility = one_day_return.rolling(20, min_periods=5).std()
    mask = pd.Series(True, index=symbol_prices.index)
    if market_filter == "positive_5d":
        mask = five_day_return > 0
    elif market_filter == "negative_5d":
        mask = five_day_return < 0
    elif market_filter == "volume_above_20d":
        mask = volume > volume.rolling(20, min_periods=3).mean()
    elif market_filter == "low_volatility_20d":
        mask = volatility <= volatility.rolling(60, min_periods=10).median()
    return signal.where(mask)


def _fill_workbench_exit(prices: pd.DataFrame, entry: int, exit_index: int, reason: str, manifest: dict[str, Any]) -> float:
    """Daily OHLC proxy. Honour opening gaps and the conservative stop-first rule."""
    if reason not in {"stop_loss", "take_profit"}:
        return float(prices.loc[exit_index, "close"])
    rules = _normalize_workbench_custom_rules(manifest.get("custom_rules", {}))
    initial = float(prices.loc[entry, "close"])
    opening = float(prices.loc[exit_index, "open"]) if "open" in prices else initial
    if reason == "stop_loss":
        return min(initial * (1 - rules["stop_loss_pct"] / 100), opening)
    return max(initial * (1 + rules["take_profit_pct"] / 100), opening)


def _resolve_workbench_exit(symbol_prices: pd.DataFrame, entry_index: int, holding: int, manifest: dict[str, Any]) -> tuple[int, str]:
    default_exit = min(entry_index + holding, len(symbol_prices) - 1)
    if str(manifest.get("template")) != "Custom Rule Builder":
        return default_exit, "holding_period"
    rules = _normalize_workbench_custom_rules(manifest.get("custom_rules", {}))
    if rules["exit_policy"] != "risk_box":
        return default_exit, "holding_period"
    entry_price = float(symbol_prices.loc[entry_index, "close"])
    if entry_price <= 0:
        return default_exit, "holding_period"
    stop_price = entry_price * (1 - (float(rules["stop_loss_pct"]) / 100))
    take_price = entry_price * (1 + (float(rules["take_profit_pct"]) / 100))
    for index in range(entry_index + 1, default_exit + 1):
        low = float(symbol_prices.loc[index, "low"]) if "low" in symbol_prices.columns else float(symbol_prices.loc[index, "close"])
        high = float(symbol_prices.loc[index, "high"]) if "high" in symbol_prices.columns else float(symbol_prices.loc[index, "close"])
        opening = float(symbol_prices.loc[index, "open"]) if "open" in symbol_prices else entry_price
        if opening >= take_price:
            return index, "take_profit"
        if low <= stop_price:
            return index, "stop_loss"
        if high >= take_price:
            return index, "take_profit"
    return default_exit, "holding_period"


def _ranked_entry_indices(series: pd.Series, max_entry: int, *, largest: bool, limit: int) -> list[int]:
    """Rank the previous close in a trailing window and enter one close later.

    The old full-history top-N ranking changed old trades whenever prices
    were appended. Here limit denotes the target number per 1,000 candidate
    observations. No signal is inferred when a filter rejects a candidate.
    """
    prior = pd.to_numeric(series, errors="coerce").replace([float("inf"), float("-inf")], float("nan")).shift(1)
    if max_entry < 1:
        return []
    percentile = max(0.001, min(0.5, limit / 1_000.0))
    window = prior.shift(1).rolling(252, min_periods=1)
    threshold = window.quantile(1.0 - percentile if largest else percentile)
    eligible = prior.ge(threshold) if largest else prior.le(threshold)
    # Strictly historical warm-up. Once the first observation is available,
    # it can only serve as a reference for a subsequent close.
    return prior.index[eligible & prior.notna() & (prior.index <= max_entry)].tolist()


def _workbench_template_rule_profile(template: str, custom_rules: dict[str, Any] | None = None) -> str:
    if template == "Custom Rule Builder":
        normalized = _normalize_workbench_custom_rules(custom_rules)
        return f"Custom Rule Builder:{normalized['signal']}:{normalized['selection']}:{normalized['market_filter']}:{normalized['exit_policy']}"
    if template in WORKBENCH_TEMPLATES:
        return template
    return "Momentum"


def _build_workbench_equity_curve(trades: list[dict[str, Any]]) -> list[dict[str, Any]]:
    curve: list[dict[str, Any]] = []
    cumulative_gross = 0.0
    cumulative_net = 0.0
    peak_net = 0.0
    for index, trade in enumerate(sorted(trades, key=lambda row: (row["exit_date"], row["symbol"])), start=1):
        cumulative_gross = round(cumulative_gross + float(trade["gross_return"]), 6)
        cumulative_net = round(cumulative_net + float(trade["net_return"]), 6)
        peak_net = max(peak_net, cumulative_net)
        drawdown = round(cumulative_net - peak_net, 6)
        curve.append(
            {
                "step": index,
                "date": trade["exit_date"],
                "symbol": trade["symbol"],
                "cumulative_gross_return": cumulative_gross,
                "cumulative_net_return": cumulative_net,
                "drawdown": drawdown,
            }
        )
    return curve


def _build_workbench_portfolio_diagnostics(
    trades: list[dict[str, Any]],
    equity_curve: list[dict[str, Any]],
    holding_period_days: int,
    analysis_mode: str,
) -> dict[str, Any]:
    net_returns = sorted((float(row["net_return"]) for row in trades), reverse=True)
    gross_returns = [float(row["gross_return"]) for row in trades]
    winners = [value for value in net_returns if value > 0]
    losers = [value for value in net_returns if value <= 0]
    total_net = round(sum(net_returns), 6)
    total_gross = round(sum(gross_returns), 6)
    top1 = round(net_returns[0], 6) if net_returns else 0.0
    top3 = round(sum(net_returns[:3]), 6) if net_returns else 0.0
    top_decile_count = max(1, int(len(net_returns) * 0.1)) if len(net_returns) >= 10 else len(net_returns)
    top_decile = round(sum(net_returns[:top_decile_count]), 6) if net_returns else 0.0
    max_drawdown = round(min((float(row["drawdown"]) for row in equity_curve), default=0.0), 6)
    underwater_steps = sum(1 for row in equity_curve if float(row.get("drawdown", 0)) < 0)
    time_underwater_ratio = round(underwater_steps / len(equity_curve), 6) if equity_curve else 0.0
    average_winner = round(sum(winners) / len(winners), 6) if winners else 0.0
    average_loser = round(sum(losers) / len(losers), 6) if losers else 0.0
    payoff_ratio = round(average_winner / abs(average_loser), 6) if average_loser else None
    exit_year_returns: dict[str, float] = {}
    for trade in trades:
        year = str(trade["exit_date"])[:4]
        exit_year_returns[year] = round(exit_year_returns.get(year, 0.0) + float(trade["net_return"]), 6)
    positive_years = sum(1 for value in exit_year_returns.values() if value > 0)
    exposure_proxy = round((len(trades) * holding_period_days) / max(1, len({row["symbol"] for row in trades}) * 252), 6) if trades else 0.0
    top_decile_contribution = round(top_decile / total_net, 6) if total_net > 0 else None
    return {
        "mode": analysis_mode,
        "holding_period_days": int(holding_period_days),
        "trade_count": len(trades),
        "total_gross_return": total_gross,
        "total_net_return": total_net,
        "max_drawdown": max_drawdown,
        "time_underwater_ratio": time_underwater_ratio,
        "top1_contribution": top1,
        "top3_contribution": top3,
        "top_decile_contribution": top_decile_contribution,
        "top_decile_net_return": top_decile,
        "positive_years": positive_years,
        "year_count": len(exit_year_returns),
        "year_returns": exit_year_returns,
        "average_winner": average_winner,
        "average_loser": average_loser,
        "payoff_ratio": payoff_ratio,
        "exposure_proxy": exposure_proxy,
    }


def _build_workbench_bias_warnings(manifest: dict[str, Any], local_summary: dict[str, Any], portfolio_diagnostics: dict[str, Any]) -> list[dict[str, str]]:
    warnings: list[dict[str, str]] = []
    template = str(manifest.get("template", ""))
    universe = str(manifest.get("universe", "")).lower()
    mode = str(manifest.get("analysis_mode", "Trading"))
    event_templates = {"PDUFA Run-Up", "Form 4 Cluster Buying", "13D Activist Follow-On", "Catalyst", "PEAD"}
    proxy_scope = any(token in universe for token in ["active-only", "expanded local", "local archived"])
    drawdown = abs(float(portfolio_diagnostics.get("max_drawdown", 0.0)))
    total_net = float(portfolio_diagnostics.get("total_net_return", 0.0))
    if mode == "Investment" and template in event_templates and proxy_scope:
        warnings.append(
            {
                "warning_id": "SURVIVORSHIP_BIAS_SUSPECTED_HIGH",
                "severity": "high",
                "message": "Event-driven investment proxy uses local/active-style data without historical delisted issuers, so returns and drawdown may be artificially smooth.",
            }
        )
    if mode == "Investment" and total_net > 0 and drawdown > 0 and abs(total_net / drawdown) > 10:
        warnings.append(
            {
                "warning_id": "DRAWNDOWN_TOO_SMOOTH_FOR_EVENT_BASKET",
                "severity": "medium",
                "message": "Portfolio return is much larger than observed drawdown; this is plausible only after verifying delisted prices and PIT membership.",
            }
        )
    if str(local_summary.get("data_scope", "")).lower() in {"smallcap_active_only_scope", "expanded_local_research_scope", "full_local_archived_panel"}:
        warnings.append(
            {
                "warning_id": "PROXY_DATA_SCOPE_NOT_PROMOTABLE",
                "severity": "medium",
                "message": "The routed local scope is useful for UX and diagnostics but cannot promote a real strategy without a survivor-bias-free source gate.",
            }
        )
    return warnings


def _build_workbench_robustness_panel(
    trades: list[dict[str, Any]],
    cost_bps: int,
    *,
    analysis_mode: str = "Trading",
    portfolio_diagnostics: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    net_returns = sorted((float(row["net_return"]) for row in trades), reverse=True)
    gross_returns = [float(row["gross_return"]) for row in trades]
    trade_count = len(net_returns)
    net_sum = round(sum(net_returns), 6)
    ex_top1 = round(sum(net_returns[1:]), 6) if trade_count > 1 else 0.0
    ex_top3 = round(sum(net_returns[3:]), 6) if trade_count > 3 else 0.0
    trim_count = max(1, int(trade_count * 0.1)) if trade_count >= 100 else 0
    ex_top_decile = round(sum(net_returns[trim_count:]), 6) if trim_count else None
    median_return = round(float(pd.Series(net_returns).median()), 6) if net_returns else 0.0
    win_rate = round(sum(1 for value in net_returns if value > 0) / trade_count, 6) if trade_count else 0.0
    stressed_cost = round((cost_bps * 1.5) / 10000, 6)
    stressed_net_sum = round(sum(gross_returns) - (stressed_cost * trade_count), 6)
    outlier_status = "SKIP"
    outlier_mode = "sample_size_only"
    outlier_detail = "Sample below 10 trades: outlier removal would destroy too much of the panel."
    if 10 <= trade_count < 30:
        outlier_status = "PASS" if ex_top1 > 0 else "BLOCK"
        outlier_mode = "ex_top1"
        outlier_detail = "10-29 trades: only the single best trade is removed."
    elif 30 <= trade_count < 100:
        outlier_status = "PASS" if ex_top3 > 0 else "BLOCK"
        outlier_mode = "ex_top3"
        outlier_detail = "30-99 trades: removes the three best trades."
    elif trade_count >= 100:
        outlier_status = "PASS" if ex_top_decile is not None and ex_top_decile > 0 else "BLOCK"
        outlier_mode = "ex_top_decile"
        outlier_detail = "100+ trades: removes the top decile of trades."
    median_status = "PASS" if median_return > 0 else "BLOCK"
    win_rate_status = "PASS" if win_rate >= 0.5 else "BLOCK"
    median_detail = "Requires the typical trade, not only the average, to be positive."
    win_rate_detail = "Requires at least half the local trades to be positive."
    if analysis_mode == "Investment":
        median_status = "INFO"
        win_rate_status = "INFO"
        median_detail = "Investment/convex mode records median trade quality but does not reject only because the typical trade is negative."
        win_rate_detail = "Investment/convex mode records hit rate but does not require more than half of trades to win."
    panel = {
        "trade_count_gate": {
            "status": "PASS" if trade_count >= 30 else "BLOCK",
            "value": trade_count,
            "threshold": 30,
            "detail": "Requires at least 30 local trades before a research candidate label.",
        },
        "outlier_dependency_gate": {
            "status": outlier_status,
            "value": {"net_sum": net_sum, "ex_top1": ex_top1, "ex_top3": ex_top3, "ex_top_decile": ex_top_decile, "mode": outlier_mode},
            "detail": outlier_detail,
        },
        "median_return_gate": {
            "status": median_status,
            "value": median_return,
            "detail": median_detail,
        },
        "win_rate_gate": {
            "status": win_rate_status,
            "value": win_rate,
            "threshold": 0.5,
            "detail": win_rate_detail,
        },
        "cost_stress_gate": {
            "status": "PASS" if stressed_net_sum > 0 else "BLOCK",
            "value": {"stressed_cost_return": stressed_cost, "stressed_net_sum": stressed_net_sum},
            "detail": "Replays the trade list with 1.5x the declared round-trip cost.",
        },
    }
    if analysis_mode == "Investment" and portfolio_diagnostics is not None:
        total_net = float(portfolio_diagnostics.get("total_net_return", 0.0))
        top_decile_contribution = portfolio_diagnostics.get("top_decile_contribution")
        concentration_pass = top_decile_contribution is None or float(top_decile_contribution) <= 0.8
        panel["portfolio_total_return_gate"] = {
            "status": "PASS" if total_net > 0 else "BLOCK",
            "value": total_net,
            "detail": "Investment mode requires the whole local portfolio basket to be positive after costs.",
        }
        panel["convex_concentration_gate"] = {
            "status": "PASS" if concentration_pass else "WARN",
            "value": {
                "top_decile_contribution": top_decile_contribution,
                "top_decile_net_return": portfolio_diagnostics.get("top_decile_net_return"),
            },
            "detail": "Warns when the portfolio is mostly one cluster of jackpot trades rather than a repeatable basket.",
        }
    return panel


def _build_workbench_verdict(
    robustness_panel: dict[str, dict[str, Any]],
    validation_summary: dict[str, int],
    *,
    analysis_mode: str = "Trading",
    portfolio_diagnostics: dict[str, Any] | None = None,
    bias_warnings: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    if validation_summary["block"] > 0:
        decision = "DRY_RUN_BLOCKED"
    elif robustness_panel["trade_count_gate"]["status"] == "BLOCK":
        decision = "REJECTED_SAMPLE_TOO_SMALL"
    elif robustness_panel["outlier_dependency_gate"]["status"] == "BLOCK":
        decision = "REJECTED_OUTLIER_DEPENDENCY"
    elif robustness_panel["cost_stress_gate"]["status"] == "BLOCK":
        decision = "REJECTED_COST_STRESS"
    elif analysis_mode == "Investment" and robustness_panel.get("portfolio_total_return_gate", {}).get("status") == "BLOCK":
        decision = "REJECTED_NEGATIVE_PORTFOLIO"
    elif analysis_mode != "Investment" and (robustness_panel["median_return_gate"]["status"] == "BLOCK" or robustness_panel["win_rate_gate"]["status"] == "BLOCK"):
        decision = "REJECTED_WEAK_DISTRIBUTION"
    else:
        decision = "INVESTMENT_RESEARCH_CANDIDATE_ONLY" if analysis_mode == "Investment" else "RESEARCH_CANDIDATE_ONLY"
    blockers = [name for name, gate in robustness_panel.items() if gate.get("status") == "BLOCK"]
    warnings = [name for name, gate in robustness_panel.items() if gate.get("status") == "WARN"]
    summary = "Promotion remains disabled. This verdict only determines whether the dry-run deserves deeper research."
    if analysis_mode == "Investment":
        summary = "Promotion remains disabled. Investment mode judges the basket as a portfolio, so weak per-trade median or win rate is diagnostic rather than automatically fatal."
    if bias_warnings:
        warning_ids = ", ".join(warning["warning_id"] for warning in bias_warnings)
        summary = f"{summary} Bias status: PROXY_INVESTMENT_CANDIDATE_ONLY until warnings are resolved ({warning_ids})."
    return {
        "decision": decision,
        "promotion_allowed": False,
        "blockers": blockers,
        "warnings": warnings,
        "summary": summary,
    }


def _build_workbench_markdown_report(
    manifest: dict[str, Any],
    local_summary: dict[str, Any],
    robustness_panel: dict[str, dict[str, Any]],
    verdict: dict[str, Any],
    trades: list[dict[str, Any]],
    portfolio_diagnostics: dict[str, Any] | None = None,
    bias_warnings: list[dict[str, str]] | None = None,
) -> str:
    lines = [
        "# Workbench Dry-Run Report",
        "",
        f"Strategy: {manifest['strategy_name']}",
        f"Template: {manifest['template']}",
        f"Analysis mode: {manifest.get('analysis_mode', 'Trading')}",
        f"Universe: {manifest['universe']}",
        f"Data scope: {local_summary.get('data_scope', 'unknown')}",
        f"Selected symbols: {', '.join(local_summary.get('selected_symbols', [])) or 'none'}",
        "",
        "## Verdict",
        f"Decision: {verdict['decision']}",
        f"Promotion allowed: {verdict['promotion_allowed']}",
        f"Blockers: {', '.join(verdict['blockers']) or 'none'}",
        "",
        "## Robustness Gates",
    ]
    for name, gate in robustness_panel.items():
        lines.append(f"- {name}: {gate['status']} | {gate['value']}")
    if portfolio_diagnostics is not None:
        lines.extend(
            [
                "",
                "## Portfolio Diagnostics",
                f"- total_net_return: {portfolio_diagnostics['total_net_return']}",
                f"- max_drawdown: {portfolio_diagnostics['max_drawdown']}",
                f"- time_underwater_ratio: {portfolio_diagnostics['time_underwater_ratio']}",
                f"- top_decile_contribution: {portfolio_diagnostics['top_decile_contribution']}",
                f"- payoff_ratio: {portfolio_diagnostics['payoff_ratio']}",
            ]
        )
    if bias_warnings:
        lines.extend(["", "## Bias Warnings"])
        for warning in bias_warnings:
            lines.append(f"- {warning['warning_id']} ({warning['severity']}): {warning['message']}")
    lines.extend(["", "## Trades", f"Trade count: {len(trades)}"])
    for trade in trades[:10]:
        lines.append(f"- {trade['symbol']} {trade['entry_date']} -> {trade['exit_date']}: net {trade['net_return']}")
    return "\n".join(lines) + "\n"


def _workbench_why_text(manifest: dict[str, Any], verdict: dict[str, Any]) -> str:
    if manifest.get("analysis_mode") == "Investment":
        return (
            "The manifest passed the pre-run checks and was replayed as an investment/convex basket on archived local OHLCV. "
            "This mode treats low win rate and negative median trade as diagnostics, then asks whether the portfolio survives costs, drawdown, and jackpot concentration. "
            "No provider query was made, and event-heavy templates remain proxy tests until real point-in-time calendars are attached."
        )
    return "The manifest passed the pre-run checks and was replayed on the archived local OHLCV panel. No provider query was made."


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if hasattr(value, "item"):
        return value.item()
    return value


def _validation_row(check: str, passed: bool, detail: str) -> dict[str, str]:
    return {"check": check, "status": "PASS" if passed else "BLOCK", "detail": detail}


def build_strategy_chart_story(profile_key: str, *, price_file: str | Path = PRICE_FILE) -> dict[str, Any]:
    profile = next(item for item in STRATEGY_PROFILES if item.key == profile_key)
    prices = load_csv(Path(price_file))
    if prices.empty:
        return {
            "title": f"{profile.name} / no local price panel",
            "symbol": "",
            "prices": pd.DataFrame(columns=["date", "open", "high", "low", "close", "volume"]),
            "markers": [],
            "explanation": "No local OHLCV panel was available for this chart story.",
        }
    prices = prices.copy()
    prices["date"] = pd.to_datetime(prices["date"])
    symbol, preferred_date = _chart_seed(profile_key)
    if symbol not in set(prices["symbol"].astype(str)):
        symbol = str(prices["symbol"].iloc[0])
    symbol_prices = prices[prices["symbol"].astype(str) == symbol].sort_values("date").reset_index(drop=True)
    center = pd.Timestamp(preferred_date)
    if not ((symbol_prices["date"] - center).abs().min() <= pd.Timedelta(days=45)):
        center = symbol_prices.iloc[min(80, len(symbol_prices) - 1)]["date"]
    window = symbol_prices[(symbol_prices["date"] >= center - pd.Timedelta(days=45)) & (symbol_prices["date"] <= center + pd.Timedelta(days=45))].copy()
    if len(window) < 12:
        window = symbol_prices.head(min(60, len(symbol_prices))).copy()
    markers = _chart_markers(profile_key, window)
    return {
        "title": _chart_title(profile_key, profile.name, symbol),
        "symbol": symbol,
        "prices": window[["date", "open", "high", "low", "close", "volume"]].reset_index(drop=True),
        "markers": markers,
        "explanation": _chart_explanation(profile_key),
    }


def _chart_seed(profile_key: str) -> tuple[str, str]:
    seeds = {
        "xmom": ("CRMD", "2022-04-04"),
        "gaprev": ("CABA", "2022-07-28"),
        "sec8k": ("AEHR", "2023-01-06"),
        "pead": ("CRMD", "2024-05-09"),
        "lowvol": ("IOVA", "2022-05-04"),
        "form4": ("AEHR", "2023-03-31"),
        "dollarbar": ("ARRY", "2024-02-28"),
        "orb930": ("CRMD", "2022-07-28"),
        "regime": ("IWM", "2024-08-05"),
    }
    return seeds.get(profile_key, ("AEHR", "2023-01-06"))


def _chart_markers(profile_key: str, prices: pd.DataFrame) -> list[dict[str, Any]]:
    if prices.empty:
        return []
    count = len(prices)
    buy_idx = min(max(count // 3, 0), count - 1)
    exit_idx = min(max((count * 2) // 3, 0), count - 1)
    block_idx = count - 1
    labels = {
        "xmom": ("BUY: top momentum candidate", "EXIT: 21d hold", "BLOCK: ex-top3 fragility"),
        "gaprev": ("WATCH: gap-down setup", "BUY: reclaim attempt", "BLOCK: cost realism"),
        "sec8k": ("EVENT: 8-K shock", "ORACLE: 09:45 tape read", "BLOCK: direction failed"),
        "pead": ("EVENT: earnings window", "NEED: SUE direction", "BLOCK: no PIT consensus"),
        "lowvol": ("FILTER: tradability pass", "BUY: low-vol basket", "BLOCK: negative net"),
        "form4": ("FILING: Form 4 scan", "NEED: cluster buy", "BLOCK: no events"),
        "dollarbar": ("TRANSFORM: dollar bars", "PROBE: micro-reversion", "BLOCK: net negative"),
        "orb930": ("MARK: 09:30 range", "TRADE: first breakout", "BLOCK: median negative"),
        "regime": ("CLASSIFY: regime", "OVERLAY: risk rules", "MODE: diagnostics only"),
    }
    first, second, third = labels.get(profile_key, ("Signal", "Decision", "Gate"))
    return [
        _marker(prices.iloc[buy_idx], first, "buy"),
        _marker(prices.iloc[exit_idx], second, "exit"),
        _marker(prices.iloc[block_idx], third, "block"),
    ]


def _marker(row: pd.Series, label: str, kind: str) -> dict[str, Any]:
    return {
        "date": pd.Timestamp(row["date"]).date().isoformat(),
        "price": float(row["close"]),
        "label": label,
        "kind": kind,
    }


def _chart_title(profile_key: str, strategy_name: str, symbol: str) -> str:
    if profile_key == "pead":
        return f"{strategy_name}: why the chart is not enough ({symbol})"
    if profile_key in {"form4", "sec8k"}:
        return f"{strategy_name}: catalyst mapped onto price ({symbol})"
    return f"{strategy_name}: signal anatomy on {symbol}"


def _chart_explanation(profile_key: str) -> str:
    explanations = {
        "xmom": "The attractive section is not automatically alpha: the lab shows the apparent momentum depended on a few extreme winners.",
        "gaprev": "The buy zone only exists after RTH remapping. Daily gaps were rejected because they mixed pre-market and regular-session reality.",
        "sec8k": "The event produces volatility, but the opening tape did not supply a reliable long-only direction.",
        "pead": "A price reaction can illustrate the event, but the strategy remains blocked without point-in-time consensus surprise.",
        "lowvol": "The chart shows a tradable-looking segment, but the basket failed both gross/net and median gates.",
        "form4": "The visual idea is simple: buy after verified insider clusters. The tested universe produced no tradable cluster panel.",
        "dollarbar": "Dollar bars improved statistical stability, but the directional micro-reversion probe still failed after costs.",
        "orb930": "The chart illustrates the opening-range contract: mark the first range, wait for a breakout, then let stop/target decide. The real cross-asset run still failed the median gate.",
        "regime": "This is no longer a buy/sell strategy: the chart shows how the lab now classifies context before allowing research actions.",
    }
    return explanations.get(profile_key, "The chart demonstrates the strategy logic and the governance gate that controlled it.")


def load_portfolio_lab_components(*, root: Path = Path("."), limit: int = 40) -> list[dict[str, Any]]:
    return load_workbench_portfolio_components(root=root, limit=limit)


def build_strategy_factory_components(*, max_variants: int = 120, root: Path = Path(".")) -> list[dict[str, Any]]:
    """Generate governed, never-promotable strategy variants not manually created in Workbench."""

    universes = ["expanded local research sandbox", "large-cap / ETF clean-data sandbox"]
    holding_periods = [5, 20, 45, 90, 180]
    cost_bps_values = [100, 375, 500]
    eligible_templates = {
        row["template"]
        for row in build_factory_data_eligibility_report()["eligible_templates"]
        if row.get("factory_search_allowed")
    }
    components: list[dict[str, Any]] = []
    trade_cache = {}
    for universe in universes:
        if "large-cap / etf" in universe.lower() and not (root / LARGECAP_PRICE_FILE).is_file():
            continue
        panel = _load_workbench_price_panel({"universe": universe}, root=root)
        if panel.empty:
            continue
        for holding_period in holding_periods:
            for cost_bps in cost_bps_values:
                for template in WORKBENCH_TEMPLATES:
                    if template not in eligible_templates:
                        continue
                    if len(components) >= max_variants:
                        return components
                    event_template = template in {"Catalyst", "PEAD", "Form 4 Cluster Buying", "PDUFA Run-Up", "13D Activist Follow-On"}
                    manifest = build_workbench_manifest(
                        name=f"Factory {template} {holding_period}d {cost_bps}bps",
                        template=template,
                        universe=universe,
                        holding_period_days=holding_period,
                        cost_bps=cost_bps,
                        allow_provider_query=event_template,
                        strategy_mode="Auto",
                    )
                    validation = validate_workbench_manifest(manifest)
                    preview = build_controlled_backtest_preview(
                        manifest, validation, price_file=root / PRICE_FILE, _panel=panel, _trade_cache=trade_cache,
                    )
                    component = _factory_component_from_preview(manifest, preview)
                    if component is not None:
                        components.append(component)
    return components


def _factory_component_from_preview(manifest: dict[str, Any], preview: dict[str, Any]) -> dict[str, Any] | None:
    trades = preview.get("trade_rows", [])
    if not isinstance(trades, list) or not trades:
        return None
    signature = workbench_manifest_signature(manifest)
    verdict = preview.get("automatic_verdict", {})
    cost = preview.get("cost_breakdown", {})
    warnings = preview.get("bias_warnings", []) or []
    warning_ids = [str(row.get("warning_id", row.get("message", "UNKNOWN_WARNING"))) for row in warnings if isinstance(row, dict)]
    inline_returns = [
        {
            "period": str(row.get("exit_date") or f"step-{index:05d}"),
            "net_return": float(row.get("net_return", 0.0) or 0.0),
        }
        for index, row in enumerate(trades, start=1)
        if isinstance(row, dict)
    ]
    return {
        "component_id": f"FACTORY-{signature}",
        "strategy_name": manifest["strategy_name"],
        "template": manifest["template"],
        "analysis_mode": manifest.get("analysis_mode", "Trading"),
        "decision": verdict.get("decision", preview.get("decision", "UNKNOWN")),
        "promotion_allowed": False,
        "bias_warnings": sorted(set([*warning_ids, "FACTORY_GENERATED_NOT_PREREGISTERED"])),
        "provider_query_performed": False,
        "trade_count": int(preview.get("simulated_trades") or len(trades)),
        "net_return_sum": float(cost.get("net_return_sum") or preview.get("net_edge_proxy") or 0.0),
        "gross_return_sum": float(cost.get("gross_return_sum") or 0.0),
        "cost_bps": int(manifest.get("cost_bps") or 0),
        "artifact_dir": "",
        "trade_list_path": "",
        "equity_curve_path": "",
        "inline_returns": inline_returns,
        "factory_manifest": manifest,
        "factory_preview": preview,
        "source": "factory_generated",
        "return_kind": "trade_sum",
    }


def materialize_factory_components_as_workbench_runs(
    components: list[dict[str, Any]],
    selected_component_ids: list[str],
    *,
    root: Path = Path("."),
) -> dict[str, Any]:
    """Persist selected generated recipes as Workbench bundles without laundering provenance."""

    selected = set(selected_component_ids)
    bundles: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    for component in components:
        component_id = str(component.get("component_id", ""))
        if component_id not in selected:
            continue
        if str(component.get("source", "")) != "factory_generated":
            skipped.append({"component_id": component_id, "reason": "not_factory_generated"})
            continue
        manifest = component.get("factory_manifest")
        preview = component.get("factory_preview")
        if not isinstance(manifest, dict) or not isinstance(preview, dict):
            skipped.append({"component_id": component_id, "reason": "missing_factory_manifest_or_preview"})
            continue

        materialized_manifest = dict(manifest)
        materialized_manifest["strategy_name"] = f"Materialized {manifest.get('strategy_name', component_id)}"
        materialized_manifest["factory_source_component_id"] = component_id
        materialized_manifest["promotion_allowed"] = False
        validation_rows = validate_workbench_manifest(materialized_manifest)

        materialized_preview = dict(preview)
        existing_warnings = [
            warning for warning in materialized_preview.get("bias_warnings", []) if isinstance(warning, dict)
        ]
        warning_ids = {str(warning.get("warning_id")) for warning in existing_warnings}
        for warning_id, message in [
            (
                "FACTORY_GENERATED_NOT_PREREGISTERED",
                "This Workbench run was materialized from an automatically generated factory recipe.",
            ),
            (
                "FACTORY_SELECTED_AFTER_SEARCH_NOT_PROMOTABLE",
                "The rule was selected after a portfolio search and cannot be used as promotion evidence.",
            ),
        ]:
            if warning_id not in warning_ids:
                existing_warnings.append({"warning_id": warning_id, "severity": "high", "message": message})
        materialized_preview["bias_warnings"] = existing_warnings
        verdict = dict(materialized_preview.get("automatic_verdict", {}))
        verdict["promotion_allowed"] = False
        verdict["decision"] = "FACTORY_MATERIALIZED_DIAGNOSTIC_ONLY"
        blockers = list(verdict.get("blockers", []))
        for blocker in ["factory_generated_scope", "selected_after_search"]:
            if blocker not in blockers:
                blockers.append(blocker)
        verdict["blockers"] = blockers
        verdict["summary"] = "Materialized from factory search; diagnostic only, not promotion evidence."
        materialized_preview["automatic_verdict"] = verdict
        materialized_preview["decision"] = "FACTORY_MATERIALIZED_DIAGNOSTIC_ONLY"
        materialized_preview["promotion_allowed"] = False
        materialized_preview["factory_materialization"] = {
            "source_component_id": component_id,
            "selected_after_search": True,
            "promotion_allowed": False,
            "next_step": "Manually preregister this hypothesis before any real backtest can count as evidence.",
        }
        bundles.append(persist_workbench_run_bundle(materialized_manifest, validation_rows, materialized_preview, root=root))

    return {
        "materialized_count": len(bundles),
        "skipped_count": len(skipped),
        "bundles": bundles,
        "skipped": skipped,
        "promotion_allowed": False,
        "next_step": "Reload Portfolio Lab and rerun with materialized diagnostic artifacts.",
    }


def build_portfolio_preregistration_draft(
    components: list[dict[str, Any]],
    selected_component_ids: list[str],
    *,
    source_search: dict[str, Any] | None = None,
    candidate_type: str = "static_portfolio",
    regime_switching_diagnostic: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build an auditable draft that freezes a generated portfolio idea before any real test."""

    selected = set(selected_component_ids)
    chosen = [component for component in components if str(component.get("component_id")) in selected]
    selected_components = [
        {
            "component_id": str(component.get("component_id", "")),
            "strategy_name": str(component.get("strategy_name", "")),
            "template": str(component.get("template", "")),
            "analysis_mode": str(component.get("analysis_mode", "")),
            "decision_at_selection_time": str(component.get("decision", "")),
            "source": str(component.get("source", "saved_workbench")),
            "trade_count_proxy": int(component.get("trade_count", 0) or 0),
            "net_return_sum_proxy": float(component.get("net_return_sum", 0.0) or 0.0),
            "cost_bps": int(component.get("cost_bps", 0) or 0),
            "bias_warnings": list(component.get("bias_warnings", [])),
        }
        for component in chosen
    ]
    source_summary: dict[str, int] = {}
    for component in selected_components:
        source = component["source"]
        source_summary[source] = source_summary.get(source, 0) + 1
    disclosure_flags = ["selected_after_search", "portfolio_diagnostic_only", "promotion_locked_false"]
    if source_summary.get("factory_generated", 0) or source_summary.get("factory_materialized", 0):
        disclosure_flags.append("factory_generated_scope")
    if any(component["bias_warnings"] for component in selected_components):
        disclosure_flags.append("component_bias_warnings_present")
    candidate_type = candidate_type if candidate_type in {"static_portfolio", "dynamic_regime_switching"} else "static_portfolio"
    switching_summary = dict((regime_switching_diagnostic or {}).get("summary", {}))
    dynamic_delta = float(switching_summary.get("dynamic_vs_static_delta", 0.0) or 0.0)
    if candidate_type == "dynamic_regime_switching":
        disclosure_flags.append("dynamic_regime_switching_proxy_only")
        if dynamic_delta < 0:
            disclosure_flags.append("dynamic_underperformed_static_proxy")

    signature_payload = {
        "selected_component_ids": sorted(selected),
        "source_search": source_search or {},
        "source_summary": source_summary,
        "candidate_type": candidate_type,
        "regime_switching_summary": switching_summary if candidate_type == "dynamic_regime_switching" else {},
    }
    draft_id = hashlib.sha256(json.dumps(signature_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()[:16]
    template_mix = sorted({component["template"] for component in selected_components})
    falsification_criteria = [
        "Archive if the basket fails after removing the strongest component.",
        "Archive if cost stress at 1.5x declared costs flips the net result negative.",
        "Archive if a single component contributes more than 40% of positive contribution.",
        "Archive if high correlation shows the basket is a hidden duplicate bet.",
        "Archive or keep diagnostic-only if any component still depends on factory-generated/proxy data.",
    ]
    if candidate_type == "dynamic_regime_switching":
        falsification_criteria.extend(
            [
                "Archive if dynamic regime switching underperforms the static baseline under true data.",
                "Archive if any regime has fewer than the predeclared minimum independent periods.",
                "Archive if a regime route depends on post-return optimization rather than predeclared rules.",
            ]
        )
    draft = {
        "draft_id": draft_id,
        "trial_id": f"PORTFOLIO-PREREG-{draft_id.upper()}",
        "status": "DYNAMIC_REGIME_SWITCHING_DRAFT_REQUIRES_MANUAL_APPROVAL" if candidate_type == "dynamic_regime_switching" else "PREREGISTRATION_DRAFT_REQUIRES_MANUAL_APPROVAL",
        "candidate_type": candidate_type,
        "promotion_allowed": False,
        "paper_trading_allowed": False,
        "live_trading_allowed": False,
        "provider_query_allowed": False,
        "market_data_download_allowed": False,
        "hypothesis": (
            "A dynamic regime-switching basket may improve robustness by activating only the strategy sleeves allowed by the current market regime."
            if candidate_type == "dynamic_regime_switching"
            else "A bounded basket of separately governed strategy components may be more robust than any single component after costs, duplicate removal, correlation checks, and ex-best stress."
        ),
        "selected_components": selected_components,
        "source_summary": source_summary,
        "template_mix": template_mix,
        "source_search": source_search or {},
        "anti_overfit_disclosures": disclosure_flags,
        "frozen_allocation_policy": {
            "allowed_policies": ["sleeve_allocation", "equal_weight", "inverse_volatility"],
            "default_policy": "sleeve_allocation",
            "weight_optimization_allowed": False,
            "reason": "Weights must be explainable before the validation run; no hindsight Sharpe optimization.",
        },
        "falsification_criteria": falsification_criteria,
        "required_next_step": "User must manually approve this draft, then rerun as a separately pre-registered portfolio trial before interpreting candidate status.",
    }
    if candidate_type == "dynamic_regime_switching":
        draft["regime_switching_contract"] = {
            "status": "DYNAMIC_REGIME_SWITCHING_CONTRACT_FROZEN",
            "regime_source": "local_regime_map_majority_vote",
            "activation_rule": "At each period, infer active regime before reading component returns and include only router-allowed sleeves.",
            "blocked_postures": ["BLOCK", "OBSERVE_ONLY"],
            "allowed_postures": ["REDUCE", "ALLOW_PROXY", "RISK_OVERLAY"],
            "fallback_action": "cash_when_no_component_allowed",
            "rebalance_frequency": "on_regime_change_or_period_boundary",
            "weighting_rule": "normalize_allowed_component_posture_multipliers",
            "optimization_allowed": False,
            "proxy_summary": switching_summary,
            "regime_usage": list((regime_switching_diagnostic or {}).get("regime_usage", [])),
        }
    return draft


def persist_portfolio_preregistration_draft(draft: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_PREREG_OUTPUT_DIR / str(draft["draft_id"])
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "portfolio_preregistration.json"
    markdown_path = output_dir / "portfolio_preregistration.md"
    json_path.write_text(json.dumps(_json_safe(draft), indent=2, sort_keys=True), encoding="utf-8")
    markdown_lines = [
        f"# Portfolio Pre-Registration Draft: {draft['trial_id']}",
        "",
        f"- status: `{draft['status']}`",
        f"- candidate_type: `{draft.get('candidate_type', 'static_portfolio')}`",
        "- manual approval required: `true`",
        "- promotion_allowed: `false`",
        "- paper_trading_allowed: `false`",
        "- live_trading_allowed: `false`",
        "",
        "## Hypothesis",
        "",
        str(draft["hypothesis"]),
        "",
        "## Selected Components",
        "",
    ]
    for component in draft.get("selected_components", []):
        markdown_lines.append(
            f"- `{component['component_id']}` | {component['strategy_name']} | {component['template']} | source `{component['source']}`"
        )
    if draft.get("candidate_type") == "dynamic_regime_switching":
        contract = draft.get("regime_switching_contract", {})
        summary = contract.get("proxy_summary", {})
        markdown_lines.extend(
            [
                "",
                "## Dynamic Regime-Switching Contract",
                "",
                f"- activation_rule: `{contract.get('activation_rule', '')}`",
                f"- fallback_action: `{contract.get('fallback_action', '')}`",
                f"- rebalance_frequency: `{contract.get('rebalance_frequency', '')}`",
                f"- weighting_rule: `{contract.get('weighting_rule', '')}`",
                f"- optimization_allowed: `{str(contract.get('optimization_allowed', False)).lower()}`",
                f"- dynamic_vs_static_delta_proxy: `{summary.get('dynamic_vs_static_delta', 0.0)}`",
            ]
        )
    markdown_lines.extend(
        [
            "",
            "## Anti-Overfit Disclosures",
            "",
            *[f"- `{flag}`" for flag in draft.get("anti_overfit_disclosures", [])],
            "",
            "## Falsification Criteria",
            "",
            *[f"- {criterion}" for criterion in draft.get("falsification_criteria", [])],
            "",
            "## Required Next Step",
            "",
            str(draft["required_next_step"]),
        ]
    )
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "json_path": str(json_path),
        "markdown_path": str(markdown_path),
    }


def build_portfolio_preregistration_approval_gate(
    draft: dict[str, Any],
    *,
    approved_by: str = "local_user",
    approval_note: str = "",
) -> dict[str, Any]:
    return {
        "approval_gate_id": f"PORTFOLIO-PREREG-APPROVAL-{draft['draft_id']}",
        "draft_id": draft["draft_id"],
        "trial_id": draft["trial_id"],
        "status": "APPROVED_FOR_SEPARATE_PORTFOLIO_TRIAL_ONLY",
        "approved_by": approved_by.strip() or "local_user",
        "approval_note": approval_note.strip(),
        "approved_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "promotion_allowed": False,
        "paper_trading_allowed": False,
        "live_trading_allowed": False,
        "provider_query_allowed": False,
        "market_data_download_allowed": False,
        "next_allowed_action": "separate_portfolio_trial_dry_run",
        "blocked_actions": [
            "paper_trading",
            "live_trading",
            "promotion_without_final_decision",
            "provider_query_without_new_gate",
            "market_data_download_without_new_gate",
        ],
        "anti_overfit_disclosures": list(draft.get("anti_overfit_disclosures", [])),
        "falsification_criteria": list(draft.get("falsification_criteria", [])),
        "required_next_step": "Run a separate portfolio trial from this approved draft; do not reuse factory-search metrics as evidence.",
    }


def persist_portfolio_preregistration_approval_gate(gate: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_PREREG_OUTPUT_DIR / str(gate["draft_id"])
    output_dir.mkdir(parents=True, exist_ok=True)
    approval_gate_path = output_dir / "portfolio_preregistration_approval_gate.json"
    approval_gate_path.write_text(json.dumps(_json_safe(gate), indent=2, sort_keys=True), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "approval_gate_path": str(approval_gate_path),
    }


def build_separate_portfolio_trial_dry_run(
    draft: dict[str, Any],
    approval_gate: dict[str, Any] | None,
    components: list[dict[str, Any]],
    *,
    policy: str = "sleeve_allocation",
    regime_map: pd.DataFrame | None = None,
    strategy_router: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not approval_gate or approval_gate.get("status") != "APPROVED_FOR_SEPARATE_PORTFOLIO_TRIAL_ONLY":
        return {
            "trial_id": draft.get("trial_id", "UNKNOWN"),
            "draft_id": draft.get("draft_id", "UNKNOWN"),
            "status": "BLOCKED_APPROVAL_GATE_MISSING",
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "reason": "A portfolio pre-registration approval gate is required before a separate dry-run.",
        }
    selected_ids = [str(component.get("component_id")) for component in draft.get("selected_components", [])]
    selected = {component_id for component_id in selected_ids if component_id}
    trial_components = [component for component in components if str(component.get("component_id")) in selected]
    if draft.get("candidate_type") == "dynamic_regime_switching":
        switching = build_regime_switching_portfolio_diagnostic(
            trial_components,
            regime_map if isinstance(regime_map, pd.DataFrame) else pd.DataFrame(),
            strategy_router if isinstance(strategy_router, dict) else {},
        )
        summary = dict(switching.get("summary", {}))
        blockers = ["dynamic_underperformed_static_proxy"] if float(summary.get("dynamic_vs_static_delta", 0.0) or 0.0) < 0 else []
        blockers.append("external_data_contract_gate")
        return {
            "trial_id": draft["trial_id"].replace("PORTFOLIO-PREREG-", "PORTFOLIO-TRIAL-"),
            "draft_id": draft["draft_id"],
            "candidate_type": "dynamic_regime_switching",
            "status": "DYNAMIC_REGIME_SWITCHING_TRIAL_DRY_RUN_COMPLETE",
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "trial_lineage": {
                "draft_id": draft["draft_id"],
                "approval_gate_id": approval_gate["approval_gate_id"],
                "selected_component_ids": selected_ids,
                "source_trial_id": draft["trial_id"],
            },
            "regime_switching_contract": draft.get("regime_switching_contract", {}),
            "regime_switching_diagnostic": switching,
            "final_decision": {
                "decision": "DYNAMIC_REGIME_SWITCHING_DIAGNOSTIC_ONLY",
                "trial_status": "DYNAMIC_REGIME_SWITCHING_TRIAL_DRY_RUN_COMPLETE",
                "blockers": blockers,
                "promotion_allowed": False,
                "paper_trading_allowed": False,
                "live_trading_allowed": False,
                "provider_query_performed": False,
                "market_data_download_performed": False,
                "portfolio_backtest_performed": False,
            },
            "required_next_step": "Archive if dynamic remains weaker than static; otherwise require a new external-data/PIT gate before any stronger claim.",
        }
    diagnostic = run_portfolio_diagnostic(trial_components, policy=policy)
    return {
        "trial_id": draft["trial_id"].replace("PORTFOLIO-PREREG-", "PORTFOLIO-TRIAL-"),
        "draft_id": draft["draft_id"],
        "status": "SEPARATE_PORTFOLIO_TRIAL_DRY_RUN_COMPLETE",
        "promotion_allowed": False,
        "paper_trading_allowed": False,
        "live_trading_allowed": False,
        "provider_query_performed": False,
        "market_data_download_performed": False,
        "trial_lineage": {
            "draft_id": draft["draft_id"],
            "approval_gate_id": approval_gate["approval_gate_id"],
            "selected_component_ids": selected_ids,
            "source_trial_id": draft["trial_id"],
        },
        "portfolio_diagnostic": diagnostic,
        "final_decision": {
            **diagnostic["final_decision"],
            "trial_status": "SEPARATE_PORTFOLIO_TRIAL_DRY_RUN_COMPLETE",
            "promotion_allowed": False,
        },
        "required_next_step": "Archive if blockers remain; otherwise require a new external-data/PIT gate before any stronger claim.",
    }


def persist_separate_portfolio_trial_dry_run(trial: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_TRIAL_OUTPUT_DIR / str(trial.get("draft_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    trial_report_path = output_dir / "portfolio_trial_dry_run.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "portfolio_trial_report.md"
    trial_report_path.write_text(json.dumps(_json_safe(trial), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(trial.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    markdown_lines = [
        f"# Separate Portfolio Trial Dry-Run: {trial.get('trial_id', 'UNKNOWN')}",
        "",
        f"- status: `{trial.get('status')}`",
        f"- candidate_type: `{trial.get('candidate_type', 'static_portfolio')}`",
        f"- decision: `{trial.get('final_decision', {}).get('decision', 'UNKNOWN')}`",
        f"- promotion_allowed: `{str(trial.get('promotion_allowed', False)).lower()}`",
        f"- blockers: `{', '.join(trial.get('final_decision', {}).get('blockers', []))}`",
        "",
        "This artifact is a dry-run only. It does not authorize paper trading, live trading, provider queries, or promotion.",
    ]
    if trial.get("candidate_type") == "dynamic_regime_switching":
        summary = trial.get("regime_switching_diagnostic", {}).get("summary", {})
        markdown_lines.extend(
            [
                "",
                "## Dynamic Regime-Switching Diagnostic",
                "",
                f"- dynamic_total_net_return: `{summary.get('dynamic_total_net_return', 0.0)}`",
                f"- static_total_net_return: `{summary.get('static_total_net_return', 0.0)}`",
                f"- dynamic_vs_static_delta: `{summary.get('dynamic_vs_static_delta', 0.0)}`",
                f"- dynamic_max_drawdown: `{summary.get('dynamic_max_drawdown', 0.0)}`",
            ]
        )
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "trial_report_path": str(trial_report_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def build_portfolio_frozen_recipe_trial(
    separate_trial: dict[str, Any],
    approval_gate: dict[str, Any] | None,
    components: list[dict[str, Any]],
    *,
    policy: str = "equal_weight",
    max_component_weight: float = 0.40,
) -> dict[str, Any]:
    """Validate a searched portfolio as a frozen recipe, with no new search or weight tuning."""

    if separate_trial.get("status") != "SEPARATE_PORTFOLIO_TRIAL_DRY_RUN_COMPLETE":
        return {
            "trial_id": "PORTFOLIO-FROZEN-UNKNOWN",
            "status": "BLOCKED_SOURCE_TRIAL_MISSING",
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "reason": "A completed separate portfolio dry-run is required before freezing the recipe.",
        }
    if not approval_gate or approval_gate.get("status") != "APPROVED_FOR_SEPARATE_PORTFOLIO_TRIAL_ONLY":
        return {
            "trial_id": separate_trial.get("trial_id", "PORTFOLIO-FROZEN-UNKNOWN"),
            "status": "BLOCKED_APPROVAL_GATE_MISSING",
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "reason": "The same approval gate lineage is required before the frozen recipe validation.",
        }

    selected_ids = [str(component_id) for component_id in separate_trial.get("trial_lineage", {}).get("selected_component_ids", [])]
    selected = {component_id for component_id in selected_ids if component_id}
    frozen_components = [component for component in components if str(component.get("component_id")) in selected]
    diagnostic = run_portfolio_diagnostic(
        frozen_components,
        policy=policy,
        max_component_weight=max_component_weight,
        max_rejected_weight=max_component_weight,
        max_convex_weight=max_component_weight,
    )
    equity_curve = list(diagnostic.get("equity_curve", []))
    midpoint = len(equity_curve) // 2
    train_curve = equity_curve[:midpoint]
    validation_curve = equity_curve[midpoint:]
    train_net = sum(float(row.get("portfolio_return", 0.0) or 0.0) for row in train_curve)
    validation_net = sum(float(row.get("portfolio_return", 0.0) or 0.0) for row in validation_curve)
    validation_drawdown = min((float(row.get("drawdown", 0.0) or 0.0) for row in validation_curve), default=0.0)
    validation_positive_rate = (
        sum(1 for row in validation_curve if float(row.get("portfolio_return", 0.0) or 0.0) > 0) / len(validation_curve)
        if validation_curve
        else 0.0
    )
    source_blockers = list(diagnostic.get("final_decision", {}).get("blockers", []))
    blockers = list(dict.fromkeys(source_blockers))
    if validation_net <= 0:
        blockers.append("validation_split_gate")
    if not validation_curve:
        blockers.append("validation_sample_gate")
    decision = "PORTFOLIO_FROZEN_RECIPE_DIAGNOSTIC_ONLY" if blockers else "PORTFOLIO_FROZEN_RECIPE_RESEARCH_CANDIDATE_ONLY"
    signature_payload = {
        "source_trial_id": separate_trial.get("trial_id"),
        "selected_component_ids": selected_ids,
        "policy": policy,
        "max_component_weight": max_component_weight,
    }
    frozen_id = hashlib.sha256(json.dumps(signature_payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return {
        "trial_id": f"PORTFOLIO-FROZEN-RECIPE-{frozen_id.upper()}",
        "frozen_recipe_id": frozen_id,
        "status": "PORTFOLIO_FROZEN_RECIPE_VALIDATION_COMPLETE",
        "promotion_allowed": False,
        "paper_trading_allowed": False,
        "live_trading_allowed": False,
        "provider_query_performed": False,
        "market_data_download_performed": False,
        "weight_contract": {
            "policy": policy,
            "max_component_weight": max_component_weight,
            "optimization_allowed": False,
            "search_allowed": False,
            "reason": "The recipe is frozen before validation; no Sharpe, CAGR, or hindsight weight optimization is allowed.",
        },
        "trial_lineage": {
            "source_trial_id": separate_trial["trial_id"],
            "source_draft_id": separate_trial.get("draft_id", ""),
            "approval_gate_id": approval_gate["approval_gate_id"],
            "selected_component_ids": selected_ids,
        },
        "validation_split": {
            "method": "chronological_half_split",
            "train_period_count": len(train_curve),
            "validation_period_count": len(validation_curve),
            "train_net_return": round(float(train_net), 8),
            "validation_net_return": round(float(validation_net), 8),
            "validation_max_drawdown": round(float(validation_drawdown), 8),
            "validation_positive_period_rate": round(float(validation_positive_rate), 8),
        },
        "portfolio_diagnostic": diagnostic,
        "final_decision": {
            "decision": decision,
            "blockers": blockers,
            "net_return_sum": diagnostic.get("summary", {}).get("total_net_return", 0.0),
            "validation_net_return": round(float(validation_net), 8),
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "portfolio_backtest_performed": False,
            "runner_mode": "frozen_recipe_local_validation",
        },
        "required_next_step": "If still interesting, convert the recipe into a real external-data/PIT backtest gate; this dry-run cannot promote.",
    }


def persist_portfolio_frozen_recipe_trial(trial: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_FROZEN_RECIPE_OUTPUT_DIR / str(trial.get("frozen_recipe_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    trial_report_path = output_dir / "portfolio_frozen_recipe_trial.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "portfolio_frozen_recipe_report.md"
    trial_report_path.write_text(json.dumps(_json_safe(trial), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(trial.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    split = trial.get("validation_split", {})
    markdown_lines = [
        f"# Frozen Portfolio Recipe Trial: {trial.get('trial_id', 'UNKNOWN')}",
        "",
        f"- status: `{trial.get('status')}`",
        f"- decision: `{trial.get('final_decision', {}).get('decision', 'UNKNOWN')}`",
        f"- promotion_allowed: `{str(trial.get('promotion_allowed', False)).lower()}`",
        f"- train_net_return: `{split.get('train_net_return', 0.0)}`",
        f"- validation_net_return: `{split.get('validation_net_return', 0.0)}`",
        f"- blockers: `{', '.join(trial.get('final_decision', {}).get('blockers', []))}`",
        "",
        "Weights are frozen before validation. This artifact is still diagnostic-only and does not authorize paper trading, live trading, provider queries, or promotion.",
    ]
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "trial_report_path": str(trial_report_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def build_portfolio_external_data_backtest_gate(frozen_trial: dict[str, Any]) -> dict[str, Any]:
    """Create the hard gate that must pass before a frozen recipe can become a real backtest."""

    frozen_id = str(frozen_trial.get("frozen_recipe_id", "unknown"))
    required = [
        "survivorship_free_universe",
        "point_in_time_membership",
        "delisted_symbol_prices",
        "listing_and_delisting_dates",
        "split_dividend_adjusted_ohlcv",
        "component_specific_data_resolution",
        "provider_entitlement_manifest",
        "raw_payload_retention_policy",
        "benchmark_panel",
    ]
    component_templates = sorted(
        {
            str(component.get("template", "UNKNOWN"))
            for component in frozen_trial.get("portfolio_diagnostic", {}).get("components", [])
        }
    )
    provider_candidates = [
        {
            "provider": "CRSP/WRDS",
            "status": "preferred_but_currently_unavailable",
            "covers": ["survivorship_free_universe", "delisted_symbol_prices", "corporate_actions", "PIT membership"],
            "blocker": "access_not_confirmed",
        },
        {
            "provider": "Norgate Data",
            "status": "candidate_requires_subscription",
            "covers": ["delisted_symbol_prices", "listing_dates", "adjusted_daily_prices"],
            "blocker": "subscription_and_license_not_confirmed",
        },
        {
            "provider": "Sharadar/Nasdaq Data Link",
            "status": "candidate_requires_entitlement_probe",
            "covers": ["fundamentals", "daily_prices", "corporate_actions"],
            "blocker": "PIT_membership_and_delisted_coverage_not_verified",
        },
        {
            "provider": "Polygon/AlphaVantage/Yahoo free tiers",
            "status": "rejected_for_promotion",
            "covers": ["active_symbols_or_partial_prices"],
            "blocker": "active_only_or_missing_PIT_delisted_metadata",
        },
    ]
    blockers = ["external_data_contract_gate"]
    if "factory_generated_scope_gate" in frozen_trial.get("final_decision", {}).get("blockers", []):
        blockers.append("factory_generated_scope_gate")
    return {
        "gate_id": f"PORTFOLIO-TRUE-BACKTEST-DATA-GATE-{frozen_id.upper()}",
        "frozen_recipe_id": frozen_id,
        "source_trial_id": frozen_trial.get("trial_id", "UNKNOWN"),
        "status": "BLOCKED_EXTERNAL_DATA_CONTRACT_REQUIRED",
        "promotion_allowed": False,
        "paper_trading_allowed": False,
        "live_trading_allowed": False,
        "provider_query_allowed": False,
        "market_data_download_allowed": False,
        "backtest_allowed": False,
        "provider_query_performed": False,
        "market_data_download_performed": False,
        "required_before_backtest": required,
        "component_templates": component_templates,
        "provider_candidates": provider_candidates,
        "minimum_backtest_contract": {
            "universe": "survivorship-free and point-in-time",
            "prices": "adjusted OHLCV with delisted symbols retained",
            "time_split": "frozen train/validation/test chronology; no recipe search on test",
            "benchmarks": ["SPY", "IWM", "equal-weight universe benchmark"],
            "costs": "component costs retained or increased; no cost relaxation",
            "promotion": "still forbidden until a separate final decision passes all gates",
        },
        "next_allowed_action": "obtain_or_probe_admissible_data_source_before_backtest",
        "final_decision": {
            "decision": "PORTFOLIO_TRUE_BACKTEST_BLOCKED_DATA_GATE",
            "blockers": blockers,
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_allowed": False,
            "market_data_download_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "portfolio_backtest_performed": False,
            "runner_mode": "external_data_backtest_gate_only",
        },
    }


def persist_portfolio_external_data_backtest_gate(gate: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_EXTERNAL_DATA_GATE_OUTPUT_DIR / str(gate.get("frozen_recipe_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    gate_path = output_dir / "portfolio_external_data_backtest_gate.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "portfolio_external_data_backtest_gate.md"
    gate_path.write_text(json.dumps(_json_safe(gate), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(gate.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    markdown_lines = [
        f"# Portfolio True Backtest Data Gate: {gate.get('gate_id', 'UNKNOWN')}",
        "",
        f"- status: `{gate.get('status')}`",
        f"- decision: `{gate.get('final_decision', {}).get('decision', 'UNKNOWN')}`",
        "- provider_query_allowed: `false`",
        "- market_data_download_allowed: `false`",
        "- backtest_allowed: `false`",
        "",
        "## Required Before Backtest",
        "",
        *[f"- `{item}`" for item in gate.get("required_before_backtest", [])],
        "",
        "## Provider Candidates",
        "",
    ]
    for candidate in gate.get("provider_candidates", []):
        markdown_lines.append(f"- **{candidate['provider']}**: `{candidate['status']}` - blocker `{candidate['blocker']}`")
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "gate_path": str(gate_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def build_portfolio_manual_composite_trial(frozen_trial: dict[str, Any]) -> dict[str, Any]:
    """Convert the searched recipe into a human-readable hypothesis without granting promotion rights."""

    frozen_id = str(frozen_trial.get("frozen_recipe_id", "unknown"))
    validation = frozen_trial.get("validation_split", {})
    templates = [
        str(component.get("template", "UNKNOWN"))
        for component in frozen_trial.get("portfolio_diagnostic", {}).get("components", [])
    ]
    seen_templates: set[str] = set()
    ordered_templates = []
    for template in templates:
        if template not in seen_templates:
            ordered_templates.append(template)
            seen_templates.add(template)
    if not ordered_templates:
        ordered_templates = ["Mean Reversion", "Momentum", "Dollar-Bar Microstructure"]
    sleeve_rules = {
        "Mean Reversion": (
            "Mean-reversion sleeve",
            "Buy diversified dislocations after confirmation; do not average down into unresolved continuation.",
            "False reversion and cost drag.",
        ),
        "Momentum": (
            "Momentum sleeve",
            "Hold diversified continuation candidates only through the frozen multi-day horizon.",
            "Outlier dependency and regime decay.",
        ),
        "Dollar-Bar Microstructure": (
            "Dollar-bar microstructure sleeve",
            "Use traded-dollar sampling as a stabilizer, not as standalone promotion evidence.",
            "Cleaner sampling without tradable direction.",
        ),
        "9:30 AM ORB": (
            "Opening-range sleeve",
            "Use the 09:30 opening range as a bounded intraday timing sleeve, with no-entry cutoffs and fixed exits.",
            "False breakout clustering and session anchoring error.",
        ),
    }
    sleeve_weight = 1.0 / len(ordered_templates)
    sleeves = []
    for template in ordered_templates:
        name, rule, failure_mode = sleeve_rules.get(
            template,
            (
                f"{template} sleeve",
                "Keep the component rule frozen and treat it as one bounded sleeve inside the composite.",
                "Unspecified component fragility.",
            ),
        )
        sleeves.append(
            {
                "name": name,
                "template": template,
                "weight": sleeve_weight,
                "rule": rule,
                "failure_mode": failure_mode,
            }
        )
    manual_manifest = {
        "strategy_name": "Multi-Horizon Reversion Momentum Basket",
        "trial_id": f"PORTFOLIO-MANUAL-COMPOSITE-001-{frozen_id.upper()}",
        "human_authored": True,
        "source_factory_recipe_id": frozen_id,
        "source_trial_id": frozen_trial.get("trial_id", "UNKNOWN"),
        "hypothesis": (
            "A fixed-weight basket combining reversion, continuation, and dollar-sampled microstructure may be more robust "
            "than a single setup, but only if it survives a survivorship-free/PIT data gate."
        ),
        "sleeves": sleeves,
        "weight_policy": {
            "policy": "equal_weight",
            "optimization_allowed": False,
            "max_component_weight": 0.40,
            "reason": "Weights are semantic and frozen; they are not fitted to historical Sharpe or net return.",
        },
        "falsification_criteria": [
            "Archive if external-data/PIT gate cannot be satisfied.",
            "Archive if validation net turns negative under the true data source.",
            "Archive if one sleeve contributes more than 40% of positive contribution under true data.",
            "Archive if ex-best-sleeve net return is non-positive under true data.",
            "Archive if benchmark-relative return is not positive after costs.",
        ],
        "required_data": [
            "survivorship_free_universe",
            "point_in_time_membership",
            "delisted_symbol_prices",
            "adjusted_ohlcv",
            "benchmark_panel",
        ],
    }
    return {
        "trial_id": manual_manifest["trial_id"],
        "manual_composite_id": f"manual-{frozen_id}",
        "status": "PORTFOLIO_MANUAL_COMPOSITE_DRY_RUN_COMPLETE",
        "promotion_allowed": False,
        "paper_trading_allowed": False,
        "live_trading_allowed": False,
        "provider_query_performed": False,
        "market_data_download_performed": False,
        "manual_manifest": manual_manifest,
        "inherited_validation": {
            "train_net_return": validation.get("train_net_return", 0.0),
            "validation_net_return": validation.get("validation_net_return", 0.0),
            "validation_max_drawdown": validation.get("validation_max_drawdown", 0.0),
            "source": "frozen_recipe_proxy_validation_only",
            "interpretation": "Descriptive only; not promotion evidence.",
        },
        "final_decision": {
            "decision": "PORTFOLIO_MANUAL_COMPOSITE_DATA_GATE_ONLY",
            "blockers": ["external_data_contract_gate"],
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_allowed": False,
            "market_data_download_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "portfolio_backtest_performed": False,
            "runner_mode": "manual_composite_manifest_only",
        },
        "required_next_step": "Create or satisfy the external-data/PIT gate before any true backtest.",
    }


def persist_portfolio_manual_composite_trial(trial: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_MANUAL_COMPOSITE_OUTPUT_DIR / str(trial.get("manual_composite_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "manual_composite_manifest.json"
    trial_report_path = output_dir / "manual_composite_trial.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "manual_composite_report.md"
    manifest = trial.get("manual_manifest", {})
    manifest_path.write_text(json.dumps(_json_safe(manifest), indent=2, sort_keys=True), encoding="utf-8")
    trial_report_path.write_text(json.dumps(_json_safe(trial), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(trial.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    markdown_lines = [
        f"# {manifest.get('strategy_name', 'Manual Composite Strategy')}",
        "",
        f"- trial_id: `{trial.get('trial_id', 'UNKNOWN')}`",
        f"- status: `{trial.get('status')}`",
        f"- decision: `{trial.get('final_decision', {}).get('decision', 'UNKNOWN')}`",
        f"- promotion_allowed: `{str(trial.get('promotion_allowed', False)).lower()}`",
        "",
        "## Hypothesis",
        "",
        str(manifest.get("hypothesis", "")),
        "",
        "## Sleeves",
        "",
    ]
    for sleeve in manifest.get("sleeves", []):
        markdown_lines.append(f"- **{sleeve['name']}** ({sleeve['template']}): weight `{sleeve['weight']:.4f}` - {sleeve['rule']}")
    markdown_lines.extend(
        [
            "",
            "## Falsification Criteria",
            "",
            *[f"- {criterion}" for criterion in manifest.get("falsification_criteria", [])],
            "",
            "This manifest removes the factory-search label by rewriting the idea as a human hypothesis, but it still cannot promote without a true external-data/PIT gate.",
        ]
    )
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "manifest_path": str(manifest_path),
        "trial_report_path": str(trial_report_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def build_portfolio_candidate_comparison(candidate_001: dict[str, Any], candidate_002: dict[str, Any]) -> dict[str, Any]:
    """Compare two saved candidate recipes without allowing iterative search to become evidence."""

    def _float(row: dict[str, Any], key: str) -> float:
        return float(row.get(key, 0.0) or 0.0)

    drawdown_improvement = _float(candidate_002, "max_drawdown") - _float(candidate_001, "max_drawdown")
    validation_delta = _float(candidate_002, "validation_net_return") - _float(candidate_001, "validation_net_return")
    total_delta = _float(candidate_002, "total_net_return") - _float(candidate_001, "total_net_return")
    component_delta = int(candidate_002.get("component_count", 0) or 0) - int(candidate_001.get("component_count", 0) or 0)
    winner = str(candidate_002.get("candidate_id", "PORTFOLIO-CANDIDATE-002")) if (
        drawdown_improvement > 0 and validation_delta > 0
    ) else str(candidate_001.get("candidate_id", "PORTFOLIO-CANDIDATE-001"))
    overlap = sorted(set(candidate_001.get("component_ids", [])) & set(candidate_002.get("component_ids", [])))
    union = sorted(set(candidate_001.get("component_ids", [])) | set(candidate_002.get("component_ids", [])))
    overlap_ratio = len(overlap) / len(union) if union else 0.0
    return {
        "comparison_id": "PORTFOLIO-CANDIDATE-COMPARISON-001",
        "status": "PORTFOLIO_CANDIDATE_COMPARISON_COMPLETE",
        "promotion_allowed": False,
        "paper_trading_allowed": False,
        "live_trading_allowed": False,
        "provider_query_performed": False,
        "market_data_download_performed": False,
        "candidate_001": candidate_001,
        "candidate_002": candidate_002,
        "deltas": {
            "component_count_delta": component_delta,
            "total_net_return_delta": round(float(total_delta), 8),
            "validation_net_return_delta": round(float(validation_delta), 8),
            "max_drawdown_improvement": round(float(drawdown_improvement), 8),
            "component_overlap_ratio": round(float(overlap_ratio), 8),
        },
        "winner_for_research_review": winner,
        "anti_overfit_disclosures": [
            "iterative_search_after_candidate_001",
            "same_sample_candidate_comparison",
            "diagnostic_only_not_model_selection_evidence",
            "requires_external_data_gate_before_true_backtest",
        ],
        "interpretation": (
            "Candidate 002 may be preferable for manual research review if it improves validation and drawdown, "
            "but because it was discovered after Candidate 001 on the same local/proxy search surface it cannot be promotion evidence."
        ),
        "final_decision": {
            "decision": "PORTFOLIO_CANDIDATE_COMPARISON_DIAGNOSTIC_ONLY",
            "blockers": ["iterative_search_after_candidate_001", "external_data_contract_gate"],
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "portfolio_backtest_performed": False,
            "runner_mode": "candidate_comparison_only",
        },
    }


def persist_portfolio_candidate_comparison(comparison: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_CANDIDATE_COMPARISON_OUTPUT_DIR / str(comparison.get("comparison_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    comparison_path = output_dir / "candidate_comparison.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "candidate_comparison_report.md"
    comparison_path.write_text(json.dumps(_json_safe(comparison), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(comparison.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    deltas = comparison.get("deltas", {})
    markdown_lines = [
        "# Portfolio Candidate Comparison",
        "",
        f"- status: `{comparison.get('status')}`",
        f"- review candidate: `{comparison.get('winner_for_research_review')}`",
        f"- promotion_allowed: `{str(comparison.get('promotion_allowed', False)).lower()}`",
        f"- validation delta: `{deltas.get('validation_net_return_delta', 0.0)}`",
        f"- drawdown improvement: `{deltas.get('max_drawdown_improvement', 0.0)}`",
        f"- overlap ratio: `{deltas.get('component_overlap_ratio', 0.0)}`",
        "",
        "## Anti-Overfit Disclosures",
        "",
        *[f"- `{flag}`" for flag in comparison.get("anti_overfit_disclosures", [])],
        "",
        str(comparison.get("interpretation", "")),
    ]
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "comparison_path": str(comparison_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def build_portfolio_candidate_primary_research_state(
    comparison: dict[str, Any],
    *,
    manual: dict[str, Any] | None = None,
    data_gate: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Freeze Candidate 002 as a research-review target without turning search into evidence."""

    selected_id = str(comparison.get("winner_for_research_review", "PORTFOLIO-CANDIDATE-002"))
    selected_key = "candidate_002" if selected_id == "PORTFOLIO-CANDIDATE-002" else "candidate_001"
    selected = dict(comparison.get(selected_key, {}))
    blockers = list(dict.fromkeys(["external_data_contract_gate", "iterative_search_after_candidate_001"]))
    manual_manifest = dict((manual or {}).get("manual_manifest", {}))
    data_gate_decision = dict((data_gate or {}).get("final_decision", {}))
    factory_scope_status = "removed_by_manual_manifest" if manual_manifest else "not_removed"
    if factory_scope_status != "removed_by_manual_manifest" and "factory_generated_scope_gate" not in blockers:
        blockers.append("factory_generated_scope_gate")
    return {
        "state_id": "PORTFOLIO-CANDIDATE-002-PRIMARY-RESEARCH-STATE",
        "status": "PORTFOLIO_CANDIDATE_002_SELECTED_FOR_DATA_GATE_REVIEW",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_candidate_id": selected_id,
        "selection_scope": "primary_research_review_only",
        "selection_reason": (
            "Candidate 002 is selected for manual data-gate review because it improved validation net "
            "and reduced drawdown versus Candidate 001, despite lower total local/proxy net return."
        ),
        "promotion_allowed": False,
        "paper_trading_allowed": False,
        "live_trading_allowed": False,
        "provider_query_allowed": False,
        "market_data_download_allowed": False,
        "portfolio_backtest_allowed": False,
        "selected_candidate": selected,
        "comparison_deltas": comparison.get("deltas", {}),
        "factory_scope_status": factory_scope_status,
        "manual_manifest": manual_manifest,
        "data_gate_decision": data_gate_decision,
        "remaining_blockers": blockers,
        "required_next_step": "Resolve the external PIT/survivorship-free data contract before any true portfolio backtest.",
        "anti_overfit_disclosures": [
            *list(comparison.get("anti_overfit_disclosures", [])),
            "selected_for_review_not_promotion",
            "same_sample_search_cannot_validate_alpha",
        ],
        "final_decision": {
            "decision": "PORTFOLIO_CANDIDATE_002_SELECTED_FOR_DATA_GATE_REVIEW",
            "blockers": blockers,
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "portfolio_backtest_performed": False,
            "runner_mode": "primary_research_selection_only",
        },
    }


def persist_portfolio_candidate_primary_research_state(state: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_PRIMARY_RESEARCH_OUTPUT_DIR / str(state.get("state_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    state_path = output_dir / "primary_research_state.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "primary_research_report.md"
    state_path.write_text(json.dumps(_json_safe(state), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(state.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    selected = state.get("selected_candidate", {})
    deltas = state.get("comparison_deltas", {})
    markdown_lines = [
        "# Portfolio Candidate 002 Primary Research State",
        "",
        f"- status: `{state.get('status')}`",
        f"- selected candidate: `{state.get('selected_candidate_id')}`",
        f"- component count: `{selected.get('component_count', 0)}`",
        f"- validation delta vs Candidate 001: `{deltas.get('validation_net_return_delta', 0.0)}`",
        f"- drawdown improvement vs Candidate 001: `{deltas.get('max_drawdown_improvement', 0.0)}`",
        f"- promotion allowed: `{str(state.get('promotion_allowed', False)).lower()}`",
        f"- provider query allowed: `{str(state.get('provider_query_allowed', False)).lower()}`",
        f"- portfolio backtest allowed: `{str(state.get('portfolio_backtest_allowed', False)).lower()}`",
        "",
        "## Remaining Blockers",
        "",
        *[f"- `{blocker}`" for blocker in state.get("remaining_blockers", [])],
        "",
        "## Interpretation",
        "",
        str(state.get("selection_reason", "")),
        "",
        str(state.get("required_next_step", "")),
    ]
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "state_path": str(state_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def load_portfolio_candidate_primary_research_state(*, root: Path = Path(".")) -> dict[str, Any] | None:
    base_dir = Path(root) / PORTFOLIO_PRIMARY_RESEARCH_OUTPUT_DIR
    if not base_dir.exists():
        return None
    candidates = sorted(base_dir.glob("*/primary_research_state.json"), key=lambda path: path.stat().st_mtime, reverse=True)
    if not candidates:
        return None
    return json.loads(candidates[0].read_text(encoding="utf-8"))


def build_portfolio_candidate_true_backtest_spec(primary_state: dict[str, Any]) -> dict[str, Any]:
    """Create the executable true-backtest contract without running a backtest."""

    selected = dict(primary_state.get("selected_candidate", {}))
    manifest = dict(primary_state.get("manual_manifest", {}))
    sleeves = list(manifest.get("sleeves", []))
    if not sleeves:
        sleeves = [
            {"template": template, "weight": 1.0 / max(1, len(selected.get("component_templates", [])))}
            for template in selected.get("component_templates", [])
        ]
    required_fields = [
        "survivorship_free_universe",
        "point_in_time_membership",
        "listing_and_delisting_dates",
        "delisted_symbol_prices",
        "split_dividend_adjusted_ohlcv",
        "tradability_and_liquidity_history",
        "benchmark_panel",
        "raw_payload_retention_manifest",
    ]
    component_rules = {
        "Momentum": "Generate continuation ranks only from point-in-time historical prices available before entry.",
        "Mean Reversion": "Generate dislocation/reclaim candidates from adjusted OHLCV without using future recovery labels.",
        "Catalyst": "Require a point-in-time event timestamp and a separate direction source before any event sleeve trade.",
        "Dollar-Bar Microstructure": "Use traded-dollar sampling only when the source data resolution supports reconstruction without survivorship leakage.",
    }
    return {
        "spec_id": "PORTFOLIO-CANDIDATE-002-TRUE-BACKTEST-SPEC",
        "status": "PORTFOLIO_CANDIDATE_002_TRUE_BACKTEST_SPEC_COMPLETE",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_candidate_id": primary_state.get("selected_candidate_id", "PORTFOLIO-CANDIDATE-002"),
        "strategy_name": manifest.get("strategy_name", "Multi-Horizon Reversion Momentum Catalyst Basket"),
        "scope": "true_backtest_contract_only",
        "proxy_return_reuse_allowed": False,
        "provider_query_allowed": False,
        "market_data_download_allowed": False,
        "portfolio_backtest_allowed": False,
        "portfolio_backtest_performed": False,
        "frozen_sleeves": sleeves,
        "component_rule_contract": [
            {
                "template": sleeve.get("template", "UNKNOWN"),
                "weight": sleeve.get("weight", 0.0),
                "rule": component_rules.get(str(sleeve.get("template", "")), "Keep the sleeve rule frozen and preregistered before execution."),
            }
            for sleeve in sleeves
        ],
        "data_contract": {
            "required_fields": required_fields,
            "forbidden_sources": ["active_only_symbol_lists", "survivor_only_price_panels", "workbench_proxy_trade_lists"],
            "admissible_source_classes": ["CRSP_WRDS", "Norgate_Data", "licensed_survivorship_free_provider"],
            "minimum_history": "At least one complete train/validation/test chronology with delisted symbols retained.",
            "raw_payload_policy": "Retain provider manifest, query bounds, and immutable raw payload hashes before deriving trades.",
        },
        "benchmark_contract": {
            "benchmarks": ["SPY", "IWM", "equal_weight_admissible_universe"],
            "required_metrics": ["total_return", "cagr", "max_drawdown", "time_underwater", "benchmark_relative_return", "ex_best_sleeve_return"],
        },
        "execution_contract": {
            "weights": "Frozen semantic sleeve weights; no Sharpe/return optimization on historical outcomes.",
            "chronology": "Train/validation/test split must be fixed before trade generation.",
            "costs": "Use declared component costs or stricter costs; no post-hoc cost relaxation.",
            "promotion": "Promotion remains forbidden until a separate final decision passes after true-data validation.",
        },
        "anti_overfit_controls": [
            "no_proxy_return_reuse",
            "no_same_sample_model_selection",
            "no_parameter_sweep_after_candidate_selection",
            "benchmark_relative_requirement",
            "ex_best_sleeve_survival_required",
        ],
        "final_decision": {
            "decision": "PORTFOLIO_CANDIDATE_002_TRUE_BACKTEST_SPEC_ONLY",
            "blockers": ["data_bundle_missing", "external_data_contract_gate"],
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_allowed": False,
            "market_data_download_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "portfolio_backtest_performed": False,
            "runner_mode": "true_backtest_spec_only",
        },
    }


def build_portfolio_candidate_true_backtest_harness(
    spec: dict[str, Any],
    *,
    data_bundle_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate whether the true-backtest harness may run; never consumes proxy P&L."""

    data_bundle_manifest = data_bundle_manifest or {}
    required = list(spec.get("data_contract", {}).get("required_fields", []))
    covered = set(data_bundle_manifest.get("covered_fields", []))
    missing = [field for field in required if field not in covered]
    proxy_return_reuse_detected = bool(data_bundle_manifest.get("uses_workbench_proxy_trade_lists", False))
    blockers = []
    if missing:
        blockers.append("data_bundle_missing")
    if proxy_return_reuse_detected:
        blockers.append("proxy_return_reuse_blocker")
    if not data_bundle_manifest.get("provider_entitlement_verified", False):
        blockers.append("provider_entitlement_unverified")
    status = "READY_FOR_TRUE_BACKTEST_RUN" if not blockers else "BLOCKED_TRUE_BACKTEST_DATA_BUNDLE_REQUIRED"
    return {
        "harness_id": f"{spec.get('spec_id', 'PORTFOLIO-CANDIDATE-002')}-HARNESS",
        "status": status,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "spec_id": spec.get("spec_id", "UNKNOWN"),
        "selected_candidate_id": spec.get("selected_candidate_id", "UNKNOWN"),
        "provider_query_performed": False,
        "market_data_download_performed": False,
        "portfolio_backtest_performed": False,
        "proxy_return_reuse_detected": proxy_return_reuse_detected,
        "missing_data_contract_fields": missing,
        "execution_plan": [
            {"step": "load_admissible_data_bundle", "allowed_now": not missing, "description": "Load only a PIT/survivorship-free bundle with raw payload manifest."},
            {"step": "derive_trades_from_raw_data", "allowed_now": not blockers, "description": "Regenerate sleeve trades from frozen rules; never load Workbench proxy trade lists."},
            {"step": "apply_costs_and_benchmarks", "allowed_now": not blockers, "description": "Apply fixed costs and compare against SPY, IWM, and equal-weight admissible universe."},
            {"step": "run_robustness_gates", "allowed_now": not blockers, "description": "Check drawdown, concentration, ex-best-sleeve, benchmark-relative return, and time underwater."},
        ],
        "final_decision": {
            "decision": "PORTFOLIO_TRUE_BACKTEST_HARNESS_READY" if not blockers else "PORTFOLIO_TRUE_BACKTEST_HARNESS_BLOCKED",
            "blockers": blockers,
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "portfolio_backtest_performed": False,
            "runner_mode": "true_backtest_harness_gate",
        },
    }


def build_portfolio_mock_admissible_data_bundle(spec: dict[str, Any]) -> dict[str, Any]:
    """Create a synthetic manifest that exercises plumbing but cannot support financial claims."""

    required = list(spec.get("data_contract", {}).get("required_fields", []))
    return {
        "bundle_id": "PORTFOLIO-CANDIDATE-002-MOCK-ADMISSIBLE-BUNDLE",
        "status": "MOCK_ADMISSIBLE_DATA_BUNDLE_FOR_PLUMBING_ONLY",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "spec_id": spec.get("spec_id", "PORTFOLIO-CANDIDATE-002-TRUE-BACKTEST-SPEC"),
        "provider": "synthetic_mock_bundle",
        "provider_entitlement_verified": True,
        "is_synthetic": True,
        "real_market_data": False,
        "real_financial_claim_allowed": False,
        "covered_fields": required,
        "uses_workbench_proxy_trade_lists": False,
        "raw_payload_manifest": {
            "retained": True,
            "hash_policy": "synthetic_hashes_only",
            "provider_query_performed": False,
            "market_data_download_performed": False,
        },
        "tables": {
            "universe_membership": "mock/universe_membership.parquet",
            "prices_adjusted": "mock/prices_adjusted.parquet",
            "delisted_prices": "mock/delisted_prices.parquet",
            "benchmarks": "mock/benchmarks.parquet",
            "liquidity_history": "mock/liquidity_history.parquet",
        },
        "interpretation": "This bundle only proves the harness wiring. It is not evidence of alpha or tradability.",
    }


def build_portfolio_manual_partial_data_bundle(spec: dict[str, Any]) -> dict[str, Any]:
    """Describe the no-capital fallback data bundle available from local/manual sources."""

    covered = [
        "split_dividend_adjusted_ohlcv",
        "benchmark_panel",
        "tradability_and_liquidity_history",
        "raw_payload_retention_manifest",
    ]
    missing_by_design = [
        field
        for field in spec.get("data_contract", {}).get("required_fields", [])
        if field not in covered
    ]
    return {
        "bundle_id": "PORTFOLIO-CANDIDATE-002-MANUAL-PARTIAL-BUNDLE",
        "status": "MANUAL_PARTIAL_DATA_BUNDLE_EXPLORATORY_ONLY",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "spec_id": spec.get("spec_id", "PORTFOLIO-CANDIDATE-002-TRUE-BACKTEST-SPEC"),
        "provider": "manual_partial_local_assembly",
        "provider_entitlement_verified": False,
        "is_synthetic": False,
        "is_partial": True,
        "exploratory_only": True,
        "real_market_data": True,
        "real_financial_claim_allowed": False,
        "covered_fields": covered,
        "missing_fields_declared_upfront": missing_by_design,
        "uses_workbench_proxy_trade_lists": False,
        "allowed_uses": [
            "schema_plumbing",
            "runner_integration",
            "benchmark_adapter_dry_run",
            "manual_data_gap_report",
        ],
        "forbidden_uses": [
            "promotion",
            "paper_trading",
            "live_trading",
            "alpha_claim",
            "survivorship_free_backtest",
        ],
        "raw_payload_manifest": {
            "retained": True,
            "hash_policy": "manual_file_hashes_when_files_exist",
            "provider_query_performed": False,
            "market_data_download_performed": False,
        },
        "tables": {
            "prices_adjusted": "manual_partial/prices_adjusted.csv",
            "benchmarks": "manual_partial/benchmarks.csv",
            "liquidity_history": "manual_partial/liquidity_history.csv",
        },
        "interpretation": (
            "This no-capital path can test the runner interface and expose data gaps, "
            "but it cannot satisfy PIT membership or delisted-symbol requirements."
        ),
    }


def validate_portfolio_admissible_data_bundle(spec: dict[str, Any], bundle: dict[str, Any]) -> dict[str, Any]:
    required = list(spec.get("data_contract", {}).get("required_fields", []))
    covered = set(bundle.get("covered_fields", []))
    missing = [field for field in required if field not in covered]
    proxy_reuse = bool(bundle.get("uses_workbench_proxy_trade_lists", False))
    blockers = []
    if missing:
        blockers.append("data_bundle_missing")
    if proxy_reuse:
        blockers.append("proxy_return_reuse_blocker")
    if not bundle.get("provider_entitlement_verified", False):
        blockers.append("provider_entitlement_unverified")
    status = "ADMISSIBLE_DATA_BUNDLE_VALID" if not blockers else "ADMISSIBLE_DATA_BUNDLE_BLOCKED"
    return {
        "validation_id": f"{bundle.get('bundle_id', 'UNKNOWN')}-VALIDATION",
        "status": status,
        "spec_id": spec.get("spec_id", "UNKNOWN"),
        "bundle_id": bundle.get("bundle_id", "UNKNOWN"),
        "missing_fields": missing,
        "blockers": blockers,
        "proxy_return_reuse_detected": proxy_reuse,
        "provider_entitlement_verified": bool(bundle.get("provider_entitlement_verified", False)),
        "real_financial_claim_allowed": bool(bundle.get("real_market_data", False)) and not bool(bundle.get("is_synthetic", True)) and not blockers,
    }


def run_portfolio_candidate_true_backtest_skeleton(
    spec: dict[str, Any],
    harness: dict[str, Any],
    bundle: dict[str, Any],
) -> dict[str, Any]:
    """Exercise the true-backtest runner boundary without generating trades or performance."""

    validation = validate_portfolio_admissible_data_bundle(spec, bundle)
    ready = harness.get("status") == "READY_FOR_TRUE_BACKTEST_RUN" and validation.get("status") == "ADMISSIBLE_DATA_BUNDLE_VALID"
    real_claim_allowed = bool(validation.get("real_financial_claim_allowed", False))
    status = "READY_FOR_REAL_DATA_RUN" if ready and real_claim_allowed else "NO_REAL_DATA_NO_CLAIM"
    return {
        "runner_id": "PORTFOLIO-CANDIDATE-002-TRUE-BACKTEST-SKELETON",
        "status": status,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "spec_id": spec.get("spec_id", "UNKNOWN"),
        "harness_id": harness.get("harness_id", "UNKNOWN"),
        "bundle_id": bundle.get("bundle_id", "UNKNOWN"),
        "bundle_validation": validation,
        "portfolio_backtest_performed": False,
        "trade_generation_performed": False,
        "financial_performance_claimed": False,
        "provider_query_performed": False,
        "market_data_download_performed": False,
        "next_real_runner_step": "Implement trade derivation only after a non-synthetic admissible data bundle is attached.",
        "final_decision": {
            "decision": "PORTFOLIO_TRUE_BACKTEST_SKELETON_COMPLETE_NO_CLAIM",
            "blockers": [] if ready else list(validation.get("blockers", [])),
            "promotion_allowed": False,
            "paper_trading_allowed": False,
            "live_trading_allowed": False,
            "provider_query_performed": False,
            "market_data_download_performed": False,
            "portfolio_backtest_performed": False,
            "financial_performance_claimed": False,
            "runner_mode": "true_backtest_runner_skeleton_no_claim",
        },
    }


def persist_portfolio_mock_admissible_data_bundle(
    bundle: dict[str, Any],
    skeleton: dict[str, Any],
    *,
    root: Path = Path("."),
) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_MOCK_ADMISSIBLE_BUNDLE_OUTPUT_DIR / str(bundle.get("bundle_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = output_dir / "admissible_data_bundle_manifest.json"
    runner_path = output_dir / "true_backtest_runner_skeleton.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "mock_bundle_report.md"
    bundle_path.write_text(json.dumps(_json_safe(bundle), indent=2, sort_keys=True), encoding="utf-8")
    runner_path.write_text(json.dumps(_json_safe(skeleton), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(skeleton.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    markdown_lines = [
        "# Mock Admissible Data Bundle",
        "",
        f"- bundle_id: `{bundle.get('bundle_id')}`",
        f"- status: `{bundle.get('status')}`",
        f"- runner status: `{skeleton.get('status')}`",
        "- real financial claim allowed: `false`",
        "- portfolio backtest performed: `false`",
        "",
        "## Covered Fields",
        "",
        *[f"- `{field}`" for field in bundle.get("covered_fields", [])],
        "",
        "This artifact validates plumbing only. It cannot be used as evidence of alpha.",
    ]
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "bundle_path": str(bundle_path),
        "runner_path": str(runner_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def persist_portfolio_manual_partial_data_bundle(
    bundle: dict[str, Any],
    skeleton: dict[str, Any],
    *,
    root: Path = Path("."),
) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_MANUAL_PARTIAL_BUNDLE_OUTPUT_DIR / str(bundle.get("bundle_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = output_dir / "manual_partial_data_bundle_manifest.json"
    runner_path = output_dir / "manual_partial_runner_skeleton.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "manual_partial_bundle_report.md"
    bundle_path.write_text(json.dumps(_json_safe(bundle), indent=2, sort_keys=True), encoding="utf-8")
    runner_path.write_text(json.dumps(_json_safe(skeleton), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(skeleton.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    markdown_lines = [
        "# Manual Partial Data Bundle",
        "",
        f"- bundle_id: `{bundle.get('bundle_id')}`",
        f"- status: `{bundle.get('status')}`",
        f"- runner status: `{skeleton.get('status')}`",
        "- exploratory only: `true`",
        "- real financial claim allowed: `false`",
        "- portfolio backtest performed: `false`",
        "",
        "## Covered Fields",
        "",
        *[f"- `{field}`" for field in bundle.get("covered_fields", [])],
        "",
        "## Missing Fields Declared Upfront",
        "",
        *[f"- `{field}`" for field in bundle.get("missing_fields_declared_upfront", [])],
        "",
        "This artifact is the no-capital fallback path. It can test interfaces, not alpha.",
    ]
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "bundle_path": str(bundle_path),
        "runner_path": str(runner_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def persist_portfolio_candidate_true_backtest_spec(
    spec: dict[str, Any],
    harness: dict[str, Any],
    *,
    root: Path = Path("."),
) -> dict[str, str]:
    output_dir = Path(root) / PORTFOLIO_TRUE_BACKTEST_SPEC_OUTPUT_DIR / str(spec.get("spec_id", "unknown"))
    output_dir.mkdir(parents=True, exist_ok=True)
    spec_path = output_dir / "true_backtest_spec.json"
    harness_path = output_dir / "true_backtest_harness.json"
    final_decision_path = output_dir / "final_decision.json"
    markdown_path = output_dir / "true_backtest_spec_report.md"
    spec_path.write_text(json.dumps(_json_safe(spec), indent=2, sort_keys=True), encoding="utf-8")
    harness_path.write_text(json.dumps(_json_safe(harness), indent=2, sort_keys=True), encoding="utf-8")
    final_decision_path.write_text(json.dumps(_json_safe(harness.get("final_decision", {})), indent=2, sort_keys=True), encoding="utf-8")
    markdown_lines = [
        "# Candidate 002 True Backtest Spec",
        "",
        f"- status: `{spec.get('status')}`",
        f"- harness status: `{harness.get('status')}`",
        f"- selected candidate: `{spec.get('selected_candidate_id')}`",
        f"- proxy return reuse allowed: `{str(spec.get('proxy_return_reuse_allowed', False)).lower()}`",
        f"- portfolio backtest performed: `{str(harness.get('portfolio_backtest_performed', False)).lower()}`",
        "",
        "## Frozen Sleeves",
        "",
        *[
            f"- `{sleeve.get('template', 'UNKNOWN')}` weight `{float(sleeve.get('weight', 0.0)):.4f}`"
            for sleeve in spec.get("frozen_sleeves", [])
        ],
        "",
        "## Data Contract",
        "",
        *[f"- `{field}`" for field in spec.get("data_contract", {}).get("required_fields", [])],
        "",
        "## Harness Blockers",
        "",
        *[f"- `{blocker}`" for blocker in harness.get("final_decision", {}).get("blockers", [])],
    ]
    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")
    return {
        "output_dir": str(output_dir),
        "spec_path": str(spec_path),
        "harness_path": str(harness_path),
        "final_decision_path": str(final_decision_path),
        "markdown_path": str(markdown_path),
    }


def build_portfolio_lab_preview(
    selected_component_ids: list[str] | None = None,
    *,
    policy: str = "sleeve_allocation",
    max_component_weight: float = 0.60,
    max_rejected_weight: float = 0.20,
    max_convex_weight: float = 0.20,
    include_factory_generated: bool = False,
    factory_variant_limit: int = 120,
    root: Path = Path("."),
) -> dict[str, Any]:
    components = load_portfolio_lab_components(root=root)
    if include_factory_generated:
        components = [*components, *build_strategy_factory_components(max_variants=factory_variant_limit, root=root)]
    if selected_component_ids:
        selected = set(selected_component_ids)
        components = [component for component in components if str(component["component_id"]) in selected]
    return run_portfolio_diagnostic(
        components,
        policy=policy,
        max_component_weight=max_component_weight,
        max_rejected_weight=max_rejected_weight,
        max_convex_weight=max_convex_weight,
    )


def build_portfolio_lab_preview_from_components(
    components: list[dict[str, Any]],
    selected_component_ids: list[str] | None = None,
    *,
    policy: str = "sleeve_allocation",
    max_component_weight: float = 0.60,
    max_rejected_weight: float = 0.20,
    max_convex_weight: float = 0.20,
) -> dict[str, Any]:
    scoped = components
    if selected_component_ids:
        selected = set(selected_component_ids)
        scoped = [component for component in components if str(component["component_id"]) in selected]
    return run_portfolio_diagnostic(
        scoped,
        policy=policy,
        max_component_weight=max_component_weight,
        max_rejected_weight=max_rejected_weight,
        max_convex_weight=max_convex_weight,
    )


def persist_portfolio_lab_preview(preview: dict[str, Any], *, root: Path = Path(".")) -> dict[str, str]:
    return persist_portfolio_diagnostic(preview, root=root)


def portfolio_lab_component_table(components: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for component in components:
        rows.append(
            {
                "id": component.get("component_id"),
                "strategy": component.get("strategy_name"),
                "template": component.get("template"),
                "mode": component.get("analysis_mode"),
                "decision": component.get("decision"),
                                "trades": component.get("trade_count"),
                "net_return_sum": component.get("net_return_sum"),
                "warnings": ", ".join(component.get("bias_warnings", [])),
            }
        )
    return pd.DataFrame(rows)


def _match_strategy_rows(ledger: pd.DataFrame, profile: StrategyProfile) -> pd.DataFrame:
    if ledger.empty:
        return ledger
    haystack = (
        ledger.get("trial_id", pd.Series("", index=ledger.index)).astype(str)
        + " "
        + ledger.get("run_id", pd.Series("", index=ledger.index)).astype(str)
        + " "
        + ledger.get("decision", pd.Series("", index=ledger.index)).astype(str)
    ).str.upper()
    pattern = profile.decision_pattern.upper()
    if profile.key == "xmom":
        mask = haystack.str.contains("XMOM|MOMENTUM", regex=True)
    elif profile.key == "sec8k":
        mask = haystack.str.contains("SEC8K|SEC 8-K|SEC_8K", regex=True)
    else:
        mask = haystack.str.contains(pattern, regex=False)
    return ledger[mask].copy()
