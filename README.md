# Adaptive Equity Trading Lab

**Does an equity portfolio benefit from switching strategies as markets change?**
Explore the evidence, change the assumptions and inspect the calculation for any session.

[![Adaptive Equity — 2025 out-of-sample simulation. Dynamic +0.18%, equal weights +15.35%, shift test p = 0.746.](docs/studio-preview.svg)](studio.html)

[**Download Portfolio Studio**](https://github.com/PerfectPoH/adaptive-equity-trading-lab/raw/refs/heads/main/studio.html) · [Reproduce the analysis](#run-locally) · [Read the audit](docs/studio-audit.md) · [Explore the research log](vault/00-Progetto/Stato-Corrente.md)

Save [`studio.html`](studio.html) with **Download raw file** and open it in a browser. The report works offline in Italian and English. It needs no account, API key or installation.

## Explore the lab

| View | What you can do |
| --- | --- |
| **Overview** | Change costs, select a benchmark, inspect a session and toggle between performance and drawdown. |
| **Strategies** | Search and sort twelve variants, combine them into a custom basket, change relative weights and export daily results. |
| **Regimes** | Inspect the frozen allocation for each market state and see when the model held cash. |
| **Method** | Inspect the randomisation test, data coverage, training boundary and limitations. Download a JSON record of the experiment. |

The browser report ships with three scenarios. The [Streamlit app](dashboard/studio.py) also rebuilds the experiment for a chosen universe, cutoff, basket size and cost. The separate Workbench reads saved runs and can generate exploratory variants from local data.

## What the public replay found

The default experiment trains through **31 December 2024** and evaluates **249 sessions from 2 January through 30 December 2025**. The universe contains six symbols. The regime map comes from a separate ten-symbol panel. Each cost scenario selects its baskets independently using training data.

| Round-trip cost | Dynamic | Equal weights | Same cash budget¹ | Fixed top 5 | Fixed blend | Shift test p |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 bps | +5.16% | +21.79% | +4.41% | +21.14% | +8.75% | 0.652 |
| **100 bps** | **+0.18%** | **+15.35%** | **+1.84%** | **+24.95%** | **+9.63%** | **0.746** |
| 375 bps | −3.67% | −0.68% | −4.90% | +14.99% | +4.32% | 0.711 |

¹ Equal strategy weights scaled to the router's daily allocation, before any cash held inside each strategy.

**The timing advantage was unproven.** At 100 bps the model held only cash in 76 sessions and its maximum drawdown was 11.48%. Of 200 distinct circular shifts, 149 matched or beat the observed result. The gap to equal weights was 15.17 percentage points. Matching the cash budget narrowed it to 1.66 points.

These are simulations on a small, selected historical panel. The trading universe lacks point-in-time membership and comprehensive delisting coverage. Fees, prices and execution are simplified. Repeated exploration can overfit this sample. The lab has **zero promoted strategies**. It sends no orders and the operating mode remains `RISK_REGIME_ENGINE_ONLY`.

## Run locally

Use Python 3.12 from the repository root. The offline report above is enough for interactive exploration. To rebuild it, clone this repository and create an environment.

```bash
git clone https://github.com/PerfectPoH/adaptive-equity-trading-lab.git
cd adaptive-equity-trading-lab
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux. You can also use the environment's Python executable directly.

```bash
python -m pip install -r requirements-studio.txt
python -m streamlit run dashboard/studio.py
```

Open [Portfolio Studio on port 8502](http://localhost:8502). Expand the sidebar to change the experiment or open Workbench. To produce another portable report without overwriting the checked-in example, run the following command.

```bash
python -m dashboard.studio_export --output my-studio.html --cutoff 2025-01-01 --costs 0 75 250 --top-k 3
```

For the full local test suite and the research console, install the analysis dependencies.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run dashboard/app.py --server.port 8503
```

The tests use archived or deterministic fixture data. External data clients are isolated in [`requirements-providers.txt`](requirements-providers.txt). Experiments that need provider access have separate data contracts, permissions and preflight checks. Keep credentials and personal run artifacts local.

## How it works

| Layer | Entry point |
| --- | --- |
| Daily signals, fees and calendar | [`dashboard/studio_data.py`](dashboard/studio_data.py) |
| Holdout evaluation and circular shifts | [`honest_baselines_trial.py`](src/experiments/honest_baselines_trial.py) |
| Regime policy and frozen baskets | [`regime_portfolio_studio.py`](src/experiments/regime_portfolio_studio.py) |
| Selection, deflated Sharpe and sensitivity | [`studio_oos_validation.py`](src/experiments/studio_oos_validation.py) |
| Portfolio diagnostics and caps | [`workbench_portfolio_engine.py`](src/experiments/workbench_portfolio_engine.py) |
| Interactive report | [Export](dashboard/studio_export.py) · [Interface](dashboard/studio.js) · [Styles](dashboard/studio.css) |
| Regression tests | [Timing and attribution](tests/test_studio_integrity.py) · [Independent replay](tests/test_daily_studio.py) |

## Research record

The original experiments preserve their own protocols, decision ledgers and limitations. The daily replay above is revision 2 and uses different inputs and accounting from the June study. Comparing the two p-values as repeated runs of one experiment would be misleading.

- [Historical baseline audit](vault/04-Documentazione/Reports/Report-Honest-Baselines-Trial-2026-06-11.md) separates basket membership from switching dates.
- [Frozen membership criterion](vault/01-Feature/Criterio-Preregistrato-Membership-2026-06.md) records the monthly replication hypothesis.
- [TRUE-ETF study](vault/04-Documentazione/Reports/Report-True-ETF-Family-Closure-2026-06-11.md) explains why all three tested variants were closed.
- [Bias and limitations](docs/BIAS_AND_LIMITATIONS.md) and [walk-forward validation](docs/WALK_FORWARD_VALIDATION.md) cover the wider research pipeline.
- [Archived outputs](experiments/provider_aware_research/execution_outputs) and the [research vault](vault) retain the original audit trail.

**Research use only.** No financial advice or trading signals are provided.
