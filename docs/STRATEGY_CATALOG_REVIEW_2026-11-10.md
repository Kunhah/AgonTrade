# Strategy catalog review — 2026-11-10

The first pass used the committed walk-forward and execution-parity studies. A second pass compared the cited rules with each live config and replayed the Drawdown Shield against local market data. A strategy need not beat holding in every market to be useful: a defensive rule can earn its place by reducing drawdown across assets and unseen periods. **Drawdown Shield has historical support as a defensive tool, not as a return winner or an AI timing policy.** It remains visible in the public picker with the new evidence and caveat. The stricter fund deployment allow-list remains empty. Existing bots are not changed.

| Catalog template | Historical comparison with holding the same asset | Public recommendation |
|---|---|---|
| Volatility-Gated Dip Buyer | Research used trailing volatility above its median; catalog executes an ADX ceiling of 22 with different sizing | Hide: cited test does not validate executed rule |
| Trend Rider | Research holder overlay used an MA gate; catalog executes an adaptive regime classifier plus vol targeting | Hide: cited test does not validate executed rule |
| All-Weather Capital Preserver | Three defensive findings support the idea, but no exact test of bull-plus-calm-chop classifier execution | Hide: no exact-rule evidence |
| Drawdown Shield | Earlier report claimed drawdown reduction on ~94% of 35 assets. New hourly entry-only replay: 14/18 assets and 74/90 folds reduced drawdown; BTC return −28.6% vs hold +49.0%, and TRX drawdown 73.0% vs hold 52.6% | Show as historical defensive tool; no fund deployment |
| Wide-Gate Dip Buyer | Wider parameter gate not separately walk-forward tested | Hide: unvalidated variant |
| Fast Drawdown Shield | Faster parameter gate not separately walk-forward tested | Hide: unvalidated variant |
| Balanced Shield | Historical partial-exposure result is promising; offline backtest does not yet match live fractional execution | Hide: execution parity gap |
| Active Balanced Growth | Spot checks only; full multiple-testing guard pending | Hide: insufficient validation |
| Funding Fade (BTC + ETH) | Earlier pooled net Sharpe ≈1.15 is under re-audit after a research-harness false positive | Hide: unconfirmed edge |
| Diversified Book | Combines the unconfirmed funding fade and other sleeves; not a single validated bot | Hide: component evidence gap |

The rejected families in `STRATEGY_REGISTRY.md` and `STRATEGY_RESEARCH_FINDINGS.md` remain outside the recommended picker. Grid and Donchian did not clear the multiple-testing haircut; market making had negative edge before fees; the options structures were not ratified; long straddle failed out-of-sample testing. These remain research results or custom tools, not recommended presets.

**Replay method:** `AgonTrade_Bot/scripts/validate_catalog_shield.py` reads local Binance 5m bars, samples hourly closes, applies the 400-hour MA and 168-hour realized-vol entry size, holds a fixed quantity until exit, charges 15 bps per leg, and compares five contiguous folds with holding the same asset. The spot replay caps entry weight at 100%; this is an execution assumption because the generic live vol sizer allows up to 5× and may attempt an unaffordable spot order. The replay is independent code, not a run of the production backtest engine. Its data ends in July 2026 and was available to the earlier studies, so this is **not** an untouched future holdout.

**Remaining validation work:** reconcile the replay with the production engine on identical candles, fix any spot sizing discrepancy, freeze exact configs and costs, run a multi-asset walk-forward test and an untouched later holdout, then verify paper execution before fund deployment or adding more recommendations. A single representative-symbol catalog revalidation is insufficient for cross-asset claims. The catalog has no verified live performance record.

**AI selection is a separate claim.** The committed `meta_bot_phase2` experiments switched among regime-specific configurations but did not establish a causal, robust improvement over simple policies; the bandit allocator beat equal-weight in only 3/5 out-of-sample folds and did not beat the best static arm. To validate an AI selector, freeze the candidate rules and the selector, give it only information available at each decision, include switch costs, and compare its full path with buy-and-hold, cash, the best fixed candidate, and equal-weight allocation on untouched periods. Conditional strategy results alone cannot establish that the selector identifies conditions in time.

Sources: `AgonTrade_Bot/saved_results/STRATEGY_REGISTRY.md`, `AgonTrade_Bot/STRATEGY_RESEARCH_FINDINGS.md`, `AgonTrade_Bot/src/strategy_library.rs`, and `STRATEGY_RESEARCH_COMPLETE.md`.
