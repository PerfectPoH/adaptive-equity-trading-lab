# Portfolio Studio · Revision 2 audit

**Reviewed 14 December 2026** against [`7ba3bbd`](https://github.com/PerfectPoH/adaptive-equity-trading-lab/tree/7ba3bbd9ffe176aaba8f49f1b665c329abed3ab2). This revision changes the public replay and fixes shared diagnostic code. Published experimental artifacts and historical decisions are preserved.

## Scope and evidence

The inventory covered all 2,627 files in the original Git tree. Automated checks parsed and compiled 434 Python files containing 3,837 functions, inspected 700 CSVs with 781,237 data rows, decoded 802 JSON files, the notebook and the canvas, and checked links in the README and documentation. Detailed review concentrated on the two dashboards, portfolio calculations, validation, signal generation, training boundaries and saved-run ingestion. The inventory is broader than the experiments that can be rerun on public inputs.

| Area | Finding | Correction |
| --- | --- | --- |
| Studio | Full-history curves appeared alongside a p-value from a different evaluation. Sorting could detach a strategy name from its reported maximum. | Display one experiment per cost scenario. Curves, checks, dates and exports come from the same result. Sort entire strategy records. |
| Entry selection | Global best days depended on prices appended in the future. | Rank against a trailing history and execute no earlier than the next close. Use separate identifiers for the revised simulation. |
| Settlement | Factory and trade-file returns could be credited at entry. | Record closed trades at exit. Keep undated observations out of calendar comparisons. Use a separate extension ledger. |
| Risk exits | A trigger could settle at an unrelated closing price. | Use the trigger level or opening gap. A known opening fill precedes intraday extremes. If both barriers are reached later in the same bar, the stop takes precedence. |
| Selection | Duplicate checks saw the entire history. Pre-cutoff clones retained late verdicts and sample sizes. | Compare training streams only, recompute training summaries and exclude later performance metadata. |
| Regimes | Dates before the map or invalid dates could borrow a future label. `REDUCE` could be cancelled by renormalisation. | Use a backward lookup, require a prior close for evaluation, block unknown families and keep unallocated weight in cash. |
| Accounting | Initial losses were omitted from drawdowns. Contributions could disagree with the portfolio when some sleeves were missing. | Include starting wealth, use relative drawdown for compounded paths and absolute drawdown for additive units. Attribute returns with the same available weights. |
| Statistical checks | The last circular offset was never drawn. Empty or very short periods could crash. A missing comparator could become a zero-return strategy. | Sample non-zero offsets without replacement, cap at the available count, return explicit insufficiency states and keep unavailable comparisons null. |
| Validation | Adjacent return windows in the index-regime study crossed the split. Explicit batch inputs could be rejected because unrelated local paths were checked. | Purge overlapping training labels. Validate exactly the input paths that will be read while preserving the original permission checks. |
| Portability | Several tests assumed private output files. A missing trade log raised a file exception. | Test archived decisions separately from rebuilding them. Exercise the rebuild on temporary fixtures. Report missing inputs without replacing prior decisions. Isolate historical panel regeneration and provider checks in temporary directories. |

## Reproducing the public replay

```bash
python -m pip install -r requirements-studio.txt
python -m dashboard.studio_export --output replay.html
```

The report is standalone. The default CLI reads the checked-in [price panel](../experiments/provider_aware_research/data_inputs/databento_xmom_20260520/prices.csv) and [regime map](../experiments/provider_aware_research/execution_outputs/TRANSITION-FIVE-POINT-BATCH-RUN-001/etf_largecap_regime_map.csv). The exported JSON includes SHA-256 fingerprints of the input bytes. Local Git line-ending conversion may change a fingerprint without changing a parsed value.

1. **Data.** The balanced panel has 1,002 dates for AEHR, ARRY, CABA, CRMD, IOVA and IWM, from 3 January 2022 through 30 December 2025. Reject duplicates, incomplete panels and non-positive prices. The separate market map covers ten symbols. A missing preceding market session blocks this replay.
2. **Signals.** Compute 21-session momentum, two-session reversal and five-session volatility. Compare each value with a shifted 252-session distribution requiring at least 126 past observations. Momentum uses the upper decile, the other two use the lower decile.
3. **Positions.** A signal at close t enters at close t+1. Price exposure starts with the following close-to-close move. Each rule has 5, 20, 45 and 90-session versions. Each symbol has a fixed equal budget with at most one concurrent position per sleeve. Open positions carry through the cutoff. The daily series deducts half the round-trip cost on each side.
4. **Selection.** The default cutoff is 1 January 2025. Deduplicate and rank only on earlier returns. Use unannualised daily Sharpe and at most five eligible components per regime. Retain half of a reduced component's weight. Cash earns zero. The public daily replay does not apply the volatility rescaling used for historical proxy diagnostics.
5. **Application.** Apply the previous close's majority regime to each day. Ties use alphabetic order for determinism. The same 249 evaluation dates and unit convention apply to all comparisons. Returns compound as the product of daily growth factors minus one. Drawdown divides current wealth by its highest value so far, including initial wealth of one, then subtracts one.
6. **Benchmarks.** Equal weights uses all eligible components at the scenario's fee. Fixed top uses the highest training Sharpes without switching. Fixed blend averages all frozen regime baskets, including their cash. Same budget scales the equal-weight portfolio by the dynamic basket's allocated fraction on each date. It matches the outer allocation only. Individual strategies can themselves be in cash.
7. **Timing check.** Shift the regime sequence circularly while holding baskets and returns fixed. Use 200 distinct non-zero offsets with seed `20260611`, or all available offsets for a shorter sample. Count ties as exceedances. The p-value is `(1 + exceedances) / (1 + shifts)`. The 100 bps run gives `150 / 201 = 0.7463`. There is no evidence of a timing advantage under this test. The shift test assumes the rotations form a meaningful null distribution.
8. **Interpretation.** The three checks compare dynamic against equal weights, fixed top and a 5% timing threshold. The blend and cash-budget lines are descriptive. A user-built basket is rebalanced daily and is exploratory. None of these results enables promotion.

## Verification

The original suite on a clean Windows checkout had 928 passes and seven failures. Two expected an ignored large-cap panel, three expected private trade logs and two depended on local snapshots. The first 13 new integrity checks were also executed against that baseline and all failed as expected. On the revised checkout the full offline suite passed with 971 tests, including the 13 counterexamples.

```bash
python -m pip install -r requirements.txt
python -m pytest -q -W error::FutureWarning
python -m pytest -q tests/test_studio_integrity.py tests/test_daily_studio.py
```

The new tests reconstruct the daily curves independently from the component returns, compare drawdowns and counts, perturb future inputs, check simultaneous stop and target touches, verify cost scaling, and exercise a different universe and cutoff. Browser checks cover the cost scenarios, filters, basket weights, cash-only regimes, language switching, CSV and JSON files, and compact layouts. The Streamlit checks cover the daily view, both Workbench selection modes and the original audit console.

## Historical and operational boundaries

- The June [baseline study](../vault/04-Documentazione/Reports/Report-Honest-Baselines-Trial-2026-06-11.md) and its monthly protocol retain their original scope. Revision 2 is a separate replay. Historical inputs unavailable in the public clone cannot be reconstructed from their summary statistics.
- The archived CSV scan found 25 notes with unescaped commas in 11 governance tables. The dashboard joins the final text field for recognised schemas only. The original bytes remain unchanged. A UTF-16 JSON export and three non-standard numeric values in a legacy calibration report are handled on read. Empty archives give empty tables.
- The archive contains 93 groups of identical non-empty files. Many are evidence attached to distinct experiment IDs. Removing them could break reproducibility, so this change leaves them in place.
- External paid feeds, private snapshots, fresh downloads and brokerage actions were outside the run. The optional extension uses a separate `ledger_r2.json`. Legacy closed entries without a settlement date cannot be silently reinterpreted.
- The universe is small and selected. It lacks a complete delisting history and independent corporate-action verification. The simulation omits taxes, financing, additional slippage and costs caused by changes in portfolio allocation. Signal windows overlap and the user can explore many configurations. A holdout revisited repeatedly is weaker evidence than a genuinely untouched future period.
