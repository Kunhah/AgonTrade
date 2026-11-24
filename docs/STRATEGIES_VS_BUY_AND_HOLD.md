# Can a strategy beat buy-and-hold? A tested answer

*Study date: 2026-11-22. Code and raw output: [scripts/research/buy_and_hold_study/](../scripts/research/buy_and_hold_study/).*

This study started from two online discussions:

1. Comments claiming that momentum strategies and "constant-fraction rebalancing" beat buy-and-hold in the long run.
2. A thread arguing about whether anyone (hedge funds, Buffett, WallStreetBets traders) really beats the market, or whether it's all luck.

We backtested every strategy mentioned on two very different markets. Then we tried to break the results with walk-forward testing, Monte Carlo simulation, permutation tests and an overfitting test.

---

## TL;DR

1. **Once parameters are chosen without hindsight, no strategy here reliably earned more money than buy-and-hold.** Every "winning" backtest shrank once parameters had to be chosen using only past data.
2. **What did hold up was smaller losses.** A rebalanced stock/bond mix and trend-following cut the worst drawdown roughly in half (stocks: −78% → −30% to −45%) in almost every test, usually at the cost of 1–2% a year in return. That's a real benefit, just not "beating the market."
3. **Rebalancing only beats buy-and-hold for assets that grow at similar rates.** When one asset grows much faster, rebalancing keeps selling the winner and loses. That's why rebalancing a basket of 30 cryptocurrencies did terribly.
4. **Momentum in crypto picks better coins than random selection, but it still lost to just holding Bitcoin.** Its results also swing from −9% to +13% a year depending only on which weekday you rebalance, which means it's mostly noise.
5. **Telling skill from luck takes decades.** The best-looking edge here would need about 50 years of data to be statistically convincing. That explains why fund managers who beat the market rarely keep doing it.
6. **Leverage turns a good asset into a likely wipeout.** 2× Bitcoin lost 36% over a period when 1× Bitcoin gained 49%. 3× NASDAQ suffered a −90% drawdown in 96% of simulated histories.
7. **For ordinary investors, the savings rate and fees matter more than strategy.** Saving 50% more beats earning an extra 1% a year by more than 2 to 1, and a 1% annual fee costs about 17% of final wealth over 30 years.

**Part 2 (sections 11–17)** repeats the strictest academic test of this question (Dichtl 2018, about 4,100 strategies with a correction for testing many strategies) on 50 years of NASDAQ and 4 years of crypto. It also covers the rules from a popular "trend-following beats holding crypto" article and a "wait 2–3 days before switching" filter. Results:

8. **Nothing survived the multiple-testing correction.** That covers 4,095 calendar rules, 18 trend rules and 6 interest-rate models on stocks, and 270 rules on crypto. Each time, the best rule looked good on its own, but no better than the best of hundreds of random rules would look by luck.
9. **The paper's own winning rules lost to buy-and-hold after the paper was published.** From 2015 to 2026, its best moving-average rules made 10.6–12.3% a year against 16.5% for buy-and-hold on NASDAQ, and lost on the S&P 500 too.
10. **Lower drawdowns held up again, everywhere.** All 144 crypto trend rules had a smaller worst loss than holding the coin basket, and 33 of 35 coins had smaller drawdowns with a simple 50-day rule.
11. **"Wait 2–3 days before switching" is a small, fairly consistent improvement** (it raised Sharpe in 32 of 41 rules and cut trades by a third). It's worth keeping as a design idea, but it isn't an edge on its own.

**Part 3 (sections 18–22)** turns this into a product rule: users only see strategies that pass a three-test "publication gate" for drawdown protection.

12. **Two presets pass and are shown: Drawdown Shield and Balanced Shield.** Replayed exactly as the live bot runs them on 35 coins, each had a smaller worst loss than holding on 86–91% of coins. Each also timed its exits better than random timing with the same trades. Neither beats holding on return; the Drawdown Shield lost money on Bitcoin while holding made 12% a year.
13. **Everything else is hidden.** That covers the Fast Shield, which failed, and every preset the replay can't reproduce exactly. The rule is enforced in one place for the picker, the AI strategist, the badges and the beginner quiz. Existing bots keep running.
14. **Round 2 (section 23) adds three composite-bot presets and keeps the grid bot hidden.** The new composite bot, and its breakout and bull-market signals run on their own, passed all three tests. The breakout signal had the best Sharpe of anything tested (0.30 vs 0.11 for holding). The grid bot's smaller losses came only from holding little of the coin, which random timing matches, so it failed. Nothing beats holding a rising Bitcoin.
15. **Round 3 (section 24) tested Part 1's daily 50/100/200-day trend rules on all 35 coins. All failed on timing.** Their smaller losses came from spending most of the time in cash, which random timing matches. Part 1's big Bitcoin win (30% vs 10.5% a year) depended on the window starting just before the 2022 crash; starting after it, the 200-day rule roughly tied holding (33.1% vs 33.8%). Counting all 15 tests also pushed Bull-Market Only over the bar, so users now see four strategies.

**Part 4 (section 25)** tests whether the two market-neutral bots make money:

16. **Neither passes the profit test.** Funding Fade made about 16% a year on BTC+ETH, but not significantly (p = 0.20), it lost money at double fees, and its worst drawdown was 59%. It profits in bear and high-volatility markets and loses in calm bull markets. The earlier t ≈ 3.36 was not reproduced. Cash-and-Carry *as built* loses about 20% a year, because it exits and re-enters every time funding crosses zero (about 170 times a year). Holding the carry permanently earns a steady ~3% a year, less than cash. The bots' own simulations miss these costs, and the public "ratified edge" claims have been corrected.

---

## 1. How to read the numbers

| Term | Plain meaning |
|---|---|
| **Buy & hold (B&H)** | Buy once and never trade. The benchmark everything is compared against. |
| **CAGR** | Compound annual growth rate: the steady yearly return that would turn your start value into your end value. This is what your bank balance actually experiences. |
| **Vol (volatility)** | How violently the value swings, per year. Stocks ≈ 20%; Bitcoin ≈ 50%. |
| **Sharpe ratio** | Return earned per unit of risk taken. Higher means a better ride for the same reward. Stocks ≈ 0.4. |
| **Max drawdown (MaxDD)** | The worst fall from a peak to a later low. −50% means at some point you'd lost half your money. |
| **Turnover** | How much of the portfolio is traded per year. 1.0 = the whole portfolio once. More turnover means more costs. |
| **In-sample / out-of-sample** | In-sample = the data used to design or tune a strategy. Out-of-sample = data the strategy has never seen. Only out-of-sample results count. |
| **p-value** | Roughly: "if this were pure luck, how often would we see a result this good?" Below 0.05 is the usual (weak) bar. |

**Why "average return" and "CAGR" differ (volatility drag).** If you gain 50% and then lose 50%, the average return is 0%, but you're down 25%. The bigger the swings, the bigger this gap. A useful approximation:

> CAGR ≈ average return − ½ × volatility²

This one formula explains most of what follows. Rebalancing, trend-following and leverage all succeed or fail mainly through their effect on volatility.

---

## 2. Data and method

| | Stocks & bonds | Crypto |
|---|---|---|
| Period | 1976-07 → 2026-06 (50 years) | 2022-01 → 2026-03 (4 years); results measured from 2022-04-02 |
| Assets | NASDAQ Composite (FRED, **price only, no dividends**), 10-year US Treasury (total return rebuilt from FRED daily yields), cash (2-year Treasury yield as proxy) | 35 Binance spot pairs (daily closes from 5-minute bars), 30 of them listed for the whole period |
| Trading cost | 0.05% per side | 0.10% per side |
| Signals | Decided at the close, traded at that close, earning the next day's return onward (no look-ahead) | Same. The BTC trend signal uses Coinbase BTC history from before 2022 so it has no warm-up gap. |

All strategies in a market start on the same day. Costs are charged on every trade.

**Sanity check:** the rebuilt 10-year bond returned 6.4% a year from 1976 to 2026, in line with published Treasury index returns.

---

## 3. The strategies, explained

### 3.1 Buy and hold

**What:** buy once, never touch it.

**Variants tested:**
- 100% NASDAQ
- 60% stocks / 40% bonds left to drift (it gradually becomes mostly stocks as stocks outgrow bonds)
- 100% BTC and 100% ETH
- An equal-weight basket of 30 coins

**Why it's hard to beat:** it has zero trading costs and zero decisions to get wrong, and it automatically lets winners grow into a bigger share of the portfolio. A market-cap index fund is exactly this.

### 3.2 Constant-mix rebalancing ("constant-fraction", "Shannon's demon")

**What:** decide fixed weights (say 60% stocks / 40% bonds) and periodically trade back to them. If stocks rose, you sell some stocks and buy bonds, and the reverse after a fall. It's an automatic "buy low, sell high."

**Why it can beat buy-and-hold: Shannon's demon.**
- Take an asset that doubles or halves each period with 50/50 odds.
- Held alone, it goes nowhere: ×2 then ×½ is ×1.
- Hold 50% of it plus 50% cash and rebalance every period:
  - the portfolio does ×1.5 when the asset doubles
  - and ×0.75 when it halves
  - together that's ×1.125 per two periods, about **+6% growth per period from an asset that goes nowhere.**

Rebalancing harvests the swings. Formally, it lowers the portfolio's volatility more than it lowers its average return, so the volatility drag shrinks.

**Why it can lose:** it always sells whatever has been going up.
- If two assets have similar long-run growth, that's profitable.
- If one asset grows much faster (stocks vs bonds, Bitcoin vs a dying altcoin), rebalancing keeps cutting your best position and feeding your worst. Buy-and-hold lets the winner take over, and wins.

