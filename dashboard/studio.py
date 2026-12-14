"""Portfolio Studio. Run with python -m streamlit run dashboard/studio.py."""

from __future__ import annotations

from datetime import date
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.lab_dashboard_data import (
    PRICE_FILE,
    build_strategy_factory_components,
    load_csv,
    load_portfolio_lab_components,
    strategy_regime_router_payload,
)
from dashboard.studio_data import REGIMES, StudioOptions, build_studio_data
from dashboard.studio_export import render_report
from src.experiments.honest_baselines_trial import HonestBaselinesConfig, run_honest_baselines_trial
from src.experiments.studio_oos_validation import OosConfig, run_studio_oos_validation
from src.experiments.workbench_portfolio_engine import build_component_return_matrix


@st.cache_data(show_spinner=False, max_entries=8)
def daily_report(options: StudioOptions, source_hashes: tuple[str, ...]) -> dict:
    """Source fingerprints are part of the cache key even for in-place edits."""
    return build_studio_data(ROOT, options)


@st.cache_data(show_spinner=False, max_entries=4)
def generated_catalog(limit: int, source_hashes: tuple[str, ...]) -> list[dict]:
    items = build_strategy_factory_components(max_variants=limit, root=ROOT)
    return [{k: v for k, v in item.items() if k != "factory_preview"} for item in items]


def fingerprint(*paths: Path) -> tuple[str, ...]:
    return tuple(hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else "missing" for path in paths)


def public_studio() -> None:
    prices = ROOT / PRICE_FILE
    regimes = ROOT / REGIMES
    if not prices.is_file() or not regimes.is_file():
        st.error("Dati locali mancanti. Ripristina i file della versione pubblica e riprova.")
        st.code(f"{PRICE_FILE}\n{REGIMES}")
        return
    symbols = sorted(pd.read_csv(prices, usecols=["symbol"])["symbol"].dropna().astype(str).unique())
    with st.sidebar.form("config"):
        st.subheader("Configura la verifica")
        start = st.date_input("Prima data fuori campione", value=date(2025, 1, 1), format="DD/MM/YYYY")
        selected = st.multiselect("Titoli del pannello", symbols, default=symbols)
        top = st.slider("Strategie per regime", 1, 12, 5)
        fee = st.number_input("Costo centrale in punti base", min_value=0, max_value=1000, value=100, step=5)
        shifts = st.slider("Rotazioni richieste", 50, 500, 200, 25)
        st.caption("I costi di riferimento sono 0 e 375 punti base. 100 punti base equivalgono all’1%.")
        st.form_submit_button("Ricalcola scenario", type="primary", width="stretch")
    if not selected:
        st.warning("Seleziona almeno un titolo per la simulazione.")
        return
    opts = StudioOptions(
        cutoff=start.isoformat(), symbols=tuple(selected), top_k=top, permutations=shifts,
        costs=tuple(sorted({0, int(fee), 375})),
    )
    with st.spinner("Calcolo dei panieri e delle rotazioni…"):
        data = daily_report(opts, fingerprint(prices, regimes))
        data["defaultFee"] = int(fee)
        html = render_report(data)
    st.sidebar.download_button(
        "Scarica Studio offline", html, file_name="adaptive-equity.html",
        mime="text/html", on_click="ignore", width="stretch",
    )
    st.sidebar.caption("La pagina contiene soltanto risultati aggregati. Nessun servizio esterno è necessario.")
    st.html("""<style>
        [data-testid="stHeader"] { border-bottom: 1px solid #252b34 }
        [data-testid="stExpandSidebarButton"] { width: auto; padding: 0 10px; gap: .4rem }
        [data-testid="stExpandSidebarButton"]::after { content: "Parametri"; font-size: .85rem }
        [data-testid="stMainBlockContainer"] { max-width: 100%; padding: 3.75rem 0 0 }
        [data-testid="stMainBlockContainer"] iframe { border: 0; display: block }
    </style>""")
    # Only the versioned CSS and JS shipped with this repository execute.
    # All dynamic inputs are escaped and carried as inert JSON.
    st.iframe(html, height="content", alt="Adaptive Equity · Portfolio Studio")


