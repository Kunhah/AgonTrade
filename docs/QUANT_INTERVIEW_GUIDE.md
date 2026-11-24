# AgonTrade: Quant Interview Guide

A study guide to the quantitative parts of the AgonTrade codebase: what each strategy does, how it is validated, the maths behind it, where it lives in the code, and what an interviewer is likely to ask about it.

All code links are relative to this file (`docs/`). Line numbers were accurate on 2026-11-10. If the code moves, search for the function name.

---

## Table of contents

- [How to use this guide](#how-to-use-this-guide)
- [Part 0: Core concepts primer](#part-0-core-concepts-primer)
- [Part 1: The strategies](#part-1-the-strategies)
  - [1.0 Architecture: strategies are configurations](#10-architecture-strategies-are-configurations)
  - [1.1 Regime classification](#11-regime-classification)
  - [1.2 Drawdown Shield and Balanced Shield (trend filter)](#12-drawdown-shield-and-balanced-shield-trend-filter)
  - [1.3 Trend Rider and the regime-filtered presets](#13-trend-rider-and-the-regime-filtered-presets)
  - [1.4 Volatility-Gated Dip Buyer (mean reversion)](#14-volatility-gated-dip-buyer-mean-reversion)
  - [1.5 Volatility-target position sizing](#15-volatility-target-position-sizing)
  - [1.6 Funding Fade (market-neutral, non-price signal)](#16-funding-fade-market-neutral-non-price-signal)
  - [1.7 Diversified Book](#17-diversified-book)
  - [1.8 Cross-exchange arbitrage](#18-cross-exchange-arbitrage)
  - [1.9 The rejected-strategies log](#19-the-rejected-strategies-log)
- [Part 2: Validation](#part-2-validation)
  - [2.0 The validation pipeline](#20-the-validation-pipeline)
  - [2.1 The backtest engine](#21-the-backtest-engine)
  - [2.2 Performance metrics](#22-performance-metrics)
  - [2.3 Walk-forward analysis](#23-walk-forward-analysis)
  - [2.4 Parameter search and data splits](#24-parameter-search-and-data-splits)
  - [2.5 Overfitting defences: deflated Sharpe, PSR, bootstrap](#25-overfitting-defences-deflated-sharpe-psr-bootstrap)
  - [2.6 Monte Carlo simulation](#26-monte-carlo-simulation)
- [Part 3: Interview preparation](#part-3-interview-preparation)
  - [3.1 Known weak spots and how to talk about them](#31-known-weak-spots-and-how-to-talk-about-them)
  - [3.2 Likely questions with model answers](#32-likely-questions-with-model-answers)
  - [3.3 A two-minute project pitch](#33-a-two-minute-project-pitch)
- [Appendix: Glossary](#appendix-glossary)

---

## How to use this guide

Each section follows the same pattern:

1. **Concept:** the quant idea, explained from first principles.
2. **In the code:** where it lives and what the code actually does.
3. **Worked example:** numbers you can redo on a whiteboard.
4. **Interview angle:** what you will be asked and what makes a strong answer.
5. **⚠️ Caveats:** places where the code is weaker than it looks or where the naming is imprecise. Know these *before* an interviewer finds them.

The most valuable sections for a quant-research interview are, in order:
[2.5 Overfitting defences](#25-overfitting-defences-deflated-sharpe-psr-bootstrap),
[1.9 Rejected strategies](#19-the-rejected-strategies-log),
[2.3 Walk-forward](#23-walk-forward-analysis), and
[1.5 Vol targeting](#15-volatility-target-position-sizing).

---

## Part 0: Core concepts primer

Concepts used throughout the guide. If any of these feels shaky, learn it first; interviewers assume them.

### Returns

- **Simple return:** `r = P₁/P₀ − 1`. Additive *across assets* in a portfolio.
- **Log return:** `ℓ = ln(P₁/P₀)`. Additive *across time*: the log return over a week is the sum of the daily log returns. More symmetric than simple returns and closer to normally distributed.
- The two are close for small moves: `ℓ ≈ r − r²/2`.

### Volatility and annualisation

- **Volatility** is the standard deviation of returns.
- **Annualising:** if returns are independent from bar to bar, *variance* grows linearly with time, so *std* grows with √time:

  ```
  σ_annual = σ_per_bar × √(bars_per_year)
  ```

  Hourly crypto trades 24/7, so bars per year = 24 × 365 = 8,760, and √8760 ≈ 93.6.

- **Example:** hourly std of 1% → annual vol ≈ 1% × 93.6 ≈ **93.6%**.

### Volatility drag (arithmetic vs geometric mean)

- A +50% move followed by −50% leaves you at 1.5 × 0.5 = **0.75**, a 25% loss, even though the average return is 0%.
- In general: geometric (compound) growth ≈ arithmetic mean − σ²/2.
- This is why the Monte Carlo simulates **log returns** (see [2.6](#26-monte-carlo-simulation)). It is also why reducing volatility can raise long-run *compound* growth even at the same average return.

### Sharpe ratio

```
Sharpe = (mean return − risk-free rate) / std of returns   × √(periods per year)
```

The code sets the risk-free rate to 0, which is common in crypto. Rough guide: annualised Sharpe of 1 is decent, 2 is very good, above 3 on daily data is usually a bug or overfitting.

### Drawdown

- **Drawdown** at time t = (running peak − current equity) / running peak.
- **Max drawdown** is the worst drawdown over the whole period.
- Recovery maths is asymmetric: a 50% drawdown needs a **+100%** gain to recover, and an 80% drawdown needs **+400%**. That is why the strategies care so much about cutting drawdown.

### In-sample vs out-of-sample

- **In-sample (IS):** data you used to design or tune the strategy. Performance there is always optimistic.
- **Out-of-sample (OOS):** data the strategy never saw during design. The only honest test.
- **Overfitting:** the strategy learned the noise of the IS data rather than a real pattern. It shows up as great IS and poor OOS performance.

### Alpha vs beta (in this codebase)

The code uses **alpha = strategy return − buy-and-hold return** over the same period. Formally, alpha is the return not explained by market exposure (beta), but strategy-minus-hold is the practical version used here.

---

## Part 1: The strategies

There are two separate engines:

| Engine | Folder | Kind of strategy |
|---|---|---|
| Bot engine | [AgonTrade_Bot/](../AgonTrade_Bot/) | Directional and market-neutral strategies on candles (bars) |
| Arbitrage engine | [AgonTrade_Arbitrage/](../AgonTrade_Arbitrage/) | Cross-exchange price differences on live quotes |

### 1.0 Architecture: strategies are configurations

**File:** [strategy_library.rs](../AgonTrade_Bot/src/strategy_library.rs)

The "strategy library" is the curated menu users pick from. Each entry in `catalog()` ([line 239](../AgonTrade_Bot/src/strategy_library.rs#L239)) is a `StrategyTemplate`, which is mostly *documentation plus a config*. The config builders start at [line 700](../AgonTrade_Bot/src/strategy_library.rs#L700).

Every strategy is assembled from four reusable building blocks:

| Building block | What it does | Code |
|---|---|---|
| Regime classifier | Labels the market as bull trend, bear trend, calm chop or volatile chop | [regime.rs:96](../AgonTrade_Bot/src/regime.rs#L96) |
| Trend gate | Holds when price is above a slow moving average, goes to cash below | [engine.rs:276](../AgonTrade_Bot/src/trading/engine.rs#L276) |
| Signal blend | Scores mean-reversion vs trend-following signals | [strategies.rs:270](../AgonTrade_Bot/src/trading/strategies.rs#L270) |
| Vol-target sizing | Sizes positions inversely to recent volatility | [vol_targeting.rs:111](../AgonTrade_Bot/src/trading/vol_targeting.rs#L111) |

Template metadata worth knowing:

- `is_variant`: a parameter variant of a validated strategy that was **not** validated separately.
- `fund_deployable`: whether a fund may run it on client money. Only fully validated templates qualify, and a test enforces that variants never are ([line 984](../AgonTrade_Bot/src/strategy_library.rs#L984)).
- `best_when` / `avoid_when`: every template must say when to turn it on and off, also enforced by a test ([line 960](../AgonTrade_Bot/src/strategy_library.rs#L960)).

**Interview angle:** "Strategies are thin configs over a few validated building blocks" is a good architecture answer. It means each block can be validated once and reused, and it limits how many free parameters exist, which directly reduces overfitting risk.

---

### 1.1 Regime classification

**File:** [regime.rs](../AgonTrade_Bot/src/regime.rs)

#### Concept

Markets behave differently at different times. A strategy that buys dips works in a sideways market and loses badly in a crash. A **regime classifier** labels the current market state so that strategies can switch on or off.

#### In the code

`compute_features` ([line 113](../AgonTrade_Bot/src/regime.rs#L113)) computes three features over a window of candles (84 bars by default in the strategy configs):

1. **ADX: Average Directional Index** (Wilder), at [line 167](../AgonTrade_Bot/src/regime.rs#L167). It measures **how strongly** the market is trending, *not which direction*. Steps:
   - True Range `TR = max(High−Low, |High−PrevClose|, |Low−PrevClose|)`, a measure of how far price moved within the bar, including gaps.
   - Directional movement: `+DM` = up-move if it beats the down-move, `−DM` the reverse.
   - Wilder smoothing: `smooth = smooth − smooth/period + new_value`. This is an exponential moving average with α = 1/period.
   - `+DI = 100·smooth(+DM)/smooth(TR)`, and `−DI` likewise.
   - `DX = 100·|+DI − −DI| / (+DI + −DI)`. ADX is the average of DX.
   - Usual reading: ADX above 25 means a clear trend, below 15 means no trend.
2. **Price change** `(last − first)/first`. Its sign gives the direction.
3. **Realised volatility:** std of log returns × √(bars per year), at [line 129-153](../AgonTrade_Bot/src/regime.rs#L129-L153).

`classify` ([line 96](../AgonTrade_Bot/src/regime.rs#L96)) is a simple decision tree:

```
if ADX ≥ threshold:
    price_change ≥ 0  → BullTrending
    price_change < 0  → BearTrending
else:
    realised_vol ≥ vol_high → ChoppyHighVol
    otherwise               → ChoppyLowVol
```

The strategy templates use ADX threshold 24 and vol threshold 0.85 (85% annualised) ([strategy_library.rs:899](../AgonTrade_Bot/src/strategy_library.rs#L899)).

**Hysteresis** (`apply_hysteresis`, [line 291](../AgonTrade_Bot/src/regime.rs#L291)): a new regime is only adopted after it has been observed N times in a row. Without it, the label would flip back and forth whenever ADX hovers near the threshold, and every flip would cost trading fees.

#### Worked example

A window shows ADX = 18, price −4%, realised vol = 1.10:
- ADX 18 < 24, so not trending.
- Vol 1.10 ≥ 0.85, so **ChoppyHighVol**.
- With hysteresis = 2, the active regime only changes if the *next* classification is also ChoppyHighVol.

#### Interview angle

- **Why log returns for volatility?** They add up across time, and the √time scaling assumes exactly that.
- **War story:** the comment at [line 148](../AgonTrade_Bot/src/regime.rs#L148) records a bug. Annualisation was hard-coded to 8,760 (hours per year), so on 4h candles vol was overstated by √4 = 2× and on 5m candles understated by about 7×. Every non-hourly stream was misclassified. Moral: units and annualisation factors are a classic silent bug.
- **The classifier lags.** It uses a trailing window and hysteresis, so it confirms a regime only *after* it is underway. The library says so openly ([strategy_library.rs:67](../AgonTrade_Bot/src/strategy_library.rs#L67)). Treat it as a coarse guardrail, not a timing signal. Saying this unprompted is a mature answer.
- **Responsiveness vs stability:** more hysteresis means fewer false switches but later reactions. This is the same bias–variance trade-off that appears everywhere in quant work.

---

### 1.2 Drawdown Shield and Balanced Shield (trend filter)

**Config:** [`drawdown_shield` (strategy_library.rs:764)](../AgonTrade_Bot/src/strategy_library.rs#L764), [`balanced_shield` (:864)](../AgonTrade_Bot/src/strategy_library.rs#L864), [`drawdown_shield_fast` (:789)](../AgonTrade_Bot/src/strategy_library.rs#L789)
**Live rule:** [`trend_gate_action` (engine.rs:276)](../AgonTrade_Bot/src/trading/engine.rs#L276), the trading block at [engine.rs:1839-1900](../AgonTrade_Bot/src/trading/engine.rs#L1839-L1900)

#### Concept

**Time-series momentum, used as a risk filter.** Prices that are trending tend to keep trending for a while, and the deepest crashes almost always happen *below* a long moving average. So:

- Price above its long simple moving average (SMA): be invested.
- Price below it: be in cash, or partly invested.

The goal is **not** to beat buy-and-hold on return. It is to cut the left tail, the big crashes.

#### In the code

`trend_gate_action` is a four-case truth table:

| Price vs SMA | Current state | Action |
|---|---|---|
| above | in cash | **Enter** (buy full vol-targeted position) |
| below | holding | **Exit** (sell to cash) |
| above | holding | Hold |
| below | in cash | Hold |

Trades only happen when price *crosses* the SMA, so turnover stays low. While this gate is active, the bot's indicator strategy does **not** run at all ([engine.rs:1839-1846](../AgonTrade_Bot/src/trading/engine.rs#L1839-L1846)). This is deliberate: live behaviour then matches exactly what was validated.

Three variants:

| Template | SMA length (hourly bars) | Exposure below the SMA | Validated? |
|---|---|---|---|
| Drawdown Shield | 400 (~17 days) | 0% (cash) | Yes, fund-deployable |
| Fast Drawdown Shield | 200 (~8 days) | 0% | Variant, not separately validated |
| Balanced Shield | 800 (~33 days) | 50% (`trend_below_exposure`) | Validated, bot-only |

For the Balanced Shield, the engine rebalances to the target exposure (100% above, k% below) only on crossings, trading just the difference ([engine.rs:1881-1900](../AgonTrade_Bot/src/trading/engine.rs#L1881-L1900)).

#### Reported results (from the catalog text)

- Drawdown Shield: median max drawdown about 67% → about 39%; drawdown reduced on about 95% of 35 coins; keeps about 46% of buy-and-hold's bull-market return; **does not improve Sharpe**.
- Balanced Shield: keeps about 100% of buy-and-hold's return, cuts drawdown about 18%, on 97% of coins.

#### Worked example

Coin at $100, SMA(400) at $95 → above → hold. A crash takes price to $90 while the SMA is at $97 → **exit at about $90**. Price keeps falling to $40, then recovers to $70 while the SMA has dropped to $65 → **re-enter at about $70**.
- Buy-and-hold: $100 → $40 → $70, max drawdown **60%**.
- Shield: loses $100 → $90 (10%), sits out the fall, re-enters at $70. It avoided the 90 → 40 leg but missed the 40 → 70 rebound. That missed rebound is the "gives up upside" cost.

#### Interview angle

- **Risk improvement vs return improvement.** A strategy can be worth running purely because it reshapes the return distribution. Recovery maths makes this concrete: avoiding a −60% drawdown saves you from needing +150% to get back to even.
- **Whipsaw.** In a sideways market, price crosses the SMA many times and each round-trip costs fees plus "sold the low, bought the high". A shorter SMA means more whipsaw; that is the whole difference between the 200 and 400 variants.
- **Live/backtest parity.** The comment at [strategy_library.rs:434-440](../AgonTrade_Bot/src/strategy_library.rs#L434-L440) says the live gate and the offline backtest run the *identical* rule. The backtest reads the same `trend_filter_ma_bars` from the bot config ([research.rs:2405-2412](../AgonTrade_Bot/src/research.rs#L2405-L2412)). Many real-world backtests are wrong simply because the backtest code differs from the live code.
- **Why is the Balanced Shield not fund-deployable?** The offline backtest only supports full or cash positions, not fractional ones, so a manager's backtest would not match the bot ([strategy_library.rs:519-522](../AgonTrade_Bot/src/strategy_library.rs#L519-L522)). That is a parity gap, honestly flagged.

---

### 1.3 Trend Rider and the regime-filtered presets

**Config:** [`trend_participation` (:737)](../AgonTrade_Bot/src/strategy_library.rs#L737), [`regime_defensive` (:850)](../AgonTrade_Bot/src/strategy_library.rs#L850), [`balanced_growth` (:880)](../AgonTrade_Bot/src/strategy_library.rs#L880)

These three presets use the regime classifier from [1.1](#11-regime-classification) as an on/off switch. Each one sets which regimes it trades:

| Preset | Bull | Bear | Calm chop | Volatile chop | Validated? |
|---|---|---|---|---|---|
| Trend Rider (`trend_participation`) | ✅ | ❌ | ❌ | ❌ | Yes (drawdown overlay) |
| All-Weather Capital Preserver (`regime_defensive`) | ✅ | ❌ | ✅ | ❌ | Yes |
| Active Balanced Growth (`balanced_growth`) | ✅ | ❌ | ✅ | ✅ | **No**, spot-checks only |

In regimes switched off, the engine stays in cash. They all run `strategy_mode = "adaptive"` (see the sigmoid blend in [1.4](#14-volatility-gated-dip-buyer-mean-reversion)). The Trend Rider also uses vol-target sizing at a 70% annual target.

**Honest result for the Trend Rider:** drawdown reduced on nearly all 35 alts, but it matched or beat buy-and-hold on only 18/35, so it has **no reliable return edge**.

**Interview angle:** this is a *regime-switching* or *meta*-strategy. The key risk is the lagging classifier: by the time a bear regime is confirmed, much of the damage is done. Compare it with the Shield, which reacts to one simple, transparent signal (price vs SMA) instead of three features plus hysteresis.

---

### 1.4 Volatility-Gated Dip Buyer (mean reversion)

**Config:** [`vol_gated_mean_reversion` (strategy_library.rs:704)](../AgonTrade_Bot/src/strategy_library.rs#L704), and the wider variant at [:726](../AgonTrade_Bot/src/strategy_library.rs#L726)
**Signal code:** [`calculate_mean_reversion_strategy` (strategies.rs:664)](../AgonTrade_Bot/src/trading/strategies.rs#L664), mode blend at [strategies.rs:270-310](../AgonTrade_Bot/src/trading/strategies.rs#L270-L310), ADX weighting at [strategies.rs:459-481](../AgonTrade_Bot/src/trading/strategies.rs#L459-L481)

#### Concept

**Mean reversion:** when price moves far from its recent average, bet on it coming back. It works in sideways, noisy markets where moves overshoot and then retrace. It blows up in strong trends, because "buying the dip" in a crash means buying all the way down.

#### In the code

**Deviation signal** ([strategies.rs:664](../AgonTrade_Bot/src/trading/strategies.rs#L664)):

```
deviation = (price − mean_of_last_N) / mean × 100
deviation < −2%  → buy strength  = |deviation| / 2
deviation > +2%  → sell strength = deviation / 2
```

**Mode blend** ([strategies.rs:270-310](../AgonTrade_Bot/src/trading/strategies.rs#L270-L310)): each direction-sensitive indicator (EMA, Bollinger, VWAP, Donchian) can be read two ways. Trend-following says "price above band → buy"; mean reversion says "price above band → sell". The code mixes the two with a weight `blend` between 0 and 1:

| `strategy_mode` | blend |
|---|---|
| `mean_reversion` | 0 (pure mean reversion) |
| `trend_follow` | 1 (pure trend) |
| `adaptive` | `σ((ADX − cutoff)/5)`, a sigmoid |

Why a sigmoid and not a hard switch? A hard switch at ADX = 25 flipped the whole signal direction on every small ADX wobble (buy this bar, sell the next), which the comment calls "measurably catastrophic on DOGE/BNB". The sigmoid makes the transition smooth.

**ADX weighting** ([strategies.rs:459-481](../AgonTrade_Bot/src/trading/strategies.rs#L459-L481)): the config sets `adx_filter_max = 22`. Signal strength is multiplied by `(22 / ADX)` clamped to [0.25, 1.5]. Low ADX (no trend) strengthens the signal and high ADX (strong trend) weakens it.

**Sizing:** inverse-vol with a 20% annual target over 30 bars (see [1.5](#15-volatility-target-position-sizing)).

#### Worked example

20-bar mean = $100, price = $96 → deviation −4% → buy strength = 2.0.
- ADX = 15 → weight = 22/15 = 1.47 → strength ≈ 2.93
- ADX = 40 → weight = 22/40 = 0.55 → strength ≈ 1.10

The same dip produces a much weaker signal during a strong trend.

#### Reported results

28 of 35 alts profitable in at least 4 of 5 unseen walk-forward folds, with costs of at least 25bps. Made money through crashes where holding lost 50–80%. Lags in strong bull markets.

#### ⚠️ Caveats

1. **The name says "volatility-gated" but the gate uses ADX, which is not a volatility measure.** ADX measures trend *strength*. A market can be highly volatile with low ADX (violent chop) or calm with high ADX (a slow, steady trend). In effect, `adx_filter_max = 22` is a "**don't trade when the market is trending**" gate, a chop gate. The catalog text ("buys dips ONLY while volatility is high") describes something the code does not literally do. Either fix the description or be ready to explain the difference. An interviewer reading the code *will* notice.
2. **It is no longer a hard gate.** The old on/off filter was replaced with the soft [0.25, 1.5] multiplier, so signals in trends are scaled down but never fully suppressed. The comment at [strategy_library.rs:14](../AgonTrade_Bot/src/strategy_library.rs#L14) ("engine honours `adx_filter_*`") makes it sound harder than it is.
3. **Why the soft multiplier is still a good choice:** hard thresholds create *cliffs* in the parameter surface, where tiny changes switch off 30% of signals. Results that sit on a cliff are fragile and a classic sign of overfitting. Smooth functions give a smoother, more robust parameter surface.

#### Interview angle

- Why mean reversion fails in trends, and how a regime or ADX filter limits the damage.
- Why smooth transitions beat thresholds (robustness of the parameter surface).
- Be precise: **ADX ≠ volatility**.

---

### 1.5 Volatility-target position sizing

**File:** [vol_targeting.rs](../AgonTrade_Bot/src/trading/vol_targeting.rs). Read the header comment at [lines 1-31](../AgonTrade_Bot/src/trading/vol_targeting.rs#L1-L31); it is a compact lesson in itself.

#### Concept

Instead of investing a fixed dollar amount, invest an amount that makes the position's **risk** constant. When the asset is wild, hold less; when it is calm, hold more.

```
weight   = target_vol / realised_vol        (clamped to [0.01, 5.0])
notional = weight × equity
quantity = notional / price
```

Why it helps:
- Volatility is **persistent** (vol clustering): high-vol periods tend to continue. Volatility is far more predictable than returns.
- Sizing down in high vol reduces exposure exactly when crashes tend to happen.
- Each position contributes similar risk, a single-asset form of *risk parity*.

#### In the code

- `realized_annualized_vol` ([line 73](../AgonTrade_Bot/src/trading/vol_targeting.rs#L73)): std of log returns with **Bessel's correction** (divide by n−1). The lookback is short (about 30 bars), and dividing by n would systematically understate vol, which would oversize positions.
- `vol_targeted_quantity` ([line 111](../AgonTrade_Bot/src/trading/vol_targeting.rs#L111)): applies the formula with clamps.
  - `MIN_WEIGHT = 0.01`: in a vol spike the position would otherwise shrink to dust and the bot would stop trading.
  - `MAX_WEIGHT = 5.0`: in an artificially calm stretch (stuck prices), vol → 0 and weight → ∞. The cap prevents absurd leverage.
- `floor_protected_vol` ([line 157](../AgonTrade_Bot/src/trading/vol_targeting.rs#L157)): when an ML vol *forecast* is available, use `max(forecast, trailing realised vol)`.

#### Worked example

Equity $10,000, target vol 20%:

| Realised vol | Weight | Notional | BTC at $100k |
|---|---|---|---|
| 80% | 0.25 | $2,500 | 0.025 |
| 40% | 0.50 | $5,000 | 0.05 |
| 10% | 2.00 | $20,000 (2× leverage) | 0.20 |

#### Interview angle (very likely topic)

- **Asymmetric risk in `floor_protected_vol`:** underestimating vol makes you *oversize* right into a storm; overestimating vol just means holding a bit less. The two errors cost very different amounts, so the code takes the max of the two estimates. Choosing the estimator by looking at the *loss function*, not just accuracy, is a very quant way to think.
- **Per-position vs portfolio vol targeting.** The header ([lines 26-31](../AgonTrade_Bot/src/trading/vol_targeting.rs#L26-L31)) notes that correlation between bots is ignored. With N uncorrelated bots each targeting σ, portfolio vol is σ·√N; with perfectly correlated bots it is σ·N. A separate exposure cap handles concentration. Proper portfolio vol targeting uses the covariance matrix: `σ_p = √(wᵀΣw)`.
- **Forecasting vol vs forecasting returns.** The rejected list ([1.9](#19-the-rejected-strategies-log)) shows ML could not predict direction (a coin flip) but *could* forecast vol (R² ≈ 0.3). This is a well-known stylised fact: vol is forecastable, returns mostly are not.

---

### 1.6 Funding Fade (market-neutral, non-price signal)

**Files:** [trading/funding_fade.rs](../AgonTrade_Bot/src/trading/funding_fade.rs) (decision logic), [research/ic.rs `align_funding` (:350)](../AgonTrade_Bot/src/research/ic.rs#L350) (z-score), config builder at [strategy_library.rs:808](../AgonTrade_Bot/src/strategy_library.rs#L808)

#### Background: perpetual futures and funding

A **perpetual future** ("perp") is a futures contract with no expiry. To keep its price close to spot, exchanges charge a **funding rate** every 8 hours:
- Perp trades above spot (too many longs) → funding positive → **longs pay shorts**.
- Perp trades below spot (too many shorts) → funding negative → shorts pay longs.

Extreme funding means positioning is **crowded** on one side. Crowded positions tend to unwind: forced liquidations, people taking profit, carry costs. That unwinding pushes price *against* the crowd.

#### Concept

Fade the crowd. When longs are unusually crowded, go short; when shorts are, go long. The signal comes from **positioning**, not price, so it is largely *orthogonal* (uncorrelated) to price-based indicators.

#### In the code

1. **Z-score of funding** ([ic.rs:376-393](../AgonTrade_Bot/src/research/ic.rs#L376-L393)): over the last 30 settlements (about 10 days):
   ```
   z = (current_rate − mean_30) / std_30        (std with n−1)
   ```
   The z-score asks "how unusual is this rate compared with recent history?" rather than looking at the raw level, which shifts over time.
2. **Conviction gate** (`gate_threshold`, [funding_fade.rs:260](../AgonTrade_Bot/src/trading/funding_fade.rs#L260)): trade only if `|z|` ≥ the **median** (0.50 quantile) of historical `|z|`, i.e. the top half of extremity. The threshold uses only past z-scores (no look-ahead). With fewer than 100 samples it returns +∞, so nothing trades ("fail closed").
3. **Decision** (`decide`, [funding_fade.rs:306](../AgonTrade_Bot/src/trading/funding_fade.rs#L306)):
   - Close any position held ≥ 24 hours.
   - If flat and the gate passes: `direction = −sign(z)`.
   - Equal notional per symbol (BTC, ETH), 1× leverage, no overlapping positions per symbol.
4. **P&L** (`paper_pnl`, [funding_fade.rs:220](../AgonTrade_Bot/src/trading/funding_fade.rs#L220)):
   ```
   pnl = direction × (exit/entry − 1) × notional − 0.0010 × notional
   ```
   10bps round-trip taker cost, charged on every trade.

#### Worked example

- BTC funding over the last 30 settlements: mean 0.010%, std 0.005%. Current rate 0.025% → `z = (0.025 − 0.010)/0.005 = 3.0`.
- Historical median `|z|` = 0.8 → 3.0 ≥ 0.8, so the gate passes.
- `direction = −sign(3.0) = −1` → **short** $5,000 of BTC at $100,000.
- 24 hours later BTC is at $98,000:
  `pnl = (−1) × (98,000/100,000 − 1) × 5,000 − 0.001 × 5,000 = (−1)(−0.02)(5,000) − 5 = 100 − 5 = **$95**`.

#### Status (be precise about this)

- Reported: pooled BTC+ETH walk-forward t ≈ 3.36, net Sharpe ≈ 1.15 after 10bps costs.
- **Status is UNCONFIRMED.** Those numbers come from a research harness (`bin/ml_test --fpool`) that has not yet been re-audited. A sibling result from the same harness family, the order-flow imbalance (OFI) divergence filter, was **withdrawn on 2026-08-08** ([funding_fade.rs:26-31](../AgonTrade_Bot/src/trading/funding_fade.rs#L26-L31)). The harness sampled one bar per day at an arbitrary fold boundary; traded continuously, the filter added nothing and was negative on untouched Apr–Jul 2026 data.
- The optional persistence filter is **off by default** for the same reason ([strategy_library.rs:833-843](../AgonTrade_Bot/src/strategy_library.rs#L833-L843)).
- Live orders need an operator flag (`FUNDING_FADE_LIVE_ENABLED`); otherwise it runs as paper.

#### Interview angle

- **Information diversification:** most retail strategies are different transformations of the same price series, so they are highly correlated. A positioning signal adds genuinely new information.
- **The withdrawn OFI result is your best research story.** "We had a t-stat of 2.75 with 6/6 positive folds, audited it from raw data, found it was an artefact of how the harness sampled bars, and withdrew it." Interviewers value this kind of scepticism more than a high Sharpe.
- **Why majors only?** On small alts, funding is noisy and thinly traded, so the z-score is mostly noise.
- **Why does the edge exist at all?** You should always have an economic story: someone is paying you. Here it is the crowded side, through liquidation cascades and the cost of carrying the position.

---

### 1.7 Diversified Book

**Card:** [strategy_library.rs:611](../AgonTrade_Bot/src/strategy_library.rs#L611)

#### Concept

Run three roughly uncorrelated sleeves at about equal capital:

1. **Funding Fade:** direction-agnostic (1.6).
2. **Funding-yield cash-and-carry:** market-neutral. Buy spot and short the perp, collecting funding while price risk cancels out.
3. **Drawdown Shield:** risk-managed long (1.2).

Reported pairwise correlation |ρ| ≤ 0.10. Book Sharpe ≈ 1.0, max drawdown ≈ 22% (vs ≈ 75% for holding), about +14%/yr vs about +34%/yr for holding BTC over the test window.

#### The maths: why diversification raises Sharpe

Take N strategies, each with mean return μ and volatility σ (so Sharpe S = μ/σ), equal weight 1/N, and pairwise correlation ρ.

- Portfolio mean = μ (the average of equal means).
- Portfolio variance = `σ²/N · [1 + (N−1)ρ]`.
- So:

```
Sharpe_portfolio = S · √( N / (1 + (N−1)ρ) )
```

For N = 3:

| Correlation ρ | Sharpe multiplier |
|---|---|
| 0.0 | ×1.73 |
| 0.1 | ×1.58 |
| 0.5 | ×1.22 |
| 1.0 | ×1.00 (no benefit) |

This is the "only free lunch in finance is diversification" result, and you should be able to derive it on a whiteboard.

#### Caveats

- The "Use" button only deploys sleeve 1, the funding fade ([strategy_library.rs:690](../AgonTrade_Bot/src/strategy_library.rs#L690)). Users have to create the other two bots themselves.
- The cash-and-carry backtest understates **basis risk**: the risk that spot and perp prices diverge or that an exchange fails. That is why the card warns against over-weighting it.
- Correlations measured in normal times tend to **rise in crises** (everything sells off together). Stressed correlation is the real risk.
- The fade sleeve's evidence is unconfirmed (see 1.6), which weakens the book's evidence too.

---

### 1.8 Cross-exchange arbitrage

**File:** [AgonTrade_Arbitrage/src/strategy.rs](../AgonTrade_Arbitrage/src/strategy.rs). This `StrategyEngine` runs the **backtest/replay**. The live engine uses `aggregator.rs` with the same logic kept "in lockstep" ([strategy.rs:309-315](../AgonTrade_Arbitrage/src/strategy.rs#L309-L315)).

#### Concept

The same asset sometimes trades at slightly different prices on different exchanges. If exchange B's **bid** (the price you can sell at) is above exchange A's **ask** (the price you can buy at) by more than total costs, buying on A and selling on B at the same moment locks in a profit.

#### In the code

**Order book per symbol** (`SymbolBook`, [line 344](../AgonTrade_Arbitrage/src/strategy.rs#L344)): latest quote per exchange, with bids and asks indexed in `BTreeSet`s, so the best bid and best ask are found in O(log n).

**On each new quote** (`on_market_event`, [line 94](../AgonTrade_Arbitrage/src/strategy.rs#L94)):
1. Reject stale quotes (older than `max_quote_age`).
2. Check both directions: buy on the updating exchange and sell on the best other bid, or the reverse.
3. Keep the candidate with the best net edge.
4. Apply a 500ms per-path cooldown so one spread doesn't fire on every tick.

**`build_opportunity`** ([line 169](../AgonTrade_Arbitrage/src/strategy.rs#L169)) applies the gates in order:

```
gross_spread_bps = (sell_bid − buy_ask) / buy_ask × 10,000
net_edge_bps     = gross − fee_buy − fee_sell
reject if net_edge < min_edge_bps
reject if net_edge < 2 × slippage_bps                (breakeven gate, line 226)
reject if path history fails the success-rate / EV gate (scoring.rs)
size = base_size × edge_multiplier
       → min(size, ask_depth, bid_depth)              (can't trade more than the book holds)
       → round DOWN to the exchange's lot size
reject if notional < exchange minimum order value
```

#### Worked example

- Exchange A ask: $100.00. Exchange B bid: $100.30.
- Gross = (100.30 − 100.00)/100.00 × 10,000 = **30 bps**.
- Fees 7 bps each side → net = 30 − 14 = **16 bps**.
- Slippage tolerance 5 bps per leg → breakeven needs 2 × 5 = 10 bps → 16 ≥ 10 ✅.
- Want 1 BTC, but A shows only 0.4 at the ask → size = 0.4 → rounded down to the lot step.
- Expected profit ≈ 0.4 × $100 × 0.0016 ≈ **$0.064**. Tiny margins like this are why arbitrage is a game of volume, speed and cost.

#### Interview angle

- **Leg risk:** one leg fills and the other doesn't, and suddenly you hold an unhedged position. That is why the code uses IOC (immediate-or-cancel) limit orders priced with a slippage tolerance, and why the breakeven gate uses *2×* slippage.
- **Adverse selection:** the spreads you see are often the ones that are about to disappear, because faster traders are already hitting them. Your fill rate on visible opportunities will be much lower than 100%. That is what `path_stats` / `scoring.rs` tracks.
- **Price-tick quantisation bug** ([line 183-186](../AgonTrade_Arbitrage/src/strategy.rs#L183-L186)): on a $0.10 coin with 2-decimal precision, one tick = 1,000 bps, so integer tick prices produced fake huge spreads. Spreads are now computed from exact decimals.
- **Inventory and transfer costs:** you need balances pre-positioned on both exchanges, and moving funds between them costs time and fees.
- **Known gap** ([line 309-315](../AgonTrade_Arbitrage/src/strategy.rs#L309-L315)): this backtest engine does not charge gas fees, so on-chain (DEX) backtests are optimistic by exactly the gas they never paid. It is stated explicitly in the code, which is the right way to handle a known gap.

---

### 1.9 The rejected-strategies log

**File:** [`rejected_catalog` (strategy_library.rs:151)](../AgonTrade_Bot/src/strategy_library.rs#L151)

This is a list of strategy families that were tested and **rejected**, each with its evidence. For a quant interview this is arguably your **strongest material**, because it shows you understand that most ideas fail and that the job is to find out fast and honestly.

| Rejected idea | What was tested | Why rejected | What it became |
|---|---|---|---|
| Directional indicator timing (EMA/MACD/RSI/Bollinger/Ichimoku) | ~160,000 configs × 8 symbols | No config profitable in a majority of unseen folds; zero passed the deflated-Sharpe guard | Indicators survive as *gates* (when to trade), not as direction signals |
| Cross-sectional momentum | Weekly rotation into the strongest alts | The "+15% edge" came entirely from one fragile parameter cell (one-week continuation, skip = 0) | — |
| Order-flow imbalance (OFI), standalone | Fading or following taker buy/sell imbalance | Real but smaller than taker fees at every holding period | Became a filter on the funding fade, later **withdrawn** (see 1.6) |
| Spot–perp basis | Basis level and momentum | Weaker echo of funding; redundant once funding is in the model | — |
| Macro timing (stocks, DXY, rates, VIX) | FRED series as next-day predictors | Correlations are contemporaneous: macro moves *with* crypto, it doesn't lead it | — |
| ML direction prediction | Gradient-boosted models for next-bar direction | Out-of-sample accuracy is a coin flip | The same pipeline forecasts **volatility** (R² ≈ 0.3) |

#### Concepts these rejections illustrate

- **Data snooping / multiple testing:** with 160k configs, *some* look great by luck. See [2.5](#25-overfitting-defences-deflated-sharpe-psr-bootstrap).
- **Parameter fragility:** a real edge should survive small parameter changes. An edge that exists in only one cell (cross-sectional momentum) is almost certainly noise.
- **Edge vs cost:** a statistically real signal is worthless if it is smaller than trading costs (OFI standalone).
- **Correlation vs prediction:** two series moving together on the same day (macro) does not let you predict tomorrow.
- **Redundancy / marginal information:** a signal must add information beyond what you already use (basis vs funding).
- **IC screen:** the **Information Coefficient** is the correlation between a signal today and the return over the next period. A permutation p-value tests whether it beats chance. Code: [research/ic.rs](../AgonTrade_Bot/src/research/ic.rs).

---

## Part 2: Validation

### 2.0 The validation pipeline

```
 historical candles
        │
        ▼
 ① BACKTEST ─────────── replay the strategy bar by bar, with costs
        │
        ▼
 ② WALK-FORWARD ─────── split time into K chunks; does it work in each?
        │
        ▼
 ③ PARAMETER SEARCH ─── try thousands of configs (CPU or GPU)
        │                  split: in-sample │ out-of-sample │ holdout │ locked
        ▼
 ④ OVERFIT DEFENCES ─── deflated Sharpe + PSR + bootstrap p-value + locked holdout
        │                  "is the winner better than the luckiest of N random configs?"
        ▼
 ⑤ MONTE CARLO ──────── simulate thousands of possible futures → tail risk
```

- ① and ② ask: *did it make money, and in more than one period?*
- ③ and ④ ask: *are we fooling ourselves by picking the best of many tries?*
- ⑤ asks: *given we believe it, how bad could things get?*

The order matters. Monte Carlo on an overfit strategy just puts confidence intervals around a fantasy.

---

### 2.1 The backtest engine

**Main function:** [`run_strategy_backtest_on_klines_inner` (research.rs:2349)](../AgonTrade_Bot/src/research.rs#L2349)
**GPU reference port:** [walk_forward_kernel.rs](../AgonTrade_Bot/src/walk_forward_kernel.rs)

#### What a backtest does

For each bar, in time order:
1. Update indicators with that bar's data.
2. Compute the signal using only information available up to this bar.
3. Apply filters and risk rules (stop-loss, take-profit, trend gate, liquidation).
4. If a trade triggers, fill it at a price that includes costs.
5. Record equity.

At the end, it computes metrics and compares them with buy-and-hold over the same data.

#### The classic backtest pitfalls and how the code handles each

| Pitfall | What goes wrong | How the code handles it |
|---|---|---|
| **Look-ahead bias** | Using data from the future, e.g. today's close to trade at today's open | Filters judge bar `i` on bars `[0..=i]` only ([:2423-2427](../AgonTrade_Bot/src/research.rs#L2423-L2427)). The vol window is pushed at the *end* of each loop iteration, so sizing at bar N sees returns up to N−1 ([:2656-2661](../AgonTrade_Bot/src/research.rs#L2656-L2661)). Trend SMA precomputed with `None` during warm-up |
| **Ignoring costs** | Small edges vanish after fees and slippage | Fill price `price × (1 ± half_spread)` where `half_spread = 0.25 × fee_rate` ([:2472](../AgonTrade_Bot/src/research.rs#L2472)); fee rate charged on notional |
| **Ignoring leverage risk** | Positions get liquidated intra-bar | Liquidation checked against the bar's **low** ([:2729](../AgonTrade_Bot/src/research.rs#L2729)); threshold `1 − 1/leverage`, so 3× liquidates at −33.3% ([:2254](../AgonTrade_Bot/src/research.rs#L2254)) |
| **No benchmark** | "Made 30%" while the market made 80% | Buy-and-hold on the same slice ([:53](../AgonTrade_Bot/src/research.rs#L53)); alpha = strategy − hold |
| **Backtest ≠ live code** | Strategy logic differs between environments | Same trend gate and market-filter evaluator as live ([:2405-2440](../AgonTrade_Bot/src/research.rs#L2405-L2440)); same `EnhancedTradingStrategy` class |
| **Indicator warm-up** | Early bars have garbage indicator values | Gates return `None` and do not trade until enough history exists |
| **Lot / position limits** | Unrealistic sizing | Lot queue capped at `MAX_LOTS`; buys limited to 99% of cash |

#### GPU parity: a strong engineering story

Running 160k configs needs a GPU. [walk_forward_kernel.rs](../AgonTrade_Bot/src/walk_forward_kernel.rs#L1-L34) is a second Rust implementation that the CUDA kernel mirrors line by line. Two parity checks guard it:
- `bin/kernel_parity_check.rs`: this port vs the production engine.
- `scripts/check_gpu_cpu_parity.py`: this port vs the CUDA kernel.

The header lists subtle behaviours that once caused a **71→40 score divergence**: per-indicator exponents, a capped price buffer that silently disables RSI when `ema_long ≥ 50`, how lots are sorted, and so on.

**Interview line:** *"A fast backtester is useless if its winners don't transfer to the real engine. We validated GPU ≡ reference ≡ production with automated parity checks."*

#### ⚠️ Same-bar fill

The signal is computed on bar N's **close**, and the order also fills at bar N's **close** ([:3004](../AgonTrade_Bot/src/research.rs#L3004)). In reality you see the close and only then send an order, which fills a little later, roughly at the next bar's open. On hourly bars the difference is usually small, but it is systematically optimistic for strategies that trade *into* moves (momentum entries), because they get the exact close price.

- **Fix:** fill at `klines[i+1].open` (plus slippage).
- **Defence if you don't fix it:** slippage is modelled with `half_spread`, and for slow strategies (the 400-bar Shield) one bar of delay barely matters. You could quantify it by re-running with a one-bar delay and reporting the difference.

---

### 2.2 Performance metrics

**Code:** [research.rs:3308-3400](../AgonTrade_Bot/src/research.rs#L3308-L3400)

| Metric | Formula | What it tells you | Code |
|---|---|---|---|
| **Sharpe** | mean(r) / std(r) × √(bars/yr) | Return per unit of total volatility | [:3308](../AgonTrade_Bot/src/research.rs#L3308) |
| **Sortino** | mean(r) / downside_dev × √(bars/yr), where downside_dev = √mean(min(r,0)²) | Only penalises *downside* volatility; upside spikes aren't "risk" | [:3345](../AgonTrade_Bot/src/research.rs#L3345) |
| **CAGR** | (final/initial)^(1/years) − 1 | Compound annual growth. **Not reported for windows under ~1 month**, because annualising a few days multiplies noise | [:3377](../AgonTrade_Bot/src/research.rs#L3377) |
| **Calmar** | CAGR / max drawdown | Return per unit of worst pain | [:3395](../AgonTrade_Bot/src/research.rs#L3395) |
| **Max drawdown** | max over t of (peak − equity)/peak | Worst peak-to-trough loss | — |
| **Win rate, profit factor** | wins/trades; gross profit / gross loss | Trade-level shape | — |

#### Worked example: annualising Sharpe

Hourly mean return 0.01%, hourly std 0.5%:
`Sharpe = (0.0001 / 0.005) × √8760 = 0.02 × 93.6 ≈ **1.87**`

#### Interview angle

- **Sharpe assumes roughly normal returns.** Crypto strategies often have negative skew (many small wins, occasional large losses) and fat tails. Two strategies with the same Sharpe can have very different crash risk. That is why you also report Sortino, max drawdown and CVaR, and why the PSR in [2.5](#25-overfitting-defences-deflated-sharpe-psr-bootstrap) corrects for skew and kurtosis.
- **Annualisation assumes independent returns.** If returns are autocorrelated (e.g. a trend strategy), √T scaling misstates annual vol.
- The code uses simple returns for Sharpe, which is standard for portfolio returns, and a risk-free rate of 0.

---

### 2.3 Walk-forward analysis

**Code:** [`run_walk_forward_on_klines` (research.rs:1321)](../AgonTrade_Bot/src/research.rs#L1321), API and verdict in [api/walk_forward.rs](../AgonTrade_Bot/src/api/walk_forward.rs)

#### Concept

A single backtest over four years can look great because one lucky month carried it. Walk-forward analysis asks: **does the edge show up consistently across different periods?**

The textbook version of walk-forward:

```
Rolling:   [ train 1 ][ test 1 ]
                [ train 2 ][ test 2 ]
                     [ train 3 ][ test 3 ]

Anchored:  [ train 1      ][ test 1 ]
           [ train 2            ][ test 2 ]
           [ train 3                  ][ test 3 ]
```

At each step you **re-optimise** parameters on the training window and score on the following test window. The concatenated test results form a genuinely out-of-sample track record. This simulates what you would actually have done in real time: periodically re-tune, then trade.

Why not ordinary k-fold cross-validation? Shuffled folds put future data in the training set when testing on the past. With time series that leaks information, because volatility regimes, trends and autocorrelation span the fold boundaries. The advanced version is **purged and embargoed** cross-validation (López de Prado): drop training samples whose label windows overlap the test fold, and add a gap after it.

#### What the code does

1. Split the candles into K contiguous, equal-length segments (K clamped to 3–12, at least 200 candles each).
2. Run the **same config** on each segment independently, with costs.
3. Per segment: return, buy-and-hold return, alpha, max drawdown, Sharpe, trades.
4. Aggregate into a robustness score ([:1415-1419](../AgonTrade_Bot/src/research.rs#L1415-L1419)):

```
consistency = fraction of segments with positive return
cv          = std(segment returns) / max(|mean return|, 5%)    clamped to [0, 1]
stability   = 1 − cv
robustness  = (0.6 × consistency + 0.4 × stability) × 100
```

The 5% floor in the denominator stops a strategy with a mean near 0 from getting a misleadingly small (or large) coefficient of variation.

5. **Verdict** (`validation_verdict`, [walk_forward.rs:219](../AgonTrade_Bot/src/api/walk_forward.rs#L219)):

| Verdict | Condition |
|---|---|
| **Validated** | beat hold in ≥ 60% of segments **and** mean alpha > 0 **and** robustness ≥ 60 |
| **Promising** | beat hold in ≥ 40% **and** (mean alpha > 0 **or** robustness ≥ 45) |
| **Likely no edge** | mean alpha ≤ 0 **and** beat hold in < 40% |
| **Unvalidated** | anything else |

6. A significance block (`WalkForwardSignificance`) adds a bootstrap p-value on segment alpha with a **fixed seed**, so the same run always reports the same number.

#### Worked example: robustness score

Six segment returns: +8%, −3%, +5%, +12%, +2%, −1%.
- Positive: 4 of 6 → consistency = 0.667.
- Mean = 3.83%; std (population) = 5.15%.
- Denominator = max(3.83, 5) = 5 → cv = 5.15/5 = 1.03 → clamped to 1.0 → stability = 0.
- Robustness = (0.6 × 0.667 + 0.4 × 0) × 100 = **40**.

So even with 4 of 6 positive segments, the large spread of returns gives a low score.

#### ⚠️ Terminology trap

The module doc ([walk_forward.rs:9](../AgonTrade_Bot/src/api/walk_forward.rs#L9)) says this endpoint is "anchored walk-forward (**no parameter re-fitting**)". Strictly, without re-fitting it is a **segmented stability test** (sometimes called time-series cross-period validation), not a walk-forward. "Anchored" normally means the *training* window grows from a fixed start, and here there is no training window at all.

It is still useful. It answers "was one lucky period carrying the result?" But the out-of-sample protection comes from the **parameter search** in [2.4](#24-parameter-search-and-data-splits), not from this endpoint. A strong interview answer: *"Our walk-forward endpoint is really a cross-period stability test with a fixed config. Selection out-of-sample happens in the parameter search, which has train/test splits, a holdout and a locked final block."*

#### Further caveat

If the config being tested was *chosen* by looking at the same history, every segment is in-sample. The segmented test only becomes a real OOS test when the config was fixed before seeing that data.

---

### 2.4 Parameter search and data splits

**Code:** [`rank_one` (param_search_common.rs:85)](../AgonTrade_Bot/src/param_search_common.rs#L85), [`finalize_validation` (:176)](../AgonTrade_Bot/src/param_search_common.rs#L176), random sampler [`sample_config` (walk_forward_kernel.rs:655)](../AgonTrade_Bot/src/walk_forward_kernel.rs#L655), segmenting [`make_segments` (:717)](../AgonTrade_Bot/src/walk_forward_kernel.rs#L717)
**Binaries:** [bin/cpu_param_search.rs](../AgonTrade_Bot/src/bin/cpu_param_search.rs), [bin/gpu_param_search.rs](../AgonTrade_Bot/src/bin/gpu_param_search.rs)

#### Concept

Random search samples thousands of configurations, backtests each one on the same segments, ranks them, and checks the winners on data the search never used.

#### The data layout

```
|◄─────────────────── search data ────────────────────►|◄── locked ──►|
|    train: IS half    |   train: OOS half  |  holdout  |  never used   |
|  (ranking input)     |  (ranking input)   | (reported,|  in ranking;  |
|                      |                    | not ranked)| scored once  |
```

- **IS / OOS halves of train:** the ranking score is `min(IS_robustness, OOS_robustness)` ([:119](../AgonTrade_Bot/src/param_search_common.rs#L119)). Taking the **minimum** rewards configs that work in *both* halves. A config brilliant in one half and poor in the other ranks low. It is a simple but effective defence against configs fitted to one period.
- **Holdout:** the most recent K segments. Reported but **never** used in ranking.
- **Locked holdout:** a final block `[search_n, n_all)`. Only the top-N configs are run on it, once, in `finalize_validation`.

**Why the locked block matters:** every time you look at a dataset and change something because of it, that data becomes partly in-sample. If you look at the holdout, decide the results "look off", tweak and re-run, the holdout is no longer clean. The locked block exists so there is always one honest test left. The discipline is to **look at it once**.

#### The final gate ([:220-226](../AgonTrade_Bot/src/param_search_common.rs#L220-L226))

A config passes only if **all three** hold:

```
1. deflated Sharpe > 0  AND  PSR ≥ confidence (e.g. 0.95)
2. locked-holdout alpha > 0                (if a locked block exists)
3. bootstrap alpha p-value < 1 − confidence (if bootstrap is on)
```

---

### 2.5 Overfitting defences: deflated Sharpe, PSR, bootstrap

**File:** [validation_stats.rs](../AgonTrade_Bot/src/validation_stats.rs). It is only 286 lines; read it in full.

This is the most important section for a quant-research interview.

#### The problem: the maximum of many noisy estimates is biased upward

Imagine 10,000 strategies with **zero real skill**. Each backtest Sharpe is pure noise around 0. The *best* of the 10,000 will still look excellent, purely by luck. If you then report "my best strategy has Sharpe 2", you have mostly measured how many strategies you tried.

This is called **selection bias under multiple testing**, also known as data snooping or "backtest overfitting". It is the main reason why most published backtests fail live.

#### Tool 1: expected maximum Sharpe under the null

`deflated_sharpe` ([line 174](../AgonTrade_Bot/src/validation_stats.rs#L174)), following Bailey & López de Prado, "The Deflated Sharpe Ratio" (2014).

If skill-less trials have Sharpe estimates spread with std σ_SR, the expected best of N is approximately ([line 184-187](../AgonTrade_Bot/src/validation_stats.rs#L184-L187)):

```
E[max SR | no skill] ≈ σ_SR · [ (1−γ)·Φ⁻¹(1 − 1/N) + γ·Φ⁻¹(1 − 1/(N·e)) ]
```

- N = number of trials (configs tested)
- σ_SR = std of Sharpe across **all** trials (measured, not assumed)
- γ ≈ 0.5772 (Euler-Mascheroni constant)
- Φ⁻¹ = inverse standard normal CDF
- This approximates the expected maximum of N standard normal draws, scaled by σ_SR.

How the bracket grows with N:

| N trials | E[max] in units of σ_SR |
|---|---|
| 10 | 1.57 |
| 100 | 2.53 |
| 1,000 | 3.26 |
| 10,000 | 3.86 |
| 160,000 | 4.49 |

It grows slowly (roughly like √(2 ln N)), but it keeps growing. **Every extra config tried raises the bar.** The unit test at [line 261](../AgonTrade_Bot/src/validation_stats.rs#L261) checks exactly this property.

**Worked example:** N = 10,000 trials, σ_SR = 0.5 →
`E[max] = 0.5 × [0.4228 × 3.719 + 0.5772 × 3.964] = 0.5 × 3.861 ≈ **1.93**`.
The winner needs a Sharpe above 1.93 just to beat what pure luck would produce.

**Deflated Sharpe** = observed Sharpe − E[max | no skill]. Positive means the winner beats the luck benchmark.

#### Tool 2: Probabilistic Sharpe Ratio (PSR)

A Sharpe ratio computed from n observations is itself an *estimate* with a standard error. PSR asks: **what is the probability that the true Sharpe exceeds the benchmark SR₀?** ([line 192-198](../AgonTrade_Bot/src/validation_stats.rs#L192-L198))

```
PSR = Φ( (SR − SR₀) · √(n − 1)  /  √(1 − skew·SR + ((kurt − 1)/4)·SR²) )
```

- The denominator is the standard error of the Sharpe estimator under non-normal returns (Mertens, 2002).
- **Negative skew** (rare big losses) increases the denominator, so the same Sharpe is *less* convincing.
- **High kurtosis** (fat tails) increases it too.
- More observations n make the estimate more convincing.
- Code detail ([line 195](../AgonTrade_Bot/src/validation_stats.rs#L195)): the code computes *excess* kurtosis (normal = 0). Kurtosis = excess + 3, so (kurt−1)/4 = (excess+2)/4. Getting this conversion right is a detail an interviewer could check.

**Worked example:** observed segment Sharpe 2.5, SR₀ = 1.93 (from above), n = 6 segments, skew = 0, excess kurtosis = 0:
- Denominator: 1 − 0 + (2/4) × 2.5² = 1 + 3.125 = 4.125 → √4.125 = 2.031
- Statistic: (2.5 − 1.93) × √5 / 2.031 = 0.57 × 2.236 / 2.031 ≈ 0.627
- PSR = Φ(0.627) ≈ **0.73**

Only 73% confidence, below a 95% gate, so this config **fails** even though its Sharpe beats the luck benchmark. With only 6 data points, the estimate is too uncertain.

`passes(confidence)` ([line 158](../AgonTrade_Bot/src/validation_stats.rs#L158)) requires deflated Sharpe > 0 **and** PSR ≥ confidence.

#### Tool 3: bootstrap p-value on alpha

`bootstrap_mean_gt_zero_pvalue` ([line 219](../AgonTrade_Bot/src/validation_stats.rs#L219)).

**Concept:** the **bootstrap** estimates the sampling distribution of a statistic by resampling your own data *with replacement*. It needs no normality assumption (it is non-parametric).

**Procedure:**
1. Take the per-segment alpha values (strategy − hold), e.g. `[+3, −1, +2, +4, −2, +1]`, mean = +1.17%.
2. Draw 6 values at random *with replacement* (some repeat, some are left out) and compute the mean.
3. Repeat thousands of times.
4. p-value = fraction of resampled means ≤ 0.

**Worked example:** for `[+3, −1, +2, +4, −2, +1]`, about **11%** of bootstrap means are ≤ 0 → p ≈ 0.11. That fails a 5% significance level, even though 4 of 6 segments had positive alpha.

The seed is fixed (`StdRng::seed_from_u64`) so results are reproducible.

#### ⚠️ Limitations the code itself admits ([lines 20-25](../AgonTrade_Bot/src/validation_stats.rs#L20-L25))

- Per-trial Sharpe uses only **3–12 segment returns**, not per-bar or per-trade returns. With so few points, PSR and the bootstrap have **low statistical power**: they will often fail real edges and cannot prove an edge exists.
- The strong lever is the **cross-trial deflation**, which uses N in the thousands.
- The i.i.d. bootstrap ignores autocorrelation between segments. A **block bootstrap** (resampling contiguous blocks) would respect time dependence.
- Trials are not independent: similar configs give similar results, so the *effective* number of independent trials is smaller than N, which makes the deflation somewhat conservative. López de Prado suggests clustering trials to estimate the effective N.

Saying these limitations out loud is a strong signal. Knowing the limits of your own statistics is the hallmark of a good researcher.

#### Related ideas worth knowing by name

- **Bonferroni correction:** divide the significance level by the number of tests. Simple and very conservative.
- **False Discovery Rate (Benjamini–Hochberg):** controls the expected fraction of false positives among discoveries instead.
- **Probability of Backtest Overfitting (PBO)** with **Combinatorially Symmetric Cross-Validation (CSCV)**: measures how often the in-sample best config ranks below median out-of-sample.
- **Harvey, Liu & Zhu (2016):** argued that a new factor needs a t-stat above roughly 3, not 2, given how many factors have been tried. Your funding-fade t ≈ 3.36 would clear that bar *if* it survives the re-audit.

---

### 2.6 Monte Carlo simulation

**Code:** [`run_monte_carlo` (api/monte_carlo.rs:1580)](../AgonTrade_Bot/src/api/monte_carlo.rs#L1580), strategy replay [`run_strategy_replay_mc` (research.rs:4292)](../AgonTrade_Bot/src/research.rs#L4292), path generator [`synthesize_ohlc_path` (research.rs:4219)](../AgonTrade_Bot/src/research.rs#L4219), fat-tail sampler [`student_t_sample` (research.rs:4168)](../AgonTrade_Bot/src/research.rs#L4168), tail risk [`var_cvar_on_finals` (research.rs:4366)](../AgonTrade_Bot/src/research.rs#L4366)

#### Concept

A backtest shows **one** path, the one history happened to take. That single path could have been lucky or unlucky. Monte Carlo generates thousands of *plausible* alternative paths from a statistical model and looks at the **distribution** of outcomes: median result, chance of losing money, and especially the bad tail.

#### Two modes

| Mode | What is simulated | Cost | Use |
|---|---|---|---|
| **Stochastic** (default) | The equity curve directly, as GBM calibrated on history | Cheap | Quick risk ranges |
| **Strategy replay** | Synthetic OHLC *price* paths; the **real strategy** runs on each path | Expensive | How the actual strategy logic behaves on unseen paths |

#### The model, step by step

**1. Geometric Brownian motion (GBM) with log returns**

```
balance_{t+1} = balance_t × exp(μ + σ·z)
```

with μ and σ calibrated from historical **log** returns.

Why not `balance × (1 + r)` with simple-return mean and std? Compounding the arithmetic mean overstates growth by about σ²/2 (volatility drag, see [Part 0](#volatility-drag-arithmetic-vs-geometric-mean)). The comment at [monte_carlo.rs:1567-1569](../AgonTrade_Bot/src/api/monte_carlo.rs#L1567-L1569) explains that the earlier version had exactly this upward bias.

**2. Fat tails with Student-t shocks**

`z` is drawn from a Student-t distribution with 4 degrees of freedom instead of a normal ([research.rs:4168](../AgonTrade_Bot/src/research.rs#L4168)):

- Generate t = Z / √(χ²_df / df), where Z is standard normal and χ²_df is a sum of df squared normals.
- A Student-t with df degrees of freedom has variance df/(df−2). For df = 4 that is 2, so the code divides by √2 to get **unit variance**. That way σ still means "the std of the per-step return", and only the *shape* changes.
- **Why:** crypto returns have far more extreme moves than a normal predicts. Under a normal distribution a 5σ day is about a once-in-14,000-years event; in crypto it happens several times a decade. A normal-based Monte Carlo would badly underestimate crash probability.

**3. Discrete costs**

Each step, a trade happens with probability `trades_per_step` (a Bernoulli draw), and each trade deducts the full cost rate plus any gas fee. Real costs arrive in lumps, not as a smooth drag.

**4. Funding every 8 hours**

Funding accumulates per step and is charged when an 8h boundary is crossed, which matches how perps actually charge.

**5. Parallel execution**

Paths are independent, so they run in parallel with Rayon and one RNG per thread (an "embarrassingly parallel" problem).

#### Outputs

- Distribution of final balances: mean, std, min, max, histogram
- Probability of profit (fraction of paths ending above the initial balance)
- Max drawdown per path → median (p50) and p95 drawdown
- Sharpe, annualised by steps per year
- **VaR and CVaR** at 95% and 99%

#### VaR vs CVaR

- **VaR 95% (Value at Risk):** the loss threshold that is exceeded in only 5% of paths. "95% of the time, you lose no more than X."
- **CVaR 95% (Conditional VaR, also called Expected Shortfall):** the **average** loss within that worst 5%. "When things go badly, this is how bad on average."

**Worked example:** 1,000 paths, sorted by return. The 50th-worst return is −18% → **VaR₉₅ = 18%**. The average of the worst 50 returns is −26% → **CVaR₉₅ = 26%**.

**Why CVaR is better:** VaR says nothing about how bad the tail is beyond the threshold. Two strategies can have the same VaR while one hides a −90% tail. CVaR is also a **coherent** risk measure (it satisfies *subadditivity*: combining two portfolios never increases measured risk). VaR is not coherent, so it can penalise diversification. Basel III moved bank market-risk capital from VaR to Expected Shortfall for this reason.

#### ⚠️ Limitations to state proactively

1. **Shocks are i.i.d. (independent, identically distributed).** Real markets show **volatility clustering**: calm stretches and storm stretches. Constant-σ GBM never produces a run of crash days, so it still underestimates tail risk even with fat tails. Fixes:
   - **Block bootstrap:** resample contiguous blocks of real historical returns, preserving clustering and autocorrelation inside each block.
   - **GARCH(1,1):** `σ²_t = ω + α·r²_{t−1} + β·σ²_{t−1}`, so volatility responds to recent shocks.
2. **Monte Carlo adds no new information.** It is only as good as its calibration (μ, σ, tail shape from history). If the backtest edge was overfit, μ is overstated and Monte Carlo just puts tidy confidence bands around a fantasy. That is why it comes *after* the overfitting defences.
3. **Strategy replay uses the asset's μ and σ** ([monte_carlo.rs:1056](../AgonTrade_Bot/src/api/monte_carlo.rs#L1056)). Synthetic random-walk paths contain **no** real mean reversion, momentum or regime structure. A strategy that exploits those patterns will look worse on these paths than on real data. Read strategy replay as a **stress test** of how the logic handles random paths, not as an estimate of expected return.
4. **No parameter uncertainty.** μ and σ are treated as known. In reality they are estimates; a fuller approach draws them from their own uncertainty distribution on each path.

---

## Part 3: Interview preparation

### 3.1 Known weak spots and how to talk about them

Fix these before interviews, or at least prepare an answer:

| # | Weak spot | Where | Fix | Talking point if not fixed |
|---|---|---|---|---|
| 1 | Same-bar close fills | [research.rs:3004](../AgonTrade_Bot/src/research.rs#L3004) | Fill at the next bar's open | Slippage is modelled; slow strategies barely affected; quantify with a one-bar-delay rerun |
| 2 | "Vol-gated" strategy is gated on ADX (trend strength), not volatility | [strategy_library.rs:704](../AgonTrade_Bot/src/strategy_library.rs#L704), [strategies.rs:459](../AgonTrade_Bot/src/trading/strategies.rs#L459) | Rename or document as a chop / low-trend gate, or add a real vol gate | "ADX measures trend strength, not vol; the gate keeps mean reversion out of trends" |
| 3 | Walk-forward endpoint doesn't re-fit | [api/walk_forward.rs:9](../AgonTrade_Bot/src/api/walk_forward.rs#L9) | Call it a stability test, or add re-fitting | "Selection OOS happens in the parameter search" |
| 4 | Monte Carlo shocks are i.i.d. | [monte_carlo.rs:1580](../AgonTrade_Bot/src/api/monte_carlo.rs#L1580) | Add a block-bootstrap mode | "Student-t covers fat tails but not clustering; block bootstrap is next" |
| 5 | Low-power PSR / bootstrap (3–12 segments) | [validation_stats.rs:20](../AgonTrade_Bot/src/validation_stats.rs#L20) | Use per-bar or per-trade returns | "The cross-trial deflation is the strong lever" |
| 6 | Survivorship bias in the 35-alt universe? | (check the data) | Include delisted coins | Know the answer before you're asked |
| 7 | Funding-fade evidence unconfirmed | [funding_fade.rs:26](../AgonTrade_Bot/src/trading/funding_fade.rs#L26) | Finish the execution-faithful re-audit | "We withdrew a sibling result after an audit; this one is pending the same audit" |
| 8 | Arbitrage backtest ignores gas | [Arbitrage strategy.rs:309](../AgonTrade_Arbitrage/src/strategy.rs#L309) | Pass a gas map into `StrategyEngine` | "Documented explicitly; CEX backtests unaffected" |

### 3.2 Likely questions with model answers

**Q: How do you know your strategies aren't overfit?**
Layers of defence: (1) few free parameters, since strategies are thin configs over a small set of building blocks; (2) a ranking score that requires performance in both halves of the training data; (3) a holdout never used in ranking; (4) a locked final block scored once; (5) a deflated-Sharpe haircut for the number of configs tried; (6) a bootstrap p-value on alpha. Proof that it bites: 160k indicator configs were tested and **zero** passed, so none shipped.

**Q: What is the deflated Sharpe ratio?**
The best Sharpe from N trials is biased upward even with no skill. Estimate the expected maximum Sharpe of N skill-less trials from the dispersion of all trials' Sharpes, then require the winner to beat that. The PSR adds the probability of beating it given sample size, skew and kurtosis.

**Q: Walk-forward vs cross-validation?**
k-fold CV shuffles data, so the training set contains the future relative to the test fold, which leaks information in time series. Walk-forward always trains on the past and tests on the future. Purged and embargoed CV is the rigorous version for overlapping labels.

**Q: Why is Sharpe misleading in crypto?**
It assumes roughly normal, independent returns. Crypto has fat tails and often negative skew, so equal Sharpes can hide very different crash risks. Use Sortino, max drawdown, CVaR and PSR as well.

**Q: Why log returns in the Monte Carlo?**
They add up across time, and compounding the arithmetic mean of simple returns overstates growth by about σ²/2 (volatility drag).

**Q: VaR vs CVaR?**
VaR is a threshold; CVaR is the average beyond the threshold. CVaR describes the tail itself and is coherent (subadditive), so it does not penalise diversification.

**Q: Why does volatility targeting work?**
Volatility clusters and is forecastable, while returns mostly aren't. Scaling down in high vol cuts exposure when crashes are most likely and equalises risk contribution. Cap the leverage, and prefer overestimating vol to underestimating it because the costs of the two errors are asymmetric.

**Q: Explain your best strategy.**
Lead with the Diversified Book or the Drawdown Shield, *not* a return number. For example: "The Shield doesn't beat buy-and-hold in a bull market and doesn't improve Sharpe. What it does is cut median max drawdown from about 67% to 39% across 35 coins, net of fees, validated walk-forward. Its value is in the shape of the return distribution." Honesty about limitations is the signal interviewers look for.

**Q: What is survivorship bias?**
Testing only on assets that still exist today. Delisted coins are often the ones that went to zero, so leaving them out inflates results, especially for dip-buying strategies.

**Q: Tell me about a time your research was wrong.**
The OFI divergence filter: t-stat 2.75, 6/6 positive folds. A re-audit from raw CSVs showed the result came from the harness sampling one bar per day at an arbitrary fold boundary. Traded continuously it added nothing and was negative on untouched recent data, so it was withdrawn and documented.

**Q: Where does the funding-fade edge come from economically?**
Extreme funding means crowded positioning. The crowded side pays carry and is exposed to liquidation cascades; its unwinding pushes price against it. You are paid for providing the other side when positioning is extreme.

**Q: Why do arbitrage opportunities you see disappear before you fill?**
Adverse selection and latency: faster participants take the best spreads first, so the opportunities that are still visible when you arrive are disproportionately ones that won't fill. Track the fill rate per path and include the miss cost in expected value.

### 3.3 A two-minute project pitch

> I built AgonTrade, a crypto trading platform in Rust with a directional bot engine and a cross-exchange arbitrage engine. The part I'm proudest of is the research process. Strategies are thin configurations over a few validated building blocks: a regime classifier, a slow trend gate, mean-reversion signals and inverse-volatility sizing. Every candidate goes through segmented out-of-sample testing, a parameter search with a locked holdout, and a deflated-Sharpe correction for the number of configurations tried. That process rejected most ideas: 160,000 indicator configs, cross-sectional momentum, macro timing and ML direction prediction all failed and are published with the evidence. What survived is mostly *risk-shaping*, not return-boosting. For example, a trend filter cuts median drawdown from about 67% to 39% across 35 coins. I also built a GPU backtester with automated parity checks against the production engine, and I withdrew one of our own results after an audit showed it was an artefact of the research harness.

---

## Appendix: Glossary

| Term | Meaning |
|---|---|
| **ADX** | Average Directional Index; trend strength from 0 to 100, direction-agnostic |
| **Alpha** | Here: strategy return − buy-and-hold return over the same period |
| **Annualisation** | Scaling a per-bar statistic to a yearly one; mean × bars/yr, std × √(bars/yr) |
| **Basis** | Difference between perp/futures price and spot price |
| **Bessel's correction** | Dividing by n−1 instead of n for an unbiased sample variance |
| **Bootstrap** | Resampling your data with replacement to estimate a statistic's distribution |
| **Block bootstrap** | Bootstrap of contiguous blocks, preserving time dependence |
| **bps** | Basis points; 1 bp = 0.01% |
| **CAGR** | Compound annual growth rate |
| **Calmar ratio** | CAGR / max drawdown |
| **Cash-and-carry** | Long spot + short perp; collects funding while price risk cancels |
| **CVaR / Expected Shortfall** | Average loss in the worst (1−p) fraction of outcomes |
| **Deflated Sharpe** | Sharpe minus the expected best Sharpe of N skill-less trials |
| **Drawdown** | Fall from the running peak, as a fraction of the peak |
| **Fat tails / kurtosis** | Extreme outcomes more frequent than a normal distribution predicts |
| **Funding rate** | Periodic payment between longs and shorts that keeps perp prices near spot |
| **GARCH** | Volatility model where today's variance depends on recent shocks and variance |
| **GBM** | Geometric Brownian motion; log price follows a random walk with drift |
| **Hysteresis** | Requiring a condition to persist before switching state, to avoid flip-flopping |
| **IC (Information Coefficient)** | Correlation between a signal and the next period's return |
| **IOC order** | Immediate-or-cancel: fill what you can now, cancel the rest |
| **IS / OOS** | In-sample (used for design) / out-of-sample (unseen) |
| **Leg risk** | In arbitrage, one side fills and the other doesn't |
| **Log return** | ln(P₁/P₀); additive across time |
| **Look-ahead bias** | Using information that was not available at decision time |
| **Mean reversion** | Betting that price returns to its average after deviating |
| **Momentum / trend following** | Betting that recent direction continues |
| **Multiple testing** | Testing many hypotheses inflates the chance that one looks significant by luck |
| **Perpetual future (perp)** | Futures contract without expiry, kept near spot by funding |
| **PSR** | Probabilistic Sharpe Ratio; probability the true Sharpe beats a benchmark |
| **Regime** | A persistent market state (trend, chop, high or low vol) |
| **Risk parity** | Sizing positions so each contributes equal risk |
| **Sharpe ratio** | Mean excess return / std of returns, annualised |
| **Skew** | Asymmetry of the return distribution; negative = rare large losses |
| **Slippage** | Difference between expected and actual fill price |
| **SMA** | Simple moving average |
| **Sortino ratio** | Like Sharpe but divides by downside deviation only |
| **Student-t distribution** | Fat-tailed distribution; lower degrees of freedom means fatter tails |
| **Survivorship bias** | Testing only on assets that survived to today |
| **VaR** | Value at Risk; the loss threshold exceeded with probability (1−p) |
| **Vol clustering** | High-volatility periods tend to follow high-volatility periods |
| **Vol targeting** | Position size = target vol / realised vol × equity |
| **Volatility drag** | Compound growth ≈ arithmetic mean − σ²/2 |
| **Walk-forward** | Repeatedly train on the past, test on the next unseen window |
| **Whipsaw** | Repeated losing entries and exits as price oscillates around a signal level |
| **z-score** | (value − mean) / std; how many standard deviations from normal |