**The academic claim in the original comment** (Cover's "universal portfolio", Kelly criterion literature) is narrower than it sounds. It guarantees you'll eventually keep up with the **best fixed mix chosen in hindsight**. It doesn't promise to beat the market.

**Variants tested:**
- 60/40 stocks/bonds rebalanced monthly, quarterly or yearly
- 50% BTC / 50% cash
- 50% BTC / 50% ETH
- Equal-weight 30 coins rebalanced daily, weekly or monthly

### 3.3 Trend-following (moving-average filter)

**What:** hold the asset only while its price is above its average price over the last *N* periods. Otherwise hold cash (or bonds).
- Stocks: 10-month average, checked monthly. This is the well-known "Faber" rule.
- Crypto: 50-, 100- or 200-day average, checked daily.

**Intuition:** big crashes (2000–02, 2008, 2022) unfold over many months. A price below its long-run average is a crude "we're in a downtrend" alarm that gets you out before most of the damage.

**Why it can lose:**
- In steady bull markets it gets shaken out by short dips ("whipsaws") and buys back higher.
- It also misses the sharp rebounds that start while the price is still below the average.

It's insurance: it pays off in long bear markets and costs you in good times.

### 3.4 Time-series momentum

**What:** a close cousin of trend-following. Hold the asset if its return over the last *N* months beat cash; otherwise hold cash. Tested with a 12-month lookback, plus 1–12 months in the walk-forward.

**Intuition:** an asset that has been rising tends to keep rising for a while (documented by Moskowitz, Ooi & Pedersen, 2012, across many markets).

### 3.5 Cross-sectional momentum ("buy the winners")

**What:** every week, rank all coins by their return over the last *N* days (30 or 90), and hold the top 5 equally. For comparison, we also tested holding the bottom 5 (the "losers").

**Intuition:** this is the classic momentum effect (Jegadeesh & Titman, 1993). Recent relative winners keep outperforming recent losers for 3–12 months, in stocks across many countries and decades.

**Known dangers:**
- Very high trading costs.
- Rare but brutal "momentum crashes," where beaten-down losers rebound violently. In 1932 and 2009 the long-short version lost 70–80%.

### 3.6 Leverage

**What:** borrow to hold more than 100% of an asset, re-adjusting daily. 2× means $2 of exposure per $1 of your money. Leveraged ETFs and perpetual futures do this.

**Why it's tempting:** 2× leverage doubles the *average* return.

**Why it's dangerous:** it also doubles volatility, and the drag grows with volatility *squared*. So drag at 2× is 4× larger and at 3× it's 9× larger. Past a certain point (the **Kelly-optimal** leverage), more leverage *reduces* long-run growth. A single bad stretch can wipe you out, and you can't recover from zero.

---

## 4. Backtest results (full period, fixed parameters)

### 4.1 Stocks & bonds, 1976–2026

| Strategy | CAGR | Vol | Sharpe | Max drawdown | ×money | Turnover/yr |
|---|---|---|---|---|---|---|
| **Buy & hold 100% NASDAQ** | **11.9%** | 20.9% | 0.41 | −78% | 278× | 0.02 |
| 60/40 buy & hold (never rebalanced) | 10.9% | 16.2% | 0.41 | −67% | 176× | 0.02 |
| 60/40 rebalanced monthly | 10.3% | 12.5% | 0.45 | −51% | 136× | 0.29 |
| 60/40 rebalanced quarterly | 10.5% | 12.4% | 0.47 | −49% | 150× | 0.20 |
| 60/40 rebalanced yearly | 10.6% | 12.2% | 0.48 | −48% | 152× | 0.11 |
| Trend 10-month average, else cash | 11.1% | 15.2% | 0.44 | −48% | 193× | 3.3 |
| **Trend 10-month average, else bonds** | **13.0%** | 15.9% | **0.54** | **−44%** | 448× | 3.3 |
| Time-series momentum 12m, else cash | 9.7% | 16.0% | 0.35 | −49% | 101× | 2.5 |

**CAGR by decade:**

| Strategy | 1976–79 | 1980s | 1990s | 2000s | 2010s | 2020s |
|---|---|---|---|---|---|---|
| Buy & hold NASDAQ | 15.6% | 11.8% | **24.3%** | −5.8% | **14.6%** | **17.2%** |
| 60/40 rebalanced yearly | 11.0% | 12.6% | 18.5% | 1.0% | 10.7% | 10.5% |
| Trend, else cash | 8.5% | 11.9% | 20.8% | 2.9% | 8.9% | 12.8% |
| Trend, else bonds | 10.4% | **16.2%** | 21.5% | **6.7%** | 10.2% | 10.5% |

**Total loss during the three big crashes:**

| Strategy | Dot-com 2000–02 | Financial crisis 2007–09 | 2022 bear |
|---|---|---|---|
| Buy & hold NASDAQ | −72% | −44% | −33% |
| 60/40 rebalanced yearly | −42% | −19% | −26% |
| Trend, else cash | −44% | −11% | **−6%** |
| Trend, else bonds | **−31%** | **−2%** | −22% |

**Reading:**
- Buy-and-hold won in strong decades (1990s, 2010s, 2020s).
- Defensive strategies won in the lost decade (2000s).
- "Trend, else bonds" looks best overall, but it was riding the huge 1981–2020 bond bull market. In the 2010s and 2020s it trailed buy-and-hold.

### 4.2 Crypto, 2022-04 → 2026-03

| Strategy | CAGR | Vol | Sharpe | Max drawdown | ×money | Turnover/yr |
|---|---|---|---|---|---|---|
| **BTC buy & hold** | 10.5% | 51% | 0.45 | −66% | 1.49× | — |
| ETH buy & hold | −11.6% | 70% | 0.17 | −72% | 0.61× | — |
| Equal-weight 30 coins, buy & hold | −15.2% | 69% | 0.11 | −75% | 0.52× | — |
| Equal-weight 30 coins, rebalanced monthly | −21.5% | 74% | 0.05 | −78% | 0.38× | 1.7 |
| Equal-weight 30 coins, rebalanced weekly | −22.5% | 74% | 0.03 | −78% | 0.36× | 2.9 |
| Equal-weight 30 coins, rebalanced daily | −22.5% | 74% | 0.03 | −78% | 0.36× | 6.8 |
| 50% BTC / 50% cash, buy & hold | 5.6% | 26% | 0.34 | −36% | 1.25× | — |
| **50% BTC / 50% cash, rebalanced weekly** | 8.2% | 25% | 0.44 | −40% | 1.37× | 0.8 |
| 50% BTC / 50% ETH, buy & hold | 1.2% | 55% | 0.30 | −67% | 1.05× | — |
| 50% BTC / 50% ETH, rebalanced weekly | 0.7% | 58% | 0.30 | −67% | 1.03× | 1.3 |
| Momentum: top 5 by 30-day return | −6.6% | 82% | 0.33 | −86% | 0.76× | 40 |
| Momentum: top 5 by 90-day return | −6.4% | 79% | 0.31 | −81% | 0.77× | 24 |
| Momentum: bottom 5 by 30-day return (losers) | −47.2% | 86% | −0.30 | −93% | 0.08× | 48 |
| Trend: BTC above 50-day average, else cash | 22.9% | 34% | 0.78 | −43% | 2.28× | 21 |
| Trend: BTC above 100-day average, else cash | 23.3% | 34% | 0.79 | −36% | 2.32× | 15 |
| **Trend: BTC above 200-day average, else cash** | **30.8%** | 36% | **0.93** | **−32%** | 2.93× | 8 |

**Reading:**
- **Shannon's demon worked exactly where theory says it should.** One volatile asset plus cash (50/50 BTC/cash) gained +2.6% a year from rebalancing.
- **It failed exactly where theory says it should fail.** Rebalancing a 30-coin basket, where most altcoins bled value against BTC, lost about 7% a year compared with not rebalancing.
- **Momentum picked winners relative to losers (a 40-point gap) but lost to BTC.**
- **Trend-following looks spectacular, but it comes almost entirely from sitting out 2022.**

---

## 5. Stress-testing the results

A backtest with fixed parameters is a best case: we already know which parameters worked. These tests try to remove that hindsight.

### 5.1 Walk-forward: "what if you had to pick the parameters in real time?"

**How it works:**
1. Each year (stocks) or quarter (crypto), look only at the trailing past data: 5 or 10 years for stocks, 180 or 365 days for crypto.
2. Pick the variant with the best Sharpe.
3. Trade it for the next period. Repeat.
4. Stitch the out-of-sample periods together.

Switching strategies is charged a full exit and re-entry.

**Parameter grids tested:**
- **Trend:** 3, 4, 6, 8, 10, 12, 15, 18 or 24 months × cash or bond fallback (stocks); 20–200 days (crypto)
- **Time-series momentum:** 1–12 months × cash or bond fallback
- **Stock/bond mixes:** 40–80% stocks × monthly, quarterly or yearly rebalancing
- **Crypto momentum:** 7–90 days × top 3, 5 or 10 coins
- **Crypto rebalancing:** 25–75% BTC vs cash, plus the equal-weight basket at different frequencies

**Stocks, out-of-sample 1988–2026 (10-year training window):**

| | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| Buy & hold (same window) | 11.6% | 0.45 | −78% |
| Trend family, chosen walk-forward | **12.5%** | 0.58 | −45% |
| *Trend family, best in hindsight* | *13.1%* | *0.63* | *−34%* |
| Time-series momentum family | 10.9% | 0.49 | −47% |
| Stock/bond mix family | 9.7% | **0.60** | **−30%** |
| Pick from everything | 10.9% | 0.56 | −35% |

With a **5-year** training window, every family lost to buy-and-hold on CAGR. The trend family, for example, returned 9.9% against 10.7%, with a −68% drawdown.

**Crypto, out-of-sample 2023-04 → 2026-03 (365-day training window):**

| | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| BTC buy & hold (same window) | 34.4% | 0.87 | −50% |
| BTC trend family, chosen walk-forward | 34.7% | **0.97** | **−28%** |
| *BTC trend family, best in hindsight* | *36.7%* | *1.10* | *−27%* |
| Momentum family, chosen walk-forward | 43.6% | 0.85 | −76% |
| *Momentum family, best in hindsight* | *75.2%* | *1.07* | *−79%* |
| Rebalancing family | 6.2% | 0.35 | −50% |

With a **180-day** training window, BTC trend returned only 22% against 43% for buy-and-hold.

**Takeaways:**
- **Hindsight inflates returns by about 1–32 percentage points a year.** Compare the walk-forward row with the best-in-hindsight row for each family.
- **The only consistent out-of-sample benefit is smaller drawdowns.**
- **Results depend on arbitrary choices like the training-window length.** That sensitivity is itself a warning sign.

### 5.2 Monte Carlo (block bootstrap): "what if history had played out differently?"

**How it works:**
- Build 1,000 alternate histories by cutting the real return history into random-length chunks and shuffling them. The stocks, bonds and cash returns from each day stay together.
- Run every strategy on every alternate history.
- Count how often each strategy beats buy-and-hold.

**Chunk length matters.**
- Long chunks (1 year for stocks, 60 days for crypto) keep trends intact.
- Short chunks (1 month, 10 days) break trends up, which shows whether a strategy depends on trends persisting.

**Stocks, 1,000 alternate histories of 48 years each:**

| Strategy | Beats B&H on CAGR | Beats on Sharpe | Smaller max drawdown |
|---|---|---|---|
| **1-year chunks (trends intact)** | | | |
| 60/40 never rebalanced | 7% | 46% | 100% |
| 60/40 rebalanced yearly | 18% | **90%** | **100%** |
| Trend, else cash | 27% | 52% | 97% |
| Trend, else bonds | **51%** | 75% | 97% |
| Time-series momentum, else cash | 17% | 34% | 96% |
| **1-month chunks (trends broken up)** | | | |
| Trend, else bonds | 27% | 43% | 87% |
| Trend, else cash | 13% | 27% | 88% |

**Crypto, 1,000 alternate histories of 3.7 years each, 60-day chunks:**

| Strategy | Median CAGR | Beats BTC on CAGR | Smaller max drawdown |
|---|---|---|---|
| BTC buy & hold | 10.8% | — | — |
| 50/50 BTC/cash, rebalanced weekly | 8.6% | 44% | 100% |
| Equal-weight 30 coins, rebalanced weekly | −23.3% | 3% | 0% |
| Momentum: top 5 by 30-day return | −11.4% | 23% | 1% |
| Trend: BTC above 50-day average | 12.8% | 53% | 88% |
| Trend: BTC above 200-day average | 11.0% | 50% | 85% |

With 10-day chunks, the BTC trend strategies beat BTC in only 36% of histories.

**Takeaways:**
- **Rebalancing reliably improves the ride (Sharpe, drawdown) and reliably costs return.**
- **For trend-following, a better total return is a coin flip.** A smaller drawdown is very likely (85–97%), but only when markets trend. When trends are broken up, the advantage disappears.
- **Crypto momentum and basket rebalancing lose to BTC in about 80–97% of histories.**

### 5.3 Permutation tests: "is the timing smarter than random timing?"

**How it works:**
- Keep each strategy's exact pattern of being in or out of the market, but shift it to the wrong dates (2,000 random shifts).
- For momentum, replace the chosen coins with 5 randomly chosen coins each week.
- If the real strategy doesn't clearly beat these fakes, its timing carries no information.

| Test | Real result (Sharpe) | Fake-timing median | p-value | Verdict |
|---|---|---|---|---|
| Stock trend, else bonds | 0.52 | 0.34 | **0.02** | Weak evidence of real timing skill |
| Stock trend, else cash | 0.43 | 0.32 | 0.13 | Not distinguishable from luck |
| BTC trend, 50-day average | 0.78 | 0.20 | 0.05 | Borderline, only 4 years of data |
| BTC trend, 200-day average | 0.93 | 0.23 | 0.06 | Borderline |
| Crypto momentum, 30-day, vs 5 random coins | 0.37 | −0.12 | **0.001** | The signal is real… |
| Crypto momentum, 90-day, vs 5 random coins | 0.14 | −0.14 | 0.04 | …but only relative to random altcoins (−34%/yr) |

**The momentum paradox:** momentum really does choose better coins than chance, mostly by avoiding the dying ones. But random altcoins lost about 34% a year, so "better than random altcoins" still lost money and lost to BTC.

**Momentum's fragility:** the same 30-day momentum strategy returned −9.3%, −3.1%, −1.7%, +1.7%, +1.7%, +10.2% or +12.8% a year, depending only on which weekday it rebalanced. When an arbitrary detail swings results that much, any single backtest number is meaningless.

### 5.4 Testing "rebalancing beats buy-and-hold" in a controlled simulation

**Setup:**
- Two simulated assets, each with 60% volatility (crypto-like) and correlation 0.3.
- A 50/50 portfolio rebalanced weekly vs the same portfolio never rebalanced, with 0.10% costs.
- 4,000 simulations, varying how much faster one asset grows than the other.

| Gap in growth rates | Rebalancing wins, 4 years | Rebalancing wins, 20 years |
|---|---|---|
| 0% (equal growth) | 69% | 78% |
| 10% per year | 67% | 67% |
| 20% per year | 62% | 47% |
| 40% per year | 45% | 9% |
| 80% per year | 11% | 0% |

**This settles the original claim.** Constant-fraction rebalancing beats buy-and-hold **when the assets grow at similar rates**. The bigger the growth gap and the longer the horizon, the more buy-and-hold wins. You can't know the gap in advance, and that's the hard part the original commenter mentioned ("finding the appropriate fractions").

---

## 6. Skill vs luck

This section addresses the second discussion: is beating the market skill, or luck?

### 6.1 How many years before you can tell?

The test:
1. Take a strategy's daily return minus buy-and-hold's.
2. Its average divided by its volatility is the **information ratio** (IR).
3. To be about 95% sure the edge isn't luck, you need IR × √(years) ≥ 2, so years needed ≈ (2 / IR)².

| Strategy | Extra return vs B&H (arithmetic) | Information ratio | Years of data needed |
|---|---|---|---|
| Stocks: trend, else bonds | 0.0%/yr | 0.00 | never |
| Stocks: 60/40 rebalanced yearly | −2.6%/yr | −0.26 | never (negative) |
| Crypto: BTC trend, 200-day average | +10.3%/yr | 0.28 | **≈ 50 years** |
| Crypto: BTC trend, 50-day average | +3.3%/yr | 0.09 | ≈ 540 years |
| Crypto: momentum top 5, 30-day | +7.6%/yr | 0.13 | ≈ 220 years |

**Two surprises:**
1. **"Trend, else bonds" beat buy-and-hold on CAGR (13.0% vs 11.9%) with zero extra average return.** Its whole advantage was lower volatility drag, from dodging crashes. It didn't predict prices better on average; it avoided the compounding damage of deep losses.
2. **Even the best-looking edge here needs about half a century to confirm statistically.** No fund manager's career is long enough to prove skill this way. That's why most "proven" track records are statistically indistinguishable from luck.

### 6.2 Probability of Backtest Overfitting (PBO)

**How it works** (Bailey, Borwein, López de Prado & Zhu, 2015):
1. Split history into 16 pieces.
2. In each of the 12,870 ways to divide them in half, find the best variant on one half.
3. Check where it ranks on the other half.
4. PBO is how often the "best" variant falls into the bottom half out-of-sample.

0% means the winner is reliably good; 50% means picking the winner is a coin flip.

| Family | Variants | PBO | Best variant's in-sample Sharpe | Same variant out-of-sample |
|---|---|---|---|---|
| Stocks: stock/bond mixes | 15 | **0.2%** | 1.04 | 1.02 |
| Stocks: time-series momentum | 10 | 24% | 0.97 | 0.81 |
| Stocks: trend | 18 | 27% | 0.97 | 0.83 |
| Stocks: everything | 44 | 29% | 1.06 | 0.89 |
| Crypto: momentum | 15 | 17% | 0.93 | 0.70 |
| Crypto: everything | 29 | 28% | 1.19 | 0.58 |
| Crypto: BTC trend | 7 | **50%** | 1.11 | 0.76 |

**Reading:**
- **Stock/bond mixes are robust.** The lowest-risk mix (40% stocks) has the best Sharpe almost everywhere. That's low risk, not an edge.
- **Picking the "best" BTC trend parameter is a coin flip.** The 200-day result in the headline table was partly luck.
- **The best backtest's Sharpe typically drops by about 15–50% out-of-sample.** That's the minimum discount to apply to any backtest you see, including on this platform.

---

## 7. What the second discussion got right and wrong

| Claim from the thread | Verdict | Evidence |
|---|---|---|
| "Buying and holding a broad index is the best strategy for someone who can't follow the market" | **Supported** | Nothing we tested beat it on return out-of-sample. Real-world evidence agrees: S&P's SPIVA scorecards find that most US large-cap active funds trail the S&P 500 each year (65% in 2024), and the share rises over longer horizons. |
| "Most hedge funds don't beat the market" | **Supported** | Buffett's 10-year bet (2008–2017): an S&P 500 index fund returned 7.1% a year, against 2.2% for a basket of hedge funds of funds after fees. |
| "The purpose of a hedge fund is to avoid big losses, not to beat the market" | **Consistent with our results** | The one thing that held up across every test was drawdown reduction. Lower return in exchange for avoiding −70% crashes is a legitimate product. It just isn't "beating the market." |
| "The few that beat the market are mostly luck" | **Largely supported** | Section 6.1: even large edges need decades to confirm. Section 6.2: the best backtest is overfit 17–50% of the time. |
| "Buffett is basically a legal insider trader" | **Not supported** | Frazzini, Kabiller & Pedersen ("Buffett's Alpha", *Financial Analysts Journal*, 2018) found his returns are largely explained by buying cheap, safe, high-quality stocks with about 1.7× leverage, funded cheaply through insurance float. The alpha becomes insignificant once those factors are controlled for. It's a disciplined, leveraged factor strategy, not information access. |
| "Some mutual funds do beat the market (e.g. FPURX)" | **Hindsight selection** | Choosing one fund after the fact is the "best in hindsight" row of our walk-forward tables, which consistently overstated what you'd actually get. With thousands of funds, some will beat the index by chance. The question is whether you could have picked them in advance. |
| "Leveraged penny-stock gambling might work, but I've never seen it work long-term" | **Strongly supported** | See below. |
| "Most people's problem is that they don't save enough, not that they invest badly" | **Strongly supported** | See below. |

### 7.1 Leverage: why WallStreetBets-style betting fails

**NASDAQ, 1978–2026, rebalanced daily, borrowing at the cash rate + 1%:**

| Leverage | CAGR | Max drawdown | ×money | Chance of a −90% drawdown (Monte Carlo) | Chance of ending below the start |
|---|---|---|---|---|---|
| 1× | 11.7% | −78% | 200× | 1% | 0% |
| 1.5× | 12.7% | −93% | 306× | 30% | 1% |
| 2× | 12.4% | −98% | 269× | 66% | 4% |
| 3× | 7.9% | −99.9% | 39× | 96% | 22% |
| 4× | −1.2% | −100% | 0.6× | 100% | 50% |

**BTC, 2022-04 → 2026-03:**

| Leverage | CAGR | Max drawdown | ×money |
|---|---|---|---|
| 1× | 10.5% | −66% | 1.49× |
| 2× | −10.7% | −92% | 0.64× |
| 3× | −45.3% | −99% | 0.09× |
| 5× | −92.3% | −100% | 0.00× |

**Reading:**
- In hindsight, the best NASDAQ leverage was about 1.9× (the Kelly optimum). Even that would have had you down 98% at one point, which almost nobody could sit through.
- With BTC's 50% volatility, **2× leverage turned a +49% asset into a −36% result.** That's volatility drag in its purest form.
- This links back to the first discussion: the Kelly criterion is about choosing position size so you never get wiped out. Over-betting is a reliable way to lose.

### 7.2 Savings rate and fees beat strategy

**Final wealth after 30 years of monthly saving** (real, after-inflation returns):

| Monthly saving | 4%/yr | 5%/yr | 6%/yr | 7%/yr |
|---|---|---|---|---|
| 500 | 347,025 | 416,129 | 502,258 | 609,985 |
| 750 | 520,537 | 624,194 | 753,386 | 914,978 |
| 1,000 | 694,049 | 832,259 | 1,004,515 | 1,219,971 |

- An extra **1% a year** of return (5% → 6%) on 500/month adds **86,128**.
- Saving **50% more** (500 → 750/month) at the same 5% adds **208,065**, **2.4× as much**.
- A **1% annual fee** takes the same 86,128, about **17% of final wealth**. Cutting fees is a guaranteed "+1% a year"; no strategy in this study reliably delivered one.

---

## 8. Conclusions

**For an individual investor:**
1. A low-cost broad index fund, held for decades, is extremely hard to beat. Nothing here did so reliably on return.
2. If big drawdowns would make you panic-sell, a **rebalanced stock/bond mix** is the most robust tool found. It gives up about 1–2% a year in exchange for roughly halving the worst loss, and its parameters barely matter (PBO ≈ 0%).
3. **Trend-following** is a reasonable crash-insurance overlay with weak statistical support (p ≈ 0.02–0.13). Expect it to lag in bull markets.
4. Avoid leverage above about 1.5× on volatile assets, and avoid any leverage on crypto.
5. Saving more and paying lower fees matter more than strategy choice.

**For AgonTrade (product and strategy validation):**
1. **Show out-of-sample results by default.** Walk-forward and "best in hindsight" differ by up to about 32 percentage points a year, so an in-sample backtest on its own will mislead users.
2. **Show a PBO / Monte Carlo "beat buy-and-hold probability" next to every strategy backtest.** Both are cheap to compute (the whole study runs in about 3 minutes).
3. **Check sensitivity to rebalance timing,** at least by weekday offset. A 22-point spread from the rebalance day alone is a red flag the platform should catch automatically.
4. **Frame trend and rebalancing strategies as risk-reduction tools,** not market-beaters. That's what the evidence supports, and it avoids over-promising.

---

## 9. Limitations

- **NASDAQ is price-only** (no dividends, about −1% a year for stock-heavy strategies). A real investor would also hold a broader index, not just NASDAQ.
- **Cash is the 2-year Treasury yield,** which slightly flatters strategies that go to cash.
- **The bond series is rebuilt from yields** (a constant-maturity 10-year par bond), not a traded fund.
- **The crypto universe has survivorship bias.** Only coins still listed in 2026 are included; LUNA, FTT and other collapses are missing. Including them would make the baskets and momentum look worse.
- **Four years of crypto is one market cycle.** All crypto conclusions are weak.
- **Walk-forward switching costs are approximated** as a full exit plus re-entry (conservative).
- **The bootstrap assumes the past's chunks of behaviour can recur in any order.** It can't create regimes that never happened.
- **No taxes are modelled.** Taxes would further penalize the high-turnover strategies (momentum, short trend filters).

---

## 10. Reproducing

```bash
cd scripts/research/buy_and_hold_study
python3 build_daily.py   # optional: rebuilds crypto_daily.csv from AgonTrade_Bot/past_data/*/5m (cached copy included)
python3 study.py         # section 4: backtests
python3 robustness.py    # section 5: walk-forward, Monte Carlo, permutation, synthetic (~3 min)
python3 extras.py        # sections 6-7: skill vs luck, PBO, leverage, savings
```

The raw outputs are in `results/`. Random seeds are fixed, so reruns give identical numbers.

Part 2 (sections 11–17):

```bash
python3 build_ohlcv.py       # builds cache/hourly.pkl + cache/daily.pkl from the 5-minute bars (~40 s, git-ignored)
python3 dichtl_equities.py   # section 13 -> results/dichtl_equities_out.txt (~40 s)
python3 dichtl_crypto.py     # sections 14-15 -> results/dichtl_crypto_out.txt (~5 min)
```

Part 3 (sections 18–22):

```bash
python3 catalog_gate.py      # sections 19-20 -> results/catalog_gate_out.txt (~20 min; needs cache/hourly.pkl)
# section 23: build the Rust tools first, in AgonTrade_Bot:
#   cargo build --release --bin strategy_paths --bin grid_backtest --target-dir target-local
python3 catalog_gate_round2.py   # -> results/catalog_gate_round2_out.txt + .csv + .json (~25 min)
python3 catalog_gate_round3.py   # section 24 -> results/catalog_gate_round3_out.txt (~1 min)
python3 profit_gate.py           # section 25 -> results/profit_gate_out.txt (~30 s; caches perp hourly prices)
python3 grid_chop.py             # section 26.6 (needs hourly grid paths: grid_backtest --bar-hours 1 --widths 0.05,0.10,0.20,0.40 --emit-paths cache/grid_hourly)
python3 conditions.py            # section 26 -> results/strategy_conditions.json (+ copy in AgonTrade_Bot/src/) (~30 s)
```

---

# Part 2: The "data-snooping-proof" test

## 11. Why a second round of tests

Part 1 asked "does this strategy beat buy-and-hold?" one strategy at a time. That leaves a trap, which Part 2 is about.

**The lottery problem.** If you test 4,000 strategies, some will look brilliant by pure luck, just as someone in a stadium of 4,000 people will flip 10 heads in a row. Picking the best backtest and reporting it is like interviewing that person about their coin-flipping skill. Academics call this **data snooping**. It's the reason most published trading edges shrink or vanish later.

Part 2 tests three outside sources:

| Source | What it claims | How careful it is |
|---|---|---|
| **Dichtl (2018)**, *Investing in the S&P 500 index: Can anything beat the buy-and-hold strategy?* | Tested 4,096 calendar rules, 24 trend rules (moving averages, momentum, on-balance volume) and 18 economic-data models on the S&P 500 from 1966 to 2014. After correcting for the lottery problem, only trend rules beat buy-and-hold, only on a risk-adjusted basis, and clearly only in 2000–2014 (two crashes). Their reliable benefit was smaller drawdowns. | Very careful. It uses the test described below. |
| **Hackernoon (2020)**, *Is buy-and-hold really the best strategy in crypto?* | 41 long-only trend rules on 25 coins (hourly bars, 2017–2020); "37 of 41 beat buy-and-hold." | Weak. No statistics, no out-of-sample test, coins picked by their 2020 ranking, results driven by two coins, and 70–80% drawdowns admitted by the author. |
| **Hui & Chan (2019)**, *Alternative trading strategies to beat "buy-and-hold"*, Physica A 534 | When the buy/sell signal flips, wait until it has stayed flipped for 2 or 3 days before trading. Fewer trades and lower costs; the 3-day version did best. | Peer-reviewed, tested on 12 stock and property indices. We had the abstract only (the full text is paywalled). |

## 12. The test: Hansen's SPA ("is the best one better than the best lucky one?")

The **Superior Predictive Ability (SPA)** test (Hansen, 2005) is what Dichtl used. In plain words:

1. Take every strategy you tried, all of them, not just the winner.
2. Find the best one. Measure how far ahead of buy-and-hold it is, in units of its own noise (a t-statistic).
3. Make thousands of fake histories by cutting the real history into random-length chunks and shuffling them (the same "block bootstrap" as Part 1, section 5.2). In each fake history, re-centre every strategy so that **none has any real edge**, then record how good the best one looks by luck.
4. **The p-value is how often the best lucky strategy looked at least as good as the real best one.** Below 0.10 is weak evidence of a real edge; below 0.05 is the usual bar.

We report the test on two scoreboards, as Dichtl did:
- **Return:** average log return per period, which is what grows your money.
- **Sharpe:** return per unit of risk. A strategy that sits in cash half the time can win here without making more money.

We also show the **naive p-value**: the same test on the best strategy alone, pretending it was the only one tried. The gap between naive and SPA p-values is the size of the lottery problem.

**Checking the test itself (crypto test T9).** We gave the SPA test 144 *random* in/out rules on Bitcoin (no information at all) and repeated this 100 times. It wrongly reported an edge (p < 0.10) only 1–2 times in 100. So the test is not trigger-happy; if anything it's conservative, which Dichtl also notes.

---

## 13. Stocks: repeating Dichtl on NASDAQ, 1976–2026

**Setup:**
- NASDAQ Composite, month-end prices, **price only** (no dividends, as in Part 1). Cash earns the 2-year Treasury yield.
- Every decision is made at a month's close and earns the next month's return.
- Cost 0.25% per unit traded (Dichtl's assumption), with a 0.10% check.

**Strategies (same families as the paper):**

| Family | Rules | What they do |
|---|---|---|
| Calendar | 4,095 | Every possible "in stocks in these calendar months, in cash in the others" pattern. Includes "Sell in May" (cash May–October) and the "September swoon" (cash in September only). |
| Trend | 18 | Moving-average crossovers: hold stocks while the average of the last *s* months' prices is above the average of the last *l* months' (MA1-10 = price above its 10-month average, the "Faber" rule). Time-series momentum: hold stocks while the price is above where it was *m* months ago (MOM12 = 12 months). The paper's volume rules are omitted because FRED's NASDAQ series has no volume. |
| Economic data | 6 | Each month, fit the last 15 years of "next month's excess return vs this predictor" and invest only if the forecast is positive. Predictors: 2-year yield, 10-year yield, their difference (term spread), and 12-month volatility. Plus the average of the 4 forecasts and one model using all 4 at once. Fewer predictors than the paper's 14, because only these are in our data. |

### 13.1 Results by period (0.25% cost)

SPA p-values; lower = stronger evidence that the best rule really beats buy-and-hold.

| Period | Buy & hold CAGR / Sharpe / MaxDD | Calendar rules p (return / Sharpe) | Trend rules p | Economic-data models p |
|---|---|---|---|---|
| 1981–2026 (all) | 11.3% / 0.41 / −75% | 0.95 / 0.97 | 1.00 / 0.70 | 1.00 / 0.81 |
| 1981–2014 (up to the paper's end) | 9.7% / 0.29 / −75% | 0.95 / 0.97 | 0.66 / 0.53 | 1.00 / 1.00 |
| 2000–2014 (the paper's "crisis" window) | 1.0% / 0.07 / −75% | 0.96 / 1.00 | 0.34 / 0.30 | 0.72 / 1.00 |
| **2015–2026 (after the paper)** | **16.5% / 0.81 / −33%** | 0.91 / 0.92 | **1.00 / 1.00** | 0.83 / 0.51 |

A p-value of 1.00 means **no rule in the family beat buy-and-hold at all**, even before correcting for luck.

At 0.10% cost the picture is the same. The lowest p-value anywhere is 0.27 (trend rules, 2000–2014, Sharpe).

**How the best-known rules did (0.25% cost):**

| Rule | 1981–2026 CAGR / Sharpe / MaxDD | 2000–2014 | 2015–2026 |
|---|---|---|---|
| Buy & hold | 11.3% / 0.41 / −75% | 1.0% / 0.07 / −75% | 16.5% / 0.81 / −33% |
| MA1-10 (Faber) | 11.0% / 0.47 / −44% | 4.9% / 0.24 / −44% | 11.5% / 0.71 / −17% |
| MA2-12 | 10.4% / 0.43 / −39% | 5.1% / 0.25 / −33% | 12.3% / 0.73 / −19% |
| MOM12 | 10.9% / 0.44 / −47% | 4.1% / 0.19 / −47% | 12.0% / 0.66 / −21% |
| Sell in May | 9.6% / 0.39 / −54% | 1.8% / 0.06 / −54% | 6.9% / 0.39 / −24% |
| September swoon | 12.3% / 0.46 / −62% | 2.8% / 0.13 / −62% | 18.2% / 0.92 / −30% |

**Reading:**
- **We did not reproduce the paper's one significant result.** Its trend rules beat buy-and-hold in 2000–2014 at p ≈ 0.02. Ours, on NASDAQ, reach only p ≈ 0.30. The trend rules did win clearly in that window (5% vs 1% a year, and drawdown cut from −75% to −33/−44%), but one 15-year window with two crashes isn't enough evidence after accounting for the search. The difference may also come from the index (NASDAQ vs S&P 500), missing dividends, or the cash proxy.
- **Calendar rules are pure noise.** With 4,095 patterns, some always look good: "September swoon" even beat buy-and-hold in 2015–2026. But the best of 4,095 is exactly what luck produces. Every calendar p-value is above 0.90. The "best" calendar pattern also changed in every period (`J..AMJJA.ON.`, `..MA.....OND`, `JFMAMJ...OND`, ...), which is what noise looks like.
- **The economic-data models never beat buy-and-hold** on return in any period. That matches the paper and the well-known Welch & Goyal (2008) result.
- **Trend rules again traded return for safety.** They usually earned a bit less and lost much less in crashes, the same pattern as Part 1.

### 13.2 The cleanest test: the paper's own winners, after publication

The paper named its winners using data up to 2014. Everything from 2015 on is **data the paper never saw**. Because the rules were chosen in advance, no lottery correction is needed: this is a single honest test per rule.

**NASDAQ, 2015-01 → 2026-05, 0.25% cost:**

| Paper's winner | CAGR | Sharpe | Max drawdown | Beat buy-and-hold? |
|---|---|---|---|---|
| Buy & hold | **16.5%** | **0.81** | −33% | — |
| MA1-9 (paper's best, 2000–2014) | 10.6% | 0.66 | −20% | No |
| MA2-12 (paper's best, 1931–2014) | 12.3% | 0.73 | −19% | No |
| MA1-12 | 11.4% | 0.70 | −18% | No |
| MA1-10 (Faber) | 11.5% | 0.71 | −17% | No |
| MOM12 | 12.0% | 0.66 | −21% | No |
| Sell in May (paper's best calendar rule, 1966–2014) | 6.9% | 0.39 | −24% | No, and badly |
| September swoon (paper's best calendar rule, 1931–2014) | 18.2% | 0.92 | −30% | Yes, but not significantly (p = 0.14 on return, 0.08 on Sharpe) |

**S&P 500 (FRED, price only), 2016-07 → 2026-05:**

| Rule | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| Buy & hold | **13.6%** | **0.72** | −25% |
| MA1-9 | 7.0% | 0.40 | −23% |
| MA2-12 | 10.7% | 0.65 | −20% |
| MA1-12 | 8.6% | 0.52 | −18% |
| MA1-10 | 7.0% | 0.40 | −23% |

**Reading:**
- **After publication, every trend rule cost 4–7% a year** against buy-and-hold, on both indices. In a decade of mostly rising markets, sitting out dips meant missing the rebounds.
- **They still cut the worst loss** on NASDAQ (−33% → −17 to −21%). On the S&P 500 the cut was small (−25% → −18 to −23%), because the decade had no long bear market for a trend rule to dodge.
- **Calendar effects flipped.** "Sell in May", the paper's star from 1966–2014, was the worst rule afterwards. This matches McLean & Pontiff (2016): published anomalies tend to weaken once people know about them.

---

## 14. Crypto: setup

| | |
|---|---|
| Data | 35 Binance spot pairs, hourly and daily bars built from our 5-minute data (`AgonTrade_Bot/past_data`), 2022-01-01 → 2026-03-31 (same end as Part 1; only BTC and ETH have later data). |
| Evaluation | Each coin enters once it has 200 days of history. The common window starts 2022-07-20 (1,351 days). |
| Benchmark | **Equal-weight (EW) index:** the average daily return of all coins active that day, always invested. We also test BTC alone, ETH alone, the 30 coins with full history, and every coin individually. |
| Positions | Long or cash only. Cash earns 0% (conservative: stablecoin yield would help the strategies a little). |
| Costs | 0.15% per unit traded (the same as our catalog replays), with 0%, 0.05%, 0.10% and 0.30% checks. |
| Timing | Signal at the close, traded at that close, earning the next bar's return. No look-ahead. |

**Strategy families (270 rules in total):**

| Family | Rules | Details |
|---|---|---|
| Dichtl-style trend (daily) | 41 | MA crossovers (short 1/2/3/5/10 days × long 20/50/100/200 days), momentum (7/14/30/60/90/180 days), and on-balance volume (OBV) crossovers. OBV is a running total of volume that adds the day's volume on up-days and subtracts it on down-days; the rule holds the coin while the short average of OBV is above its long average. |
| Hui & Chan waits | 82 | Each of the 41 rules above with "wait 2 days" and "wait 3 days" before acting on a flipped signal. Names end in `-p2` / `-p3`. |
| Hackernoon rules (hourly bars) | 21 | Built from the article's descriptions (prefix `HN-`): 5-day/40-day MA crossover with SMA, EMA, WMA and Hull averages; price above its 30-day average; 20-day average rising; 5/10/15-day regression slope above zero; 5/10-day high/low breakout; 3/5-day Bollinger breakout (enter above the upper band, exit below the middle); Supertrend on daily bars (5-day ATR, multiplier 1.5/2/2.5). |
| Day-of-week | 126 | Every "in on these weekdays, cash on the others" pattern, the weekly version of Dichtl's calendar rules. |

## 15. Crypto: results

### 15.1 Headline numbers (EW index, 2022-07 → 2026-03, 0.15% cost)

| Strategy | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| **Buy & hold (EW index)** | **−7.2%** | **0.26** | **−81%** |
| MA1-50 (price above 50-day average) | 14.9% | 0.55 | −55% |
| MA1-100 | 12.2% | 0.49 | −50% |
| MA1-200 | 3.8% | 0.29 | −58% |
| MOM30 (price above 30 days ago) | 11.5% | 0.47 | −62% |
| MOM90 | 13.6% | 0.52 | −52% |
| **MOM30, wait 3 days** (best of all 144 trend rules) | **24.8%** | **0.75** | **−47%** |
| OBV2-50 (volume rule) | −0.9% | 0.20 | −69% |
| HN: 5d/40d EMA crossover (the article's main rule) | 7.6% | 0.38 | −58% |
| HN: Supertrend ×2.0 | 5.7% | 0.35 | −69% |
| HN: 10-day high/low breakout | −0.4% | 0.20 | −69% |
| HN: 5-day Bollinger breakout | 5.7% | 0.34 | −39% |
| Best day-of-week pattern (Friday + Saturday only) | 14.9% | 0.56 | −43% |

- 120 of 144 trend rules had a better Sharpe than holding.
- **All 144 had a smaller max drawdown.**

Taken alone, these numbers look like a clear win for trend-following, which is exactly the Hackernoon article's conclusion. The next tests check whether that survives.

(Why can buy-and-hold have a positive Sharpe but a negative CAGR? Volatility drag, Part 1 section 1: the average daily return was positive, but swings of ~70% a year ate it.)

### 15.2 The SPA test (EW index)

| Family | Best rule | Naive p (Sharpe) | **SPA p (return / Sharpe)** |
|---|---|---|---|
| Dichtl trend rules (41) | MA1-50 | 0.19 | **0.38 / 0.62** |
| Trend + Hui-Chan waits (123) | MOM30-p3 | 0.04 | **0.26 / 0.30** |
| Hackernoon rules (21) | HN 5d/40d SMA crossover | 0.18 | **0.36 / 0.58** |
| Day-of-week (126) | Friday + Saturday | 0.25 | **0.86 / 0.96** |
| Everything (270) | MOM30-p3 | 0.04 | **0.63 / 0.72** |

**Reading:**
- **No family passes.** The best single rule, MOM30 with a 3-day wait, looks significant alone (p = 0.04). But among 123 similar rules, a result that good turns up by luck about 30% of the time.
- **The day-of-week "edge" is noise** (p = 0.96), just like the monthly calendar rules on stocks.
- **The Hackernoon rules don't pass either.** Its headline rule (5d/40d crossover) roughly matches a simple 50-day rule and is not distinguishable from luck.

### 15.3 Different universes (144 trend rules each)

| Universe | Buy & hold CAGR / Sharpe / MaxDD | MA1-50 | MOM30, wait 3 | SPA p (return / Sharpe) |
|---|---|---|---|---|
| BTC only | 33.6% / 0.84 / −50% | 28.6% / 0.90 / −33% | 24.9% / 0.79 / −36% | 0.89 / 0.86 |
| ETH only | 8.8% / 0.46 / −64% | 27.6% / 0.76 / −38% | 25.5% / 0.71 / −47% | 0.72 / 0.86 |
| 30 coins with full history | −2.4% / 0.32 / −78% | 15.6% / 0.56 / −55% | 26.1% / 0.77 / −46% | 0.35 / 0.45 |

**On Bitcoin, nothing came close to beating holding.** The best p-value is 0.86. MA1-50 earned 5 points a year less but cut the worst loss from −50% to −33%. Trend rules look best on baskets full of coins that fell and never came back, because selling a coin that keeps falling is easy to look good at.

### 15.4 Coin by coin (35 coins, 144 rules each)

- **SPA p < 0.10 on only 2 of 35 coins** (MANA 0.07, GALA 0.09; ARB was 0.10). Pure luck would produce about 3.5. In other words, **fewer coins "passed" than chance alone would give.**
- **MA1-50 had a better Sharpe than holding on 22 of 35 coins and a smaller drawdown on 33 of 35.** The two exceptions were TRX and LTC, both coins that trended poorly.
- **The best rule differed on almost every coin** (OBV on BTC, a Bollinger breakout on ETH, momentum on GALA, ...), which is another sign the "best" rule is mostly luck.

The full per-coin table is in `results/dichtl_crypto_out.txt` (test T4).

### 15.5 Year by year (total return)

**EW index:**

| | 2022 H2 | 2023 | 2024 | 2025 | 2026 Q1 |
|---|---|---|---|---|---|
| Buy & hold | −39% | **+169%** | +67% | −61% | −28% |
| MA1-50 | −25% | +132% | +58% | −27% | −17% |
| MA1-200 | −10% | +53% | +44% | −42% | −0% |
| MOM30, wait 3 | −20% | +132% | **+74%** | **−9%** | −22% |
| HN 5d/40d EMA crossover | −28% | +126% | +41% | −35% | −12% |
| HN Supertrend ×2.0 | −23% | +137% | +77% | −57% | −12% |

**BTC:**

| | 2022 H2 | 2023 | 2024 | 2025 | 2026 Q1 |
|---|---|---|---|---|---|
| Buy & hold | −29% | **+156%** | **+121%** | −6% | −22% |
| MA1-50 | −33% | +138% | +76% | +3% | −12% |
| MA1-200 | +0% | +94% | +81% | −18% | +0% |
| MOM30, wait 3 | −30% | +117% | +69% | +17% | −24% |
| HN 5d/40d EMA crossover | −39% | +106% | +72% | +11% | −8% |

**Reading:** this is the insurance pattern from Part 1 again. The rules lose less in falling years (2022, 2025, 2026) and give up a lot in rising years (2023, 2024: BTC buy-and-hold +121% vs +69–81% for the rules). Whether they "win" overall depends entirely on how many bad years the window contains. That's why the SPA test can't separate them from luck.

### 15.6 The Hui & Chan "wait before switching" filter

We added a 2-day and a 3-day wait to each of the 41 Dichtl-style rules (EW index):

| | Result |
|---|---|
| Rules where the 2-day wait raised Sharpe | 29 of 41 (median +0.04) |
| Rules where the 3-day wait raised Sharpe | 32 of 41 (median +0.05) |
| Trades per coin per year (median) | 16.0 → 10.1 with the 3-day wait |
| Biggest gains | Fast, noisy rules: OBV1-20 0.00 → 0.28, MA1-20 0.29 → 0.41, MOM30 0.47 → 0.75 |
| Where it hurt | MA1-50 (0.55 → 0.47), MOM7, MA10-50 |

**Reading:** the wait is a **small, fairly consistent improvement**, mainly because it filters out quick false signals ("whipsaws") and the costs they cause. It's the most robust finding in Part 2. It is not enough on its own to beat buy-and-hold (section 15.2), and the 41 rules are closely related, so "32 of 41" is less independent evidence than it sounds. As a design rule ("don't flip on a single day's signal"), it's cheap and worth keeping.

### 15.7 Trading costs

| Cost per unit traded | Best rule's Sharpe | MA1-50 Sharpe | HN EMA crossover Sharpe | SPA p (return / Sharpe) |
|---|---|---|---|---|
| 0% | 0.87 | 0.64 | 0.44 | 0.26 / 0.30 |
| 0.05% | 0.78 | 0.61 | 0.42 | 0.27 / 0.32 |
| 0.10% (Hackernoon's assumption) | 0.76 | 0.58 | 0.40 | 0.28 / 0.35 |
| 0.15% (our default) | 0.75 | 0.55 | 0.38 | 0.30 / 0.36 |
| 0.30% | 0.71 | 0.46 | 0.33 | 0.32 / 0.44 |

Buy-and-hold's Sharpe is 0.26 throughout. **Even with free trading, nothing passes.** So the failure is not a cost problem: the signal itself isn't strong enough to separate from luck in 3.7 years.

### 15.8 Walk-forward: choosing the rule in real time

Every quarter, we picked the rule with the best Sharpe over the past 365 days and traded it for the next quarter. Switching between rules is charged. This is roughly what an "AI picks the strategy" feature would do.

| | CAGR | Sharpe | Max drawdown |
|---|---|---|---|
| **EW index, 2023-10 → 2026-03** | | | |
| Buy & hold | −1.8% | 0.35 | −81% |
| Walk-forward selection | 16.5% | 0.59 | −51% |
| *Best rule in hindsight (MOM30-p3)* | *39.0%* | *1.00* | *−47%* |
| **BTC, same window** | | | |
| Buy & hold | **45.0%** | 1.01 | −50% |
| Walk-forward selection | 40.6% | 1.27 | −28% |
| *Best rule in hindsight (OBV5-100)* | *61.5%* | *1.58* | *−20%* |

- Walk-forward vs buy-and-hold: p = 0.30 on the EW index and 1.00 / 0.29 on BTC. **Not significant.**
- **Hindsight inflates the result by about 20 percentage points a year**, the same lesson as Part 1, section 5.1.
- The selector picked a different rule almost every quarter on BTC: four OBV variants, a regression slope, and so on. It was mostly chasing noise.

### 15.9 Robustness of the test

- **Bootstrap chunk length:** with mean chunks of 3, 10 or 30 days, the best SPA p-value ranges from 0.23 to 0.45. The conclusion doesn't change.
- **False-alarm check:** random rules triggered p < 0.10 in only 1–2% of 100 trials (section 12).

---

## 16. What we learned from the three sources

| Claim | Verdict | Evidence |
|---|---|---|
| Dichtl: "Trend rules beat buy-and-hold on a risk-adjusted basis, especially in crises" | **Partly.** Lower drawdowns: yes, everywhere. Statistically better: not reproduced (p ≈ 0.3), and the paper's own winners lost to buy-and-hold after 2014. | Sections 13.1, 13.2, 15.2 |
| Dichtl: "Calendar and economic-data rules don't work" | **Confirmed** on NASDAQ and on crypto weekdays | p > 0.85 for calendar rules everywhere |
| Hackernoon: "Simple trend rules beat buy-and-hold in crypto" | **Not supported.** Many rules look better in a falling basket, but none survive the lottery correction, and none beat holding BTC. The article's own window (2017–2020) had no statistics behind it. | Sections 15.1–15.4 |
| Hui & Chan: "Waiting 2–3 days before switching improves results" | **Modestly supported** as a refinement (32 of 41 rules improved, a third fewer trades), not as an edge | Section 15.6 |

## 17. What this means for AgonTrade

1. **Add the SPA test to strategy validation.** Our current guard (deflated Sharpe in `AgonTrade_Bot/src/validation_stats.rs`) works on only 3–12 walk-forward segment returns per trial. SPA works on the full daily return series of *every* configuration tried, which matches how our parameter searches work. `spa.py` here is a ~60-line reference implementation to port to Rust. Proposed rule: no template is marketed as "beats holding" unless its family's SPA p < 0.10 on data it wasn't tuned on.
2. **Report what trend rules actually deliver: smaller drawdowns.** Every test in both parts agrees. A "Drawdown Shield"-style product is honest; a "beats the market" claim is not. Show users the year-by-year table (section 15.5) so they see the cost in bull years.
3. **Use a confirmation wait in trend templates** ("only act on a signal that has held for 2–3 bars"). It's the one cheap, broadly positive tweak we found. Confirm it in the production engine before changing live templates.
4. **Don't build calendar or weekday strategies.** They're the clearest case of noise in both studies.
5. **An "AI picks the rule each quarter" feature has no evidence behind it yet** (section 15.8). It chased noise and lost about 20 points a year to hindsight. This agrees with the strategy catalog review (2026-11-10) and keeps the AI strategist's live auto-switching gate closed.

**Part 2 limitations, on top of section 9:**
- Our NASDAQ data has no dividends. The economic-data models use 4 predictors instead of the paper's 14, and the paper's volume rules can't be run on FRED's NASDAQ series.
- The Hackernoon rules were rebuilt from the article's text, and some details (exact exit rules, MA types) are our best reading.
- The Hui & Chan paper was available only as an abstract. We applied its waiting idea to our rules rather than recreating its exact Shiryaev–Zhou signal. With a zero cash rate, that signal is essentially "price above its level N days ago", which is our MOM family.
- 3.7 years of crypto is one cycle. The crypto data ends 2026-03-31 and was available to earlier studies, so it isn't an untouched holdout.
- Walk-forward switching costs are charged for daily-signal rules only; switches into the hourly Hackernoon rules are free (slightly flattering the selector).

# Part 3: Which strategies users get to see

## 18. Why a "publication gate"

Parts 1 and 2 give a clear message:

- **No strategy reliably earns more than buy-and-hold** once you correct for how many strategies were tried.
- **Smaller crashes are real.** Trend rules cut the worst loss in almost every test.

So the only honest "validated" label we can put on a strategy is **"validated as a drawdown tool"**, never "beats the market."

Two traps had to be closed before showing anything to users:

1. **Testing the wrong rule.** The catalog review of 2026-11-10 found that earlier research often tested a *related* rule, not the exact settings the live bot runs. A badge only means something if the rule tested is the rule that trades.
2. **Cutting drawdown is too easy.** Any rule that sits in cash part of the time has smaller losses, even if it picks its cash days at random. Being out of the market proves nothing. The question is whether the rule's *timing* is better than random timing with the same amount of cash time.

The gate is how we decide what users see. It is in [catalog_gate.py](../scripts/research/buy_and_hold_study/catalog_gate.py).

## 19. The gate: three tests, written down before running

Which strategies could be tested? The bot form runs every preset on 1-hour bars. The trend presets are simple functions of hourly prices, so we can replay them **exactly as the live engine runs them**:

- same moving average
- same "close at or above the average" rule
- same volatility sizing (fixed at entry, at most 100% of the account)
- same rebalancing on crossings
- 15 bps (0.15%) per trade

The data is 35 coins, January 2022 to March 2026, which includes the 2022 crash.

Three presets were tested:

| Preset | Rule |
|---|---|
| **Drawdown Shield** | Above the 400-hour average (about 17 days): hold, sized by volatility. Below it: all cash. |
| **Fast Drawdown Shield** | The same with a 200-hour average (about 8 days). |
| **Balanced Shield** | Above the 800-hour average (about 33 days): 100% invested. Below it: 50% invested. |

To pass, a preset had to clear **all three** tests:

| Test | Plain meaning | Pass mark |
|---|---|---|
| **G1: most coins** | Was its worst loss smaller than just holding that coin? | At least 75% of the 35 coins |
| **G2: most periods** | Split each coin's history into 5 back-to-back periods. Was its worst loss smaller in each one? | At least 75% of the 175 coin-periods |
| **G3: better than random timing** | Keep the rule's own trades: the same number of trades, time in cash, trade sizes and fees. Shuffle *when* they happen, 1,000 times per coin. Is the real rule's average worst loss smaller than the shuffled versions'? | p < 0.10 after a correction for testing 3 presets (Bonferroni: multiply p by 3) |

G3 is the important one. It separates "this rule times its exits well" from "this rule is simply in cash a lot."

Everything else in the catalog uses the regime classifier, volatility (ADX) gates or funding-rate data, which this replay can't reproduce exactly. Those presets were **not tested, so they stay hidden**.

## 20. Results

| | Drawdown Shield (400h) | Fast Shield (200h) | Balanced Shield (800h, 50% below) |
|---|---|---|---|
| **G1** coins with a smaller worst loss | **30/35 (86%)** ✅ | 26/35 (74%) ❌ | **32/35 (91%)** ✅ |
| **G2** periods with a smaller worst loss | **155/175 (89%)** ✅ | 153/175 (87%) ✅ | **165/175 (94%)** ✅ |
| **G3** average worst loss, rule vs random timing | 70.6% vs 82.2% | 75.1% vs 86.8% | 79.1% vs 81.1% |
| **G3** adjusted p-value | **0.003** ✅ | 0.003 ✅ | **0.018** ✅ |
| **Verdict** | **PASS → shown** | **FAIL → hidden** | **PASS → shown** |
| Median worst loss, rule vs holding | 75% vs 94% | 75% vs 95% | 83% vs 93% |
| BTC yearly return, rule vs holding | −5.4% vs +12.0% | −31.7% vs +12.3% | +12.8% vs +15.9% |
| BTC worst loss, rule vs holding | 53% vs 67% | 81% vs 67% | 55% vs 67% |
| Time above the trend | 42% | 44% | 39% |
| Trend crossings per year | ~199 | ~291 | ~132 |

**What this means, in plain words:**

- **Drawdown Shield passes clearly.** On 30 of 35 coins its worst loss was smaller than holding. Its timing also beat random timing by a wide margin, so the protection comes from *when* it exits, not just from sitting in cash. It still **lost money on Bitcoin while holding made 12% a year**, so it is crash protection, not a way to earn more.
- **Balanced Shield passes, but only just.** Its drawdown cut is the most consistent (32 of 35 coins), and on Bitcoin it kept most of holding's return. However, its timing edge over random is small (79% vs 81%), and our sanity check (below) came close to a false pass for this preset. Treat it as "passes the bar, thinnest margin."
- **Fast Shield fails.** It cut drawdowns on 26 of 35 coins, one short of the bar. On Bitcoin and Ethereum its worst loss was *larger* than just holding. The faster average whipsaws more (about 290 crossings a year) and pays for it.

**Two numbers that look good but aren't evidence:**

1. "Beat holding on return on 29 of 35 coins" (both passing presets). That happened because most altcoins *fell* between 2022 and 2026, so anything spending time in cash looks good. Part 2 showed this effect disappears after the lottery correction. **We do not market it.**
2. About 200 crossings a year for the Drawdown Shield is a lot. The hourly rule flips back and forth around the average, and every flip costs 0.30% round trip. This is the cost the "wait 2–3 bars before switching" idea from section 15.6 targets. That change needs an engine update and a re-run of the gate.

**Sanity check.** We ran the gate on presets whose timing had already been randomly shuffled. A good test should fail them all:

| Shuffled preset | Adjusted p | Result |
|---|---|---|
| Drawdown Shield | 1.000 | correctly fails |
| Fast Shield | 1.000 | correctly fails |
| Balanced Shield | 0.051 | correctly fails, but close to the 0.10 bar |

That last result is one random draw. Roughly 1 in 20 such draws would land that low. It still tells us G3 has less power for the Balanced Shield, whose two states (100% and 50% invested) are closer together.

**Late check (informational only).** Only BTC and ETH have data after March 2026. Over April–July 2026 (4 months, a falling market):

- Both passing presets had a smaller worst loss than holding on both coins.
  - Drawdown Shield: 23% vs 29% (BTC), 21% vs 38% (ETH)
  - Balanced Shield: 20% vs 29% (BTC), 23% vs 38% (ETH)
- Returns were mixed: the Drawdown Shield lagged holding BTC (−10.1% vs −8.0%).

Four months on two coins is far too little to prove anything, but nothing here contradicts the gate.

## 21. What changed in the product

**Shown to users: Drawdown Shield and Balanced Shield.** These are the only two presets that passed the round-1 gate. Round 2 (section 23) added three composite-bot presets. Both cards now quote the gate's numbers, and each card says in plain words that it **does NOT beat holding**.

**Hidden** (existing bots keep running; nobody can pick these from the menu or have the AI move a bot onto them):

| Preset | Why hidden |
|---|---|
| Fast Drawdown Shield | Failed G1 (26/35). Its worst loss was larger than holding on BTC and ETH. |
| Volatility-Gated Dip Buyer and its wider variant, Trend Participation, All-weather Defensive, Balanced Growth | Use the regime classifier or ADX gates, which this replay can't reproduce. Earlier evidence tested related rules, not these exact settings. |
| Funding Fade (majors), Diversified Book | Funding-rate data; the original test harness has been under re-audit since 2026-08. |

**Where the rule is enforced.** It is a single list, `publicly_validated()` in `AgonTrade_Bot/src/strategy_library.rs`, used by:

1. **The strategy picker** (`GET /api/strategy-library`). It only lists gate-passing presets, and drops one if a newer engine run fails it.
2. **The AI strategist.** It is only offered, and can only switch bots *to*, gate-passing presets. It can still move a bot *off* a hidden preset. The strategist's catalog endpoint is filtered the same way.
3. **Badges.** "Historical risk tested" and "Cross-asset" are only earned through the gate. Copy that merely says "Validated" no longer earns a badge.
4. **The beginner quiz.** It used to recommend three untested presets. Its three answers now lead only to the two passing shields, with honest copy in English, Portuguese and Spanish.
5. **The Portuguese and Spanish strategy cards and the SEO research blurb** now use the gate's numbers. The old "~100% of return kept" and "35–40% drawdown cut" claims were removed.

A unit test fails if the public list contains a variant or a preset whose card lacks the gate citation and the "does NOT beat holding" line.

**Fund deployment is unchanged.** Client money still can't be put into any preset; that list stays empty.

**How a strategy gets added later:**

1. Make it replayable exactly as it runs live.
2. Run it through the same three tests, with the Bonferroni count raised to include it.
3. Only if it passes, add its id to `publicly_validated()` with the date and numbers.

## 22. Next steps and limitations

**Next steps, most useful first:**

1. **Add a 2–3 bar confirmation wait to the trend gate** (an engine change), then re-run the gate. It targets the ~200 crossings a year directly.
2. **Untouched holdout:** after more months of data accumulate for all 35 coins, re-run the gate on data no study has seen.
3. **Production-engine parity:** run the two passing presets through the Rust backtest engine on identical candles and confirm the replay's numbers.
4. **Add the SPA test to `validation_stats.rs`** (section 17), so return claims face the same correction automatically.

**Limitations:**

- The replay is independent Python, not the production engine. It copies the engine's rule, but small execution differences (fills, rounding) aren't modelled. Slippage and funding aren't modelled either.
- The data (2022–2026) was available to earlier studies, so this is not a never-seen holdout. The thresholds (75% / 75% / p < 0.10) were written down before running, but they are our choice, not an academic standard.
- G3's random-timing shuffle treats position size as constant within each in-market stretch. That holds exactly for the Balanced Shield and approximately for the volatility-sized Drawdown Shield.
- The gate only says these presets made crashes smaller in the past. It says nothing about future returns, and nothing about whether an AI can pick *when* to use them.

---

## 23. Round 2: the composite bot, the grid bot and more

We put the newer bot types through the same gate. [catalog_gate_round2.py](../scripts/research/buy_and_hold_study/catalog_gate_round2.py) runs every strategy's **live decision code**:

- the composite through a small Rust tool, `strategy_paths`, that calls `composite::step` exactly as the live engine does
- the grid through the existing `grid_backtest` binary

All of them run on the same 35 coins and the same dates.

**What was tested:**

| Strategy | What it does |
|---|---|
| **Trend Composite** (new composite bot type, default settings) | Four trend signals vote on one position: a 400-hour trend, a 200-hour trend, a bull-market detector and a 20-day breakout. The bot holds the average vote, scaled down in high volatility. |
| **Breakout Rider** | The composite bot with just its breakout signal: buy on a 20-day high, sell on a 10-day low. |
| **Bull-Market Only** | The composite bot with just its bull-market detector: invested only in confirmed steady uptrends. |
| **Grid bot ±10% / ±20% / ±40%** | A spot grid of 21 orders across the band, liquidated and restarted when price leaves it. Daily bars with intrabar fills. |

**Costs:**
- The hourly strategies are charged 0.15% per unit traded.
- The grid is charged 0.10% maker per fill (Binance's base spot rate, instead of the binary's default of 0.01%), plus 0.05% taker when it liquidates.

**One change to the gate.** These strategies hold positions of varying size, not just "in or out". So G3 slides each strategy's own position history to a random starting point relative to prices, 1,000 times. That keeps every trade and position size and destroys only the timing.

The Bonferroni count is now **9**, covering everything tested in rounds 1 and 2. Round 1's p-values become 0.009 for the Drawdown Shield and 0.054 for the Balanced Shield; both still pass.

**Results** (median coin; 2022 to March 2026; worst loss for holding is 93%):

| Strategy | Yearly return | Sharpe | Worst loss | G1 coins | G2 periods | G3 adj. p | Bitcoin yearly return (hold +15.9%) | Verdict |
|---|---|---|---|---|---|---|---|---|
| Buy and hold | −29.6% | 0.11 | 93% | – | – | – | +15.8% | benchmark |
| Drawdown Shield | −6.4% | 0.05 | 75% | 30/35 | 154/175 | 0.009 | −4.0% | **shown** |
| Balanced Shield | −16.2% | 0.06 | 83% | 32/35 | 165/175 | 0.054 | +12.8% | **shown** |
| Trend Composite | −4.9% | 0.03 | 52% | 34/35 | 172/175 | 0.009 | −6.2% | **shown** |
| Breakout Rider | +4.3% | 0.30 | 53% | 35/35 | 173/175 | 0.009 | +7.6% | **shown** |
| Bull-Market Only | −1.8% | 0.03 | 45% | 35/35 | 175/175 | 0.081 | +1.4% | **shown** (thin) |
| Grid ±10% | −37.5% | −1.06 | 87% | 24/35 | 175/175 | 1.000 | −19.7% | hidden: G1, G3 |
| Grid ±20% | −28.9% | −0.78 | 76% | 35/35 | 175/175 | 0.405 | −0.4% | hidden: G3 |
| Grid ±40% | −8.3% | −0.05 | 49% | 35/35 | 175/175 | 1.000 | +0.5% | hidden: G3 |

**What this means:**

- **The composite bot passes, but it doesn't add much over its best part.** Its median worst loss (52%) is about the same as the breakout signal alone (53%), and its return is lower. Combining signals smoothed the ride without adding an edge.
- **Breakout Rider is the strongest result in the whole study.** It had the best Sharpe of any strategy (0.30 vs 0.11 for holding) and beat holding on Sharpe on 22 of 35 coins. It still made about half of holding's return on Bitcoin.
- **Bull-Market Only cuts losses the most** (45% median worst loss), but it was invested only 12% of the time. It passed G3 with the thinnest margin (0.081 against a 0.10 bar).
- **The grid bot fails, and the reason matters.** The ±20% and ±40% grids had smaller worst losses on every coin, but they keep only about a quarter of their money in the coin. Random timing at the same exposure cuts losses just as much, so the grid's protection comes from being mostly in cash, not from anything the grid does. The ±10% grid lost on most coins. All three grids lost to holding Bitcoin.
- **None of them beats holding a rising coin.** The best Bitcoin result, Balanced Shield at 12.8% a year, is still below holding's 15.9%.

**A bug fixed on the way.** The grid backtest restarted each new grid with cash that had already been spent on fees (fees were tracked separately and never taken out). Busy grids therefore traded more money than they had, and the ±10% grid showed a worst loss above 100%. `grid_backtest.rs` now restarts with the money actually left. Every grid number above is from the fixed version. Earlier grid reports from this binary overstated the grid's capital.

**What changed in the product:**

- **Users now see five strategies:** Drawdown Shield, Balanced Shield, Trend Composite, Breakout Rider and Bull-Market Only. (Round 3, section 24, later hid Bull-Market Only once the Bonferroni count reached 15.)
- **The three new ones are composite-bot presets.** The strategy picker fills in the exact composite settings that were tested, and they start in paper mode.
- **The AI strategist can't switch a bot onto them** (`ai_switchable()`). Moving a bot to a different bot type has no switching record yet, so that stays a manual choice.
- **The grid bot stays available** as a bot type you build yourself, but it isn't offered as a recommended preset.
- **Client funds still can't use any of them.**

**Limitations specific to round 2:**

- The composite is new, uncommitted work from another session (`trading/composite.rs`), so the presets depend on it shipping.
- G3 for the grid uses its daily inventory, so it ignores the small profits the grid makes from intraday fills. That slightly understates the grid in G3; it doesn't affect G1 or G2.
- The one-signal presets (Breakout Rider, Bull-Market Only) were picked *after* seeing that the composite's members did well. The Bonferroni count includes them, but this is still a form of selection.

The side-by-side comparison, with equity curves, is in the "AgonTrade Strategy Lineup" page (`results/catalog_gate_round2.json` holds its data).

---

## 24. Round 3: Part 1's daily trend rules, on all 35 coins

**Why.** Part 1 (section 4.2) found that "Bitcoin above its 50/100/200-day average, else cash" made 22–31% a year against 10.5% for holding Bitcoin. Yet the live Drawdown Shield lost money on Bitcoin. They turn out to be different rules:

| Rule (Bitcoin, Apr 2022 – Mar 2026, 0.15% per trade) | Yearly return | Worst loss | Switches a year |
|---|---|---|---|
| Hold Bitcoin | +10.7% | 66% | – |
| Daily close vs 200-day average (Part 1) | +30.3% | 32% | 8 |
| Daily close vs 50-day average (Part 1) | +21.8% | 44% | 20 |
| Daily close vs 17-day average | +6.1% | 38% | 45 |
| Hourly close vs 400-hour average (**live Drawdown Shield**) | −4.9% | 53% | 186 |
| Hourly close vs 1,200-hour (50-day) average | +10.0% | 41% | 90 |

The Shield's 400-hour average is only about 17 days long, and it checks every hour, so it flips about 186 times a year. Re-running Part 1's rule reproduces Part 1's numbers (30.3% vs 30.8%), so the code agrees; the product just runs a different rule.

**The test.** [catalog_gate_round3.py](../scripts/research/buy_and_hold_study/catalog_gate_round3.py) sends Part 1's rules through the gate on all 35 coins, as a daily-bar bot would run them:

- **Rules:** daily close vs its 50-, 100- or 200-day average. Each is tested with no wait, and with a 2-day wait before switching (Hui & Chan, section 15.6). That makes 6 rules.
- **Setup:** fully invested above the average, cash below, 0.15% per trade.
- **Window:** from 200 days after each coin's first 2022 bar (so every rule has its average) to March 2026.
- **Correction:** the Bonferroni count is now **15**, covering every gate test run so far.

**Results** (median coin; holding: −23.1% a year, worst loss 86%):

| Rule | G1 coins | G2 periods | G3 adj. p | Yearly return | Sharpe (hold 0.17) | Worst loss | Bitcoin, rule vs hold | Verdict |
|---|---|---|---|---|---|---|---|---|
| 50-day | 33/35 | 154/175 | 1.000 (raw 0.11) | +4.6% | 0.39 | 68% | +28.9% vs +33.8% | fail: G3 |
| 50-day, 2-day wait | 33/35 | 154/175 | 1.000 | +0.5% | 0.28 | 68% | +23.7% vs +33.8% | fail: G3 |
| 100-day | 31/35 | 147/175 | 1.000 | −1.4% | 0.28 | 71% | +30.6% vs +33.8% | fail: G3 |
| 100-day, 2-day wait | 32/35 | 148/175 | 1.000 | −1.1% | 0.29 | 71% | +29.0% vs +33.8% | fail: G3 |
| 200-day | 31/35 | 149/175 | 1.000 (raw 0.98) | −8.1% | 0.17 | 72% | +33.1% vs +33.8% | fail: G3 |
| 200-day, 2-day wait | 32/35 | 152/175 | 1.000 | −7.7% | 0.20 | 71% | +25.0% vs +33.8% | fail: G3 |

**What this means:**

1. **All six fail, on timing.** They do cut worst losses on most coins (G1 and G2 pass easily). But spending the same 60–65% of the time in cash at random dates cuts losses about as much:
   - 50-day rule: 66.6% average worst loss vs 69.0% for random timing (raw p = 0.11).
   - 200-day rule: random timing did *better*.

   So across 35 coins, the daily rules' protection comes from being out of the market a lot, not from exiting at the right moments.
2. **Part 1's Bitcoin result depended on the start date.** Part 1's window began in April 2022, just before the May–June 2022 crash, which the trend rule sidestepped. This window begins in July 2022, after the crash. Here the 200-day rule made 33.1% a year against 33.8% for holding Bitcoin: protection with no extra return. The same rule looks like a big winner or a wash depending on where you start.
3. **The 2-day wait didn't help on daily bars.** It cut switches by 40–60%, but lowered return on most rules and on Bitcoin and Ethereum. Section 15.6 found a small benefit, but it doesn't survive here.
4. **Late check** (BTC/ETH, April–July 2026, falling market): the 50-day rules beat holding (BTC +3.3% vs −7.7%, ETH +7.3% vs −13.0%), and the 200-day rules sat in cash the whole time. That's four months on two coins, so it is no evidence either way.

**Knock-on effect on earlier rounds.** The gate counts every test ever run, so raising the count from 9 to 15 re-checks earlier passes. Each strategy's raw p-value (the odds that random timing does as well) times 15:

| Strategy | Raw p | × 15 | Verdict |
|---|---|---|---|
| Drawdown Shield | 0.001 | 0.015 | still shown |
| Trend Composite | 0.001 | 0.015 | still shown |
| Breakout Rider | 0.001 | 0.015 | still shown |
| Balanced Shield | 0.006 | 0.09 | still shown, barely |
| Bull-Market Only | 0.009 | 0.135 | **now hidden** |

Strategy cards now quote the 15-test p-values.

**Product result of round 3:**
- No daily-bar trend preset is added, so no daily-bar bot support is needed for now.
- Users see **four** strategies: Drawdown Shield, Balanced Shield, Trend Composite and Breakout Rider.

---

# Part 4: Can users profit regardless of the market?

## 25. A profit test for the two market-neutral bots

Parts 1–3 asked whether a strategy can *lose less* than holding. This part asks the question users care about: **does it make money?**

The two bots built to earn without the market going up are:

- **Funding Fade.** Bets against crowded traders. When perpetual funding is unusually high (longs are crowded), it goes short for 24 hours; when funding is unusually low, it goes long. It was our one claimed profit edge (pooled t ≈ 3.36), but the research log flagged it as unconfirmed until it got an execution-faithful re-audit.
- **Cash-and-Carry.** Buys the coin and shorts its perpetual future in equal size, so price moves cancel out, and collects the funding that longs pay shorts.

[profit_gate.py](../scripts/research/buy_and_hold_study/profit_gate.py) is that re-audit. It replays **each bot's exact live rules** from the raw Binance files.

**Funding Fade, as the bot runs it:**
- It checks once an hour.
- It trades when funding's z-score clears the median of its last 1,000 settlements.
- It always holds for 24 hours, then closes, even if it re-opens the same position right away.
- Costs: 0.05% per side, plus the funding payments a perp position pays or receives every 8 hours. **The bot's own paper ledger leaves those payments out.**

**Cash-and-Carry, as the bot runs it:**
- It checks once an hour.
- It holds both legs on any coin whose latest funding rate is zero or positive.
- Costs: 0.10% spot plus 0.05% perp fees on every change, and any drift between the perp and spot prices. **The bot's own simulation charges neither.**
- Returns are measured on all the capital involved: the coin bought plus an equal margin for the short.

Both are tested on BTC + ETH (the default pools), February 2022 to March 2026.

**The profit gate** (written down before running; must pass all three):

| Test | Plain meaning | Pass mark |
|---|---|---|
| **P1: makes money** | Is the average daily return after all costs above zero, by more than luck? | Bootstrap p < 0.025 (0.05 split across the 2 strategies) |
| **P2: consistent** | Split 2022–2026 into 5 back-to-back periods. Profitable in each? | At least 4 of 5 |
| **P3: survives costs** | Still profitable if fees were twice as high? | Yes |

### 25.1 Results

| | Funding Fade | Cash-and-Carry | Holding BTC (reference) |
|---|---|---|---|
| Yearly return | **+15.9%** | **−19.9%** | +27.3% (arithmetic) |
| Sharpe | 0.40 | −11.4 | 0.52 |
| Worst drawdown | 59% | 56% | – |
| **P1** p-value | 0.20 ❌ | 1.00 ❌ | |
| **P2** profitable periods | 4/5 ✅ | 1/5 ❌ | |
| **P3** at double fees | −8.9%/yr ❌ | −43.7%/yr ❌ | |
| **Verdict** | **FAIL** | **FAIL** | |

**Funding Fade made money, but not reliably enough to count.**
- It earned about 16% a year, but one in five times luck alone would produce a result this good.
- It lost money in 2024–25.
- It trades about 245 times a year per coin, so doubling fees turns it negative.
- Its 59% worst drawdown is nothing like a "safe" strategy. It is a 1x long-or-short bet on BTC and ETH.

It isn't secretly just "short Bitcoin":
- It is short only 50–53% of the time.
- Its daily returns are almost uncorrelated with BTC/ETH (correlation 0.04).

So the earlier t ≈ 3.36 is **not reproduced**. Adding back the funding payments the paper ledger leaves out only moves the result from +14.2% to +15.9% a year.

**Cash-and-Carry as built loses money, and the reason is one rule.** BTC's funding rate crosses zero about 170 times a year. The bot exits both legs every time funding dips below zero and re-enters when it comes back, paying 0.30% per round trip. Funding never pays enough to cover that. The bot's simulation charges no fees, so the losses don't show up there.

### 25.2 When do they make money?

Average yearly return in each kind of market, 2022–2026:

| Market condition | Funding Fade | Cash-and-Carry (as built) |
|---|---|---|
| BTC below its 200-day average (bear) | **+81%/yr** | −37%/yr |
| BTC above its 200-day average (bull) | −26%/yr | −8%/yr |
| BTC volatility high (top half) | **+70%/yr** | −26%/yr |
| BTC volatility low | −38%/yr | −14%/yr |
| Funding high (top third) | −29%/yr | **+3%/yr** |
| Funding low (bottom third) | **+49%/yr** | −44%/yr |
| 2022 / 2023 / 2024 / 2025 | +52 / +29 / +10 / −32% | −35 / −13 / −4 / −24% |

- **Funding Fade profits in falling, volatile markets and loses in calm bull markets.** When crowds pile in during a panic, fading them pays. In a steady uptrend, fading the crowd means betting against a trend that keeps going. That makes it a crisis strategy, not an always-on income strategy, and we have no proven way to know in advance which market we're in.
- **Cash-and-Carry only earns when funding is clearly high,** which is when the zero-line flipping stops.

**By coin** (each coin on its own; descriptive only):
- **Funding Fade:** profitable on 8 of 18 coins. The best were ETC (+73%/yr), BTC (+24%/yr) and ATOM (+20%/yr). The worst were NEAR (−72%/yr), ADA (−58%/yr) and AVAX (−50%/yr). That spread is what noise looks like.
- **Cash-and-Carry (as built):** profitable on 0 of 18.

**Late check** (April–July 2026, never used before; BTC/ETH only):

| Strategy | Return over the 4 months |
|---|---|
| Funding Fade | −3.9% |
| Cash-and-Carry | −15.7% |
| Holding BTC | −7.9% |

### 25.3 What would have helped (picked after seeing the results, so NOT proof)

| Variant | Yearly return | Sharpe | Worst drawdown | By year |
|---|---|---|---|---|
| Fade, but keep the position when the signal is unchanged (no needless round trip) | +25.8% | 0.65 | 56% | 2022 +63%, 2023 +39%, 2024 +19%, 2025 −23% |
| Carry, never switch (always hold BTC+ETH carry) | **+3.3%** | 10.4 | **0.4%** | +1.1%, +3.9%, +6.2%, +2.5% |
| Carry, switch on the 7-day average funding | +2.1% | 4.3 | 1.1% | −1.1%, +3.3%, +5.5%, +1.4% |

- **A carry book that never switches is the only truly steady profit in this whole study.** It was positive every year with a 0.4% worst drawdown. But it earned about **3% a year** on the capital involved, which is less than US Treasury bills paid over most of this period. Using more leverage on the short leg would raise the return, but it adds liquidation risk in exactly the moments that matter.
- **The fade improves when it stops paying for unnecessary round trips** (+26% a year). It is still not significant (p = 0.086), and it was chosen after looking at the results.

### 25.4 What this means for AgonTrade

1. **No strategy we have is proven to make users money regardless of the market.** Funding Fade comes closest. It has made money in bear markets, but it isn't reliable and has a 59% worst drawdown.
2. **The Cash-and-Carry simulation needs to charge fees and model the perp-vs-spot drift.** Right now it shows users a profit the real trade would not make. Its "exit when funding < 0" rule should become "stay in", or exit only on a sustained negative average. Even fixed, expect around 3% a year, which is roughly a cash-like yield, not growth.
3. **The Funding Fade should stop closing and re-opening the same position.** Re-run this gate on that change before calling it anything more than a candidate.
4. **Public claims corrected.** The SEO pages and the AI assistant's market notes called Funding Fade "the only edge we ratified (t = 3.36)". They now say it is not confirmed and give these numbers. The same claim still appears in marketing drafts (`marketing/twitter_posts.md`, `CONTENT_PLAN.md`, `flagship_video_script.md`) and older docs. Those weren't changed and should be reviewed before anything is published.

5. **Funding Fade is listed for users as an experimental strategy** (product decision, 2026-11-22). It did not pass the profit gate. It earns no validation badges, carries an "Experimental · not validated" label, and its card shows the replay's numbers: +15.9% a year but not significant, a 59% worst drawdown, and its bear-market and bull-market results. It starts in paper mode, the AI strategist can't switch a bot onto it, and client funds can't use it. In the code it is `experimental_listed()`, kept separate from `publicly_validated()`.

**What does make users money, on this evidence:** holding assets that grow (Bitcoin, +15.8% a year here), staying invested (Balanced Shield kept 12.8% of it with smaller crashes), and paying less in fees and churn.

---

## 26. When each strategy makes money (reference for an AI trader)

A future AI will pick strategies from external information and indicators. It needs to know **in which market conditions each strategy has made money**. This section keeps that information for **every strategy tested in Parts 3 and 4**, including the hidden ones, all measured the same way.

The same data is in the Bot as `AgonTrade_Bot/src/strategy_conditions.json`. You can read it through `strategy_conditions::for_template()`, `bucket()` and `brief()`, which produces a prompt-ready summary. It is regenerated by [conditions.py](../scripts/research/buy_and_hold_study/conditions.py).

**How to read it.** Each cell shows the strategy's average yearly return in that condition. The bracket is the difference against simply holding the same coins on the same days.
- Coin strategies are averaged over the 35 coins.
- Funding Fade and the carry strategies use BTC + ETH.
- Everything is after the costs used in each study.

**The conditions.** Each day is labelled using only what was known at the **previous** day's close, so the label exists before that day's return happens. (Until 2026-11-24 the same day's close was used; see 26.7.)
- **Trend:** Bitcoin's close against its 200-day average. Above is "bull", below is "bear".
- **Volatility:** Bitcoin's 30-day volatility. **46% a year or more** counts as "volatile".
- **Funding:** Bitcoin's 7-day average funding rate, annualized.
  - Low: up to 4.3%.
  - Mid: up to 7.9%.
  - High: above that.

The JSON file also splits the results by each coin's own trend and volatility.

**Health warning.** This is one market cycle (Feb 2022 – Mar 2026), measured in-sample. For BTC+ETH, the number of days in each regime was:

| Bear + volatile | Bear + calm | Bull + volatile | Bull + calm |
|---|---|---|---|
| 266 | 231 | 328 | 526 |

A big number in a small bucket can be a handful of lucky weeks. Treat every "it works in X" as a hypothesis the AI must confirm on new data, never as a rule. The thresholds are 2022–2026 medians and terciles. Live inputs should be labelled with these **fixed** numbers so they match the research.

### 26.1 By market regime (trend × volatility)

Holding, for comparison: the 35-coin basket made +52%, -26%, +34%, +13% a year in these four regimes. BTC+ETH made +44%, -56%, +43%, +67%. Note the crash column: on the day *after* a crash-regime day, holding gained on average, because sharp drops were often followed by rebounds. Tools that were in cash missed those rebounds.

| Strategy | Bear + volatile (crash) | Bear + calm (slow decline) | Bull + volatile (wild rally) | Bull + calm (steady uptrend) |
|---|---|---|---|---|
| Drawdown Shield (shown) | -34% (-86) | +25% (+51) | +11% (-23) | +16% (+4) |
| Balanced Shield (shown) | +1% (-52) | -23% (+3) | +29% (-6) | +20% (+8) |
| Trend Composite (shown) | -28% (-80) | +9% (+35) | -2% (-36) | +12% (0) |
| Breakout Rider (shown) | -27% (-79) | -3% (+23) | +15% (-20) | +32% (+19) |
| Funding Fade (shown, experimental) | +118% (+74) | +38% (+94) | +13% (-30) | -46% (-114) |
| Bull-Market Only (hidden) | -5% (-58) | +10% (+36) | -4% (-39) | +14% (+1) |
| Fast Shield rule (hidden) | -49% (-102) | +5% (+31) | -10% (-44) | -3% (-16) |
| 400h trend member (reference) | -31% (-83) | +23% (+49) | -14% (-48) | +6% (-6) |
| Grid ±10% (hidden) | -25% (-73) | -56% (-36) | -21% (-57) | -37% (-49) |
| Grid ±20% (hidden) | -4% (-53) | -34% (-14) | -18% (-53) | -24% (-36) |
| Grid ±40% (hidden) | +22% (-26) | -19% (+2) | -4% (-39) | -1% (-13) |
| Daily 50-day trend (hidden) | -8% (-61) | -9% (+15) | +50% (+14) | +36% (+25) |
| Daily 100-day trend (hidden) | -16% (-69) | -5% (+18) | +46% (+10) | +34% (+23) |
| Daily 200-day trend (hidden) | -5% (-58) | +1% (+24) | +27% (-10) | +15% (+4) |
| Fade, keep position (not built) | +124% (+80) | +50% (+106) | +24% (-19) | -37% (-104) |
| Cash-and-Carry as built | -43% (-88) | -29% (+28) | -8% (-51) | -8% (-75) |
| Carry, never switch (not built) | +0% (-44) | +2% (+58) | +6% (-37) | +4% (-63) |

### 26.2 By funding level

| Strategy | Funding low | Funding mid | Funding high |
|---|---|---|---|
| Drawdown Shield (shown) | -5% (-60) | -25% (+25) | +49% (+29) |
| Balanced Shield (shown) | +15% (-40) | -42% (+7) | +42% (+22) |
| Trend Composite (shown) | -4% (-59) | -18% (+31) | +25% (+5) |
| Breakout Rider (shown) | -7% (-63) | -6% (+44) | +43% (+23) |
| Funding Fade (shown, experimental) | +63% (-11) | +9% (+41) | -25% (-51) |
| Bull-Market Only (hidden) | +4% (-52) | -10% (+40) | +17% (-3) |
| Fast Shield rule (hidden) | -11% (-66) | -35% (+15) | +12% (-8) |
| 400h trend member (reference) | -4% (-59) | -26% (+24) | +23% (+3) |
| Grid ±10% (hidden) | -29% (-71) | -53% (-1) | -31% (-60) |
| Grid ±20% (hidden) | -5% (-47) | -37% (+15) | -33% (-63) |
| Grid ±40% (hidden) | +15% (-27) | -10% (+41) | -16% (-45) |
| Daily 50-day trend (hidden) | +3% (-12) | -31% (-30) | +88% (+47) |
| Daily 100-day trend (hidden) | +13% (-1) | -51% (-51) | +90% (+49) |
| Daily 200-day trend (hidden) | +2% (-12) | -19% (-19) | +46% (+5) |
| Fade, keep position (not built) | +70% (-4) | +23% (+54) | -16% (-41) |
| Cash-and-Carry as built | -40% (-114) | -22% (+10) | +2% (-24) |
| Carry, never switch (not built) | +1% (-73) | +2% (+34) | +7% (-19) |

### 26.3 By year

| Strategy | 2022 | 2023 | 2024 | 2025 | 2026 (Q1) |
|---|---|---|---|---|---|
| Drawdown Shield (shown) | -21% (+61) | +56% (-60) | +51% (-26) | -51% (+10) | -34% (+75) |
| Balanced Shield (shown) | -58% (+24) | +92% (-24) | +56% (-20) | -55% (+6) | -90% (+18) |
| Trend Composite (shown) | -21% (+61) | +40% (-76) | +19% (-58) | -29% (+32) | -33% (+76) |
| Breakout Rider (shown) | -19% (+63) | +54% (-62) | +25% (-52) | -11% (+50) | -31% (+77) |
| Funding Fade (shown, experimental) | +52% (+113) | +29% (-61) | +9% (-66) | -32% (-41) | +49% (+146) |
| Bull-Market Only (hidden) | -9% (+72) | +34% (-82) | +3% (-73) | -11% (+50) | -13% (+95) |
| Fast Shield rule (hidden) | -41% (+41) | +29% (-87) | +21% (-56) | -46% (+15) | -57% (+51) |
| 400h trend member (reference) | -18% (+64) | +39% (-77) | +24% (-52) | -48% (+13) | -31% (+78) |
| Grid ±10% (hidden) | -60% (+30) | -5% (-122) | -20% (-97) | -60% (+3) | -72% (+38) |
| Grid ±20% (hidden) | -54% (+36) | +4% (-112) | -10% (-88) | -37% (+26) | -56% (+54) |
| Grid ±40% (hidden) | -27% (+62) | +19% (-97) | +6% (-71) | -12% (+51) | -29% (+81) |
| Daily 50-day trend (hidden) | -49% (+21) | +95% (-23) | +58% (-20) | -26% (+37) | -71% (+38) |
| Daily 100-day trend (hidden) | -58% (+12) | +73% (-45) | +60% (-18) | -28% (+34) | -9% (+101) |
| Daily 200-day trend (hidden) | -23% (+47) | +52% (-66) | +50% (-28) | -48% (+15) | -1% (+109) |
| Fade, keep position (not built) | +63% (+123) | +39% (-50) | +19% (-57) | -23% (-32) | +58% (+155) |
| Cash-and-Carry as built | -35% (+26) | -13% (-103) | -4% (-80) | -24% (-34) | -39% (+57) |
| Carry, never switch (not built) | +1% (+62) | +4% (-86) | +6% (-70) | +3% (-7) | +0% (+97) |

### 26.4 What the tables say, strategy by strategy

**Read this first.** With labels known a day in advance, no strategy's gap between its best and worst regime was larger than you get by labelling days at random (26.7). The patterns below describe one market cycle and may be noise.

**Bear market, volatile (crashes, panics).** Holding made +52% a year here (basket) on the following days, because sharp drops were often followed by rebounds.
- **Funding Fade** made the most: +118% a year (+74 vs holding BTC+ETH). The keep-position variant made +124%.
- Every trend tool trailed holding by 52 to 102 points, because it was in cash for the rebounds.
- Only the ±40% grid (+22%) and Balanced Shield (+1%) were above zero among the long-only tools.

**Bear market, calm (slow decline).** Holding lost −26% a year.
- Drawdown Shield made +25% (+51 vs hold), and the 400h trend member +23%.
- Funding Fade made +38%.

**Bull market, volatile (wild rallies).** Holding made +34%.
- The daily 50-day and 100-day rules beat holding: +50% and +46% (+14 and +10).
- The hourly trend tools trailed by 20 to 48 points.

**Bull market, calm (steady uptrend).** Holding made +13%.
- The daily 50-day and 100-day rules made +36% and +34% (+25 and +23). Breakout Rider made +32% (+19).
- **Funding Fade did worst of all: −46% a year (−114 vs hold).** Its 2025 loss came from this regime.

**By funding level:**
- **High funding** favors trend-following: daily 100-day +90%, daily 50-day +88%, Drawdown Shield +49%, Breakout Rider +43%. Funding Fade lost (−25%).
- **Low funding:** Funding Fade made +63%, but that is still 11 points behind holding BTC+ETH on those days.
- The carry trade only earns when funding is high (+2% as built, +7% when held permanently).

**Grid bot:** the ±10% and ±20% grids lost money in every regime. The ±40% grid made money only in crashes (+22%) and when funding was low (+15%), and it trailed holding in both bull regimes.

**Cash-and-Carry held permanently:** a steady 0–7% a year in every condition, with no regime where it shines.

### 26.6 The grid bot in choppy markets

**The idea being tested:** grid bots should do well in choppy markets. The earlier grid tests had two weaknesses:
- **They used daily bars.** A grid earns from back-and-forth moves, and on daily bars each grid line can fill at most once a day, so intraday swings were missed.
- **They never labelled "choppy" markets.**

[grid_chop.py](../scripts/research/buy_and_hold_study/grid_chop.py) fixes both:
- It reruns the grid bot's real code (`trading/grid.rs`) on **hourly** bars for all 35 coins, at ±5/10/20/40%.
- It labels each day by the **30-day efficiency ratio**: how far price got, divided by how far it travelled.
  - **Choppy:** 0.11 or lower (price moved a lot but went nowhere).
  - **Trending:** above 0.24.
- Each day is labelled twice: from the *last* 30 days (known in advance, so a bot can act on it), and from the *next* 30 days (hindsight).

**First, the simulator works.** On a made-up market that only swings ±3% a day with no trend, the grid made +26% (±5%) and +35% (±10%) in four months. In a pure range, the idea is right.

**On real crypto, 2022–2026** (0.10% maker fee per fill, yearly return, difference vs holding in brackets):

| Grid | Overall | Choppy (known) | Trending (known) | Choppy (hindsight) | Coins positive |
|---|---|---|---|---|---|
| ±5% | −193% | −173% (−121) | −226% (−294) | −220% (−155) | 0/35 |
| ±10% | −63% | −59% (−7) | −73% (−140) | −88% (−23) | 0/35 |
| ±20% | −15% | −22% (+30) | −3% (−71) | −39% (+25) | 7/35 |
| ±40% | +1% | −10% (+42) | +14% (−54) | −22% (+43) | 19/35 |

With a 0.02% maker fee (a high-volume or discounted account), every row improves by roughly 8 to 80 points, depending on width:

| Grid | Overall | Choppy (known) | Coins positive |
|---|---|---|---|
| ±10% | −34% | −34% | 0/35 |
| ±20% | −6% | −14% | 12/35 |
| ±40% | +3% | −8% | 22/35 |

**Why choppy didn't mean profitable:**

1. **Crypto "chop" is still wider than most grid bands.** The median coin's 30-day high-to-low range was 44% (22% for Bitcoin). A ±5% or ±10% grid spans only 10–20%, so it keeps getting knocked out of its band. Each time, it sells what it bought on the way down, at a loss, and restarts.
2. **Even inside the band, the grid holds the coin.** On days when the *next* 30 days stayed fully inside the band (hindsight), the ±10% grid still lost −23% a year. Holding lost −22% on those same days. A spot grid is partly a long position, and most coins drifted down while ranging. The intraday profits were too small, after fees, to offset that.
3. **Wide grids do best, but mostly because they hold less coin.** The ±40% grid was the only one near break-even. It lost less than holding in choppy markets (+42 vs hold), but it lagged badly in trends.

**Bitcoin is the one case that looks useful:**

| Bitcoin grid | Yearly return | Holding BTC | Days the next 30 days stayed in the band |
|---|---|---|---|
| ±20% | **+7.9%** | +27.3% | 86% |
| ±40% | +4.2% | +27.3% | 99% |
| ±10% | −12.0% | +27.3% | 44% |

**For an AI picking strategies:**
- A grid is worth considering only on a low-volatility coin like Bitcoin, with a band wider than its recent 30-day range (around ±20% for BTC), and with low fees.
- It earns a modest return in sideways markets, but much less than holding in any uptrend, and it loses in a downtrend because it holds the coin.
- "Choppy" by the efficiency ratio alone wasn't enough to make money. **Range width relative to the band, fees, and the coin's drift mattered more.**

All of these buckets are in `strategy_conditions.json` under `grid_hourly` (read them with `strategy_conditions::grid_hourly()`).

### 26.5 Rules of thumb for an AI picking strategies (hypotheses to test, not rules)

1. **None of these regime differences is proven.** At a one-day lag they did not beat a random-label placebo (26.7). Treat each one as a hypothesis to confirm on new data, never as a reason to switch by itself.
2. **The most consistent pattern is Funding Fade in a steady bull: keep it off.** It was the worst strategy there both before and after the look-ahead fix (−156 then −114 vs hold).
3. **Funding Fade did best in bear markets** (+118% in crashes, +38% in slow declines). The pattern survived the fix, but at about a third of the size it had before.
4. **High funding: trend-following did best and fading lost.** This held before and after the fix.
5. **Any switch costs money, and the live regime label is unstable.** The 7-day classifier shown to the strategist usually changes within a day (26.7). Section 15.8 showed that picking the rule each quarter from past data was not significant. The AI strategist's automatic switching gate stays closed until a switching policy passes its own out-of-sample test.

### 26.7 Correction: same-day labels (2026-11-24)

**What was wrong.** The first version of these tables labelled each day using that same day's close, and then measured that day's return.
- A big down day pushes Bitcoin below its 200-day average and lifts its volatility. So the day was labelled "crash" *because of* its own move.
- Strategies that were in cash on that day then looked great in "crashes."
- That inflated every regime edge. Funding Fade's crash result fell from +224 to +74 points vs holding once the label was taken from the previous day. Trend Composite's went from +29 to −80.
- The DEANDREE (2020) regime buckets (`deandree_41` in the JSON) had the same problem and were regenerated the same way.

**Placebo check.** [regime_persistence.py](../scripts/research/buy_and_hold_study/regime_persistence.py) shifted the regime labels to 200 random start dates. This keeps how long regimes last but breaks any link to returns.
- At a one-day lag, no strategy's best-minus-worst regime gap beat the placebo.
- The share of placebo runs at least as large as the real gap ranged from 0.20 (Drawdown Shield) and 0.23 (Funding Fade) up to 0.95 (±20% grid).

**How long regimes last.**
- *This section's BTC regime* lasts 5.5 days at the median (16 on average). Once a regime has lasted 3 to 5 days, about 17 to 19 days usually remain. That is long enough to act on, if an edge existed.
- *The live 7-day classifier* that the strategist is shown (`regime::classify_current`, ADX/volatility on 168 hourly bars) lasts about 1 day at the median and changes about 310 times per coin per year. Whether it changes in the next 12 hours doesn't depend on how long it has lasted, so waiting for confirmation does not help. With the default guardrails (12h reviews, 2 agreeing reviews, 72h cooldown), 97% of the regimes the AI could act on end before the cooldown does. The strategist prompt now labels it as context only.

---

## 27. Composite churn fix and a yield on idle cash (2026-11-23)

Script: `scripts/research/buy_and_hold_study/composite_churn_study.py`. Output: `results/composite_churn_study_out.txt`. Data: 35 Binance coins, 1h bars, 2022-07 to 2026-03, 10 bps per side. Each run uses the live `composite::step` code.

**Where the churn came from** (measured before any fix was tried). Run alone without vol scaling, each member trades this often per year: 200-bar MA ~290 times, 400-bar MA ~200, Donchian ~12, bull regime ~10. So the churn comes from the two hourly moving-average members flipping on every crossing.

**The fix, chosen before seeing results:** `confirm_days = 2` on both MA members. A member only switches after the close has stayed on the new side of its average for 2 days. The 2 days come from Hui & Chan's confirmation wait and match the regime member's existing hysteresis. 3 days was run only as a sensitivity check. The setting is new and opt-in (`MemberSpec::TrendMa.confirm_days`, default 0), and the catalog presets are unchanged.

**Cash yield** is an assumption, not something the engine does today. Idle cash is assumed to earn 3%/yr, roughly what a permanent BTC+ETH carry earned in §25 (that figure was picked after the fact).

Medians over 35 coins:

| variant | cash yield | turnover/yr | trades/yr | Sharpe | CAGR | max DD |
|---|---|---|---|---|---|---|
| default | 0% | 105× | 477 | 0.17 | −0.5% | 47% |
| default | 3% | 105× | 477 | 0.23 | +1.7% | 46% |
| confirm 2d | 0% | 15× | 78 | 0.24 | +2.2% | 49% |
| confirm 2d | 3% | 15× | 78 | 0.30 | +4.6% | 48% |
| confirm 3d (sensitivity) | 0% | 14× | 69 | 0.14 | −0.9% | 50% |
| buy-and-hold | — | — | — | 0.10 | −31.9% | 93% |

**Paired, coin by coin** (Sharpe change vs default with no yield):
- confirm 2d: median −0.03, better on 15 of 35 coins.
- confirm 3d: median −0.04, better on 14 of 35.
- 3% cash yield alone: median +0.06, better on 35 of 35.

**What it says**

- The confirmation wait removes about 85% of turnover and fees. Risk-adjusted return does not improve: the money saved on fees is lost to entering and exiting 2 days later. The pre-fee Sharpe of 0.48 came from fast reactions, and that speed was never tradeable after costs. The higher cross-coin median for 2d is not confirmed by the paired comparison, and 3d is worse, so there is no consistent improvement. Fewer trades still help in live trading: less slippage beyond the 10 bps assumption, fewer failed orders, a more readable journal. That is an operational argument, not a performance one. Result: keep `confirm_days` as a user option, leave it out of the presets, and don't send it to the gate on this evidence.
- Earning a yield on idle cash is the only robust improvement: it helped on every coin. The composite is in cash about 75% of the time, so any rate earned on that cash adds almost directly to return.
- "Beats holding" on 30–32 of 35 coins reflects this period and universe, not skill. The median coin lost 32%/yr from 2022-07 to 2026-03. Against BTC, or over another period, the picture differs (see §§1–3 and the SPA study). Nothing here changes the conclusion that the composite is a drawdown tool.

Caveats: in-sample, survivor coin list, not a gate run. The Bonferroni count does not change, because no gate test was run.

## Sources

- Jegadeesh & Titman (1993), *Returns to Buying Winners and Selling Losers*, Journal of Finance.
- Moskowitz, Ooi & Pedersen (2012), *Time Series Momentum*, Journal of Financial Economics.
- Asness, Moskowitz & Pedersen (2013), *Value and Momentum Everywhere*, Journal of Finance.
- Cover (1991), *Universal Portfolios*, Mathematical Finance; MacLean, Thorp & Ziemba (eds.), *The Kelly Capital Growth Investment Criterion*.
- Bailey, Borwein, López de Prado & Zhu (2015), *The Probability of Backtest Overfitting*, Journal of Computational Finance.
- Frazzini, Kabiller & Pedersen, *Buffett's Alpha*, Financial Analysts Journal 74(4), 2018: [NBER w19681](https://www.nber.org/papers/w19681), [SSRN](https://papers.ssrn.com/abstract=3197185).
- Buffett–Protégé bet result: [Long Now Foundation](https://longnow.org/ideas/warren-buffett-wins-million-dollar-long-bet/), [CNN Money](https://money.cnn.com/2018/02/24/investing/warren-buffett-annual-letter-hedge-fund-bet/index.html).
- S&P Dow Jones Indices, SPIVA U.S. Scorecard: [Year-End 2024](https://www.spglobal.com/spdji/en/spiva/article/spiva-us-year-end-2024), [SPIVA research hub](https://www.spglobal.com/spdji/en/research-insights/spiva).
- Price data: FRED (NASDAQCOM, DGS10, DGS2, CBBTCUSD), Binance spot 5-minute klines.

Part 2:
- Dichtl, H. (2018 version), *Investing in the S&P 500 index: Can anything beat the buy-and-hold strategy?*, dichtl research & consulting working paper.
- Hansen, P.R. (2005), *A Test for Superior Predictive Ability*, Journal of Business & Economic Statistics 23, 365–380.
- Politis & Romano (1994), *The Stationary Bootstrap*, Journal of the American Statistical Association.
- Hui, E.C.M. & Chan, K.K.K. (2019), *Alternative trading strategies to beat "buy-and-hold"*, Physica A 534, 120800, [doi:10.1016/j.physa.2019.04.036](https://doi.org/10.1016/j.physa.2019.04.036).
- deandree (2020), *Is Buy and Hold Really the Best Strategy in Crypto?*, [Hackernoon](https://hackernoon.com/is-buy-and-hold-really-the-best-strategy-in-crypto-rtb3xrp).
- McLean, R.D. & Pontiff, J. (2016), *Does Academic Research Destroy Stock Return Predictability?*, Journal of Finance.
- Welch, I. & Goyal, A. (2008), *A Comprehensive Look at the Empirical Performance of Equity Premium Prediction*, Review of Financial Studies.
- FRED SP500 series (S&P 500 price index, 2016–2026).