def workbench() -> None:
    """A separate path for saved runs and additive trade proxies."""
    from dashboard.lab_dashboard_data import LARGECAP_PRICE_FILE

    st.title("Workbench")
    st.caption(
        "Diagnostica separata dei risultati salvati e delle varianti locali. "
        "I rendimenti delle operazioni chiuse possono sovrapporsi e sono espressi in unità proxy."
    )
    with st.sidebar:
        saved = st.number_input("Risultati salvati", 0, 100, 60)
        variants = st.number_input("Varianti locali", 0, 120, 24, 6)
        start = st.date_input("Prima data di verifica", date(2025, 1, 1), format="DD/MM/YYYY")
        method = st.radio("Selezione", ["Regola fissa", "Ricerca sul campione iniziale"])
        if method == "Regola fissa":
            top = st.slider("Dimensione massima", 1, 10, 5)
        else:
            policy = st.selectbox("Pesi", ["equal_weight", "inverse_volatility", "sleeve_allocation"])
    with st.spinner("Lettura dei risultati locali…"):
        items = load_portfolio_lab_components(root=ROOT, limit=saved) if saved else []
        if variants:
            items.extend(generated_catalog(variants, fingerprint(ROOT / PRICE_FILE, ROOT / LARGECAP_PRICE_FILE)))
    matrix = build_component_return_matrix(items)
    if matrix.empty:
        st.info("Nessuna serie con date valide. Aumenta le varianti locali oppure apri Portfolio Studio.")
        return
    meta = {str(c["component_id"]): c for c in items}
    table = pd.DataFrame([{
        "ID": k, "Strategia": meta[k]["strategy_name"], "Origine": meta[k]["source"],
        "Date valide": int(matrix[k].count()), "Costo (bps)": meta[k].get("cost_bps"),
        "Somma (unità)": float(matrix[k].sum()),
    } for k in matrix])
    query = st.text_input("Filtra il catalogo per nome o ID")
    matches = table["Strategia"].str.contains(query, case=False, regex=False) | table["ID"].str.contains(query, case=False, regex=False)
    view = table.loc[matches].sort_values("Somma (unità)", ascending=False)
    if view.empty:
        st.info("Nessuna corrispondenza. Prova un nome diverso.")
        return
    st.dataframe(view, hide_index=True, width="stretch")
    st.caption("La tabella descrive l’intero archivio. La selezione manuale è esplorativa.")
    # Never choose the default sample by sorting on future performance.
    available = table.loc[matches, "ID"].tolist()
    ids = st.multiselect(
        "Componenti da verificare", available, default=available[:10],
        format_func=lambda key: f"{meta[key]['strategy_name']} · {key[:12]}",
    )
    if not ids:
        st.info("Seleziona almeno un componente.")
        return
    st.download_button("Scarica le serie selezionate", matrix[ids].to_csv(index_label="date"), "workbench.csv", "text/csv", on_click="ignore")
    if not st.button("Esegui verifica", type="primary"):
        return
    selection = [meta[key] for key in ids]
    history = load_csv(ROOT / REGIMES)
    router = strategy_regime_router_payload(pd.DataFrame())["matrix"]
    with st.spinner("Verifica sui soli periodi successivi alla selezione…"):
        if method == "Regola fissa":
            result = run_honest_baselines_trial(
                selection, router, history, HonestBaselinesConfig(cutoff=start.isoformat(), top_k=top),
            )
        else:
            result = run_studio_oos_validation(
                selection, router, history, OosConfig(cutoff=start.isoformat(), policy=policy, vol_normalize=True),
            )
    if result["status"] not in {"HONEST_BASELINES_TRIAL_COMPLETE", "STUDIO_OOS_VALIDATION_COMPLETE"}:
        st.warning(f"Verifica non disponibile · {result['status']}. Controlla le serie e la data di separazione.")
        return
    curves = pd.DataFrame(result["curves"]).set_index("period")
    modes = result.get("aggregation_mode") or result["summary"]["aggregation_mode"]
    st.subheader(f"Periodo di verifica · {curves.index[0]} — {curves.index[-1]}")
    if method == "Regola fissa":
        names = {
            "dynamic_regime_routed": "Dinamico", "static_cost_matched": "Costi ≤ 100 bps",
            "static_all_legacy": "Pesi uguali", "unconditional_top5": f"Top {top}", "membership_blend_static": "Mix fisso",
        }
        st.caption(f"Rotazioni distinte · {result['permutation']['n']}    |    p = {result['permutation']['p_value']:.4f}")
    else:
        names = {"dynamic": "Dinamico", "static": "Pesi uguali"}
        st.caption(f"Deflated Sharpe Ratio · {result['statistical_gate']['dsr']:.4f}")
    series = curves[[k for k in names if k in curves]].rename(columns=names)
    series.index = pd.to_datetime(series.index)
    st.line_chart(series, y_label="Indice normalizzato" if modes == "compounded" else "Unità additive")
    st.caption("Volatilità normalizzata sul periodo iniziale. I valori sono diagnostici e non rappresentano risultati di un conto.")
    with st.expander("Pesi congelati"):
        st.json(result["baskets_frozen"])
    st.download_button(
        "Scarica il report", json.dumps({**result, "curves": curves.reset_index().to_dict("records")}, ensure_ascii=False, allow_nan=False),
        "workbench-report.json", "application/json", on_click="ignore",
    )


def main() -> None:
    st.set_page_config(
        page_title="Adaptive Equity · Portfolio Studio", layout="wide",
        page_icon=":material/monitoring:", initial_sidebar_state="collapsed",
    )
    st.sidebar.title("Adaptive Equity")
    mode = st.sidebar.radio("Vista", ["Portfolio Studio", "Workbench"])
    try:
        if mode == "Portfolio Studio":
            public_studio()
        else:
            workbench()
    except (OSError, ValueError, KeyError) as exc:
        st.error("Impossibile completare l’analisi. Controlla i parametri e i file locali.")
        st.code(str(exc))


if __name__ == "__main__":
    main()
