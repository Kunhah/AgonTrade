# EpochalQuant — X/Twitter Post Bank

_Built from `marketing/flagship_video_script.md` and `marketing/CONTENT_PLAN.md`. Same theme as the
YouTube channel: **the only crypto quant account that shows you what DOESN'T work, with the
receipts.**_

**Rules, same as for the videos:**
- Every number here comes from the script or content plan. Don't round, inflate or "improve" one.
  One wrong number and the honesty pitch dies.
- Never post a profit claim you can't show a walk-forward result for.
- Tone: rigorous, self-deprecating, "watch me kill my own results." No hype, no 🚀.
- `[LINK]` = video, blog post or free honest backtest page. Put it in the **last** tweet of a
  thread or in a reply, not in the hook, because X reaches fewer people with posts that start
  with a link.
- Attach a screenshot of the real terminal or file to any number when you can. A raw screenshot
  is the proof.
- Each tweet is in its own block so it can be copied. All are under 280 characters.

**Hashtags (`#:` line under each post):**
- Add the tags at the end of the tweet, after a blank line. Use 1–2 per post; with 3 or more the
  post looks spammy and X shows it to fewer people. Every post with tags is still under 280
  characters once they're added.
- In threads, only the first tweet gets hashtags. Replies get none.
- Core tags, use most often: `#CryptoTrading` `#AlgoTrading` `#Backtesting`
- Topic tags, use when the post is about that topic: `#RiskManagement` (drawdown/shield),
  `#QuantFinance` (Sharpe/stats), `#CryptoOptions` (condors/strangles), `#TradingBots` (bot
  claims), `#GridTrading`, `#MarketMaking`, `#Bitcoin` (BTC/ETH funding, bull/bear market),
  `#CUDA` (GPU posts; reaches devs/ML people)
- Never use `#crypto100x`, `#passiveincome`, `#signals` or other hype tags. They bring in the
  audience the brand is built against.

**Cadence suggestion:** 1 thread + 2–3 single posts per day while the flagship video is new. Then
1 thread per new video, plus single posts from the bank. Alternate "what fails" and "what to
actually do" posts so the feed is never all bad news.

---

## Part 1 — Threads

### Thread A — The flagship ("3.5 million backtests")

_Post on the day the flagship video goes live. Pin it._

```text
I ran 3.5 million crypto backtests on a $200 GPU.

Every single one was worthless. Including the one that made +63%.

Here's how I found out, and the one boring thing that survived 🧵
```

**#:** #CryptoTrading #Backtesting

```text
The fantasy every bot seller runs on:

Computers are fast. Markets have patterns. So just try every strategy and keep the ones that made money.

I had a GTX 1060 doing 761 full backtests per second. If an edge existed, brute force would find it.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
First crack: I ran the exact same search 3 times. Only change: the random seed.

Seed 0 survivors: SOL, DOGE, DOT, LTC
Seed 1 survivors: SOL, DOGE, DOT, AVAX

A real edge survives every run. This one changed when I re-rolled the dice.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Even the survivors didn't agree with themselves.

SOL, seed 0: trend_follow, +3.93% holdout
SOL, seed 1: adaptive, +0.83% holdout

Same coin. Same data. Two different "winners."

The search wasn't finding an edge. It was finding whatever fit the noise.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
So I did what everyone does: more data, more compute.

500,000 configs per coin. The single best strategy on Bitcoin out of half a million:

In-sample +0.10%
Out-of-sample +0.07%

A tenth of a percent. There was nothing in that search space to find.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Then DOGE showed me the trap that gets everyone.

Rank 1: +42.19% out of sample.
Max drawdown: 75.74%.

My ranking ignored drawdown, so it "won" by riding an ~80% collapse and recovering. The number was real and completely useless.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Worse: I scored the 12 strategies my own product was already advertising.

12 of 12: FRAGILE.

The strategies I was shipping didn't pass their own test.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
So I rebuilt everything to be honest:

• 7 random seeds
• 17 months of data kept out of ranking
• Gates on drawdown, beating buy-and-hold, Monte Carlo profit odds

DOGE: +63.2%, 11.3% max DD, Sharpe 1.10, 67% MC odds.

I thought I'd found it. I was about to ship it.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
One hole left.

I kept those 17 months out of ranking, but I ran the search 7 times and kept what survived.

Once you pick across runs by holdout performance, the holdout becomes part of the target. It leaked, slowly and quietly.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
So I locked 20% of the data away BEFORE the search started. Touched it exactly once, at the very end.

The verdict:

0 of 400 winners pass on ANY symbol.
DOGE +63.2% → −42% to −49%.
Deflated Sharpe ≤ ~0 everywhere.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Deflated Sharpe is the heart of it.

If you tried 20,000 configurations, a Sharpe of 1.10 is exactly what you'd expect from the luckiest of 20,000 coin flips.

The number was never wrong. It just never meant anything.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
And it wasn't one test:

• Shorting: 0 survived a recurrence check
• 15m / 1h / 4h: 0 survivors on the majors
• An ETH strategy at +128%: one lucky fold. Honest rolling tests: −5%

I checked from 5 different angles and got the same answer every time.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
What survived?

Risk management. Hold above a slow moving average, go to cash below, size down when volatility spikes.

Drawdown cut from 74% to 46%, on 18 of 18 coins and 86 of 90 walk-forward folds.

It won't make you rich. It makes holding survivable.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Plus one small directional edge: fading crowded funding on BTC & ETH.

t = 3.36. Net Sharpe ~1.15 after costs. Majors only, small, needs pooling to even show up.

But real.

Everything exciting was noise. Only the boring stuff survived.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Every other tool shows you a backtest. A backtest is the easiest number in finance to fake.

We show you the walk-forward verdict on data the search never saw, including when the answer is no.

Full video, with every number on screen: [LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread B — "The Backtest Lie: How +63% Becomes −42%"

```text
The same strategy. The same code.

Backtest: +63.2%
Data it had never seen: −42%

The gap between those two numbers is the whole crypto bot industry. 🧵
```

**#:** #Backtesting #TradingBots

```text
Most people think a "holdout" is data you didn't train on.

Wrong. A holdout is data you never LOOKED at while making choices.

Look at it twice, pick the version that did best, and it's just more training data.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
That's exactly what I did. I kept 17 months out of the ranking, then ran the search 7 times and kept the runs that did well on those 17 months.

The holdout leaked into the choice. Nothing looked wrong, and every check passed.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
The fix is boring:

1. Split off the final 20% BEFORE you start
2. Seal it
3. Do all your searching, tuning and picking on the rest
4. Open the sealed data once
5. Accept what it says, even if it ruins your month
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
When I did that, 0 of 400 "winners" survived on any coin.

If your backtest was never tested on data it truly never saw, you don't know whether it works.

Write-up: [LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread C — The deflated Sharpe ratio

```text
A Sharpe ratio of 1.10 sounds great.

It means nothing if you tried 20,000 strategies to find it.

The stat that kills 99% of backtested strategies, explained in 6 tweets 🧵
```

**#:** #QuantFinance #Backtesting

```text
Imagine 20,000 people flipping a coin 100 times.

Someone will get 65 heads. Maybe 70.

They're not a coin-flipping genius. They're just the luckiest of 20,000.

That's what your best backtest is.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
The deflated Sharpe ratio corrects your Sharpe for how many things you tried.

Tried 1 strategy and got Sharpe 1.1? Maybe interesting.
Tried 20,000 and kept the best Sharpe 1.1? That's exactly what luck predicts.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
The cruel twist: the faster your backtester, the harsher the discount.

My GPU did 761 backtests a second. That made it great at finding lucky results.

More compute doesn't find more edge. It finds more luck that looks like edge.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
My result, across every coin I tested: deflated Sharpe ≤ ~0.

The search was measuring how thorough it was, not the market.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
If a bot vendor shows you a Sharpe ratio, ask one question:

"How many configurations did you try before you found this one?"

If they can't answer, the Sharpe is meaningless.

Full explainer: [LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread D — "My +25%/yr options strategy was a lie (I deleted the crashes)"

```text
I built an options strategy that made 25% a year selling crypto volatility.

92% win rate. A t-stat of 25. That's supposed to be impossible.

Then I added two months of data I'd been missing and watched it die 🧵
```

**#:** #CryptoOptions #AlgoTrading

```text
Short strangles / iron condors. +25.5%/yr. 89–100% win rates.

It looked real. It looked like income.

The warning sign I almost ignored: my volatility data started October 2023.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
October 2023 means no LUNA and no FTX.

I was testing a strategy that loses in crashes on the only stretch of data with no crash in it.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
I fetched the missing history. DVOL spikes to 114 on the LUNA and FTX dates.

Re-ran:

Return: +25.5% → +12.6%
t-stat: 25.52 → 0.70

The edge halved, and the statistical significance was gone.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
What's actually going on: it only makes money selling EXPENSIVE volatility, right after a vol spike.

Selling into a calm market loses. Half the trades were the losing kind.

It's a regime strategy pretending to be steady income.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
The worst part: hold a naked seller through a −40% month (an ordinary crypto crash).

You lose 25–48% in that ONE trade.

The strategy makes +13%/yr. One crash erases 3–4 years of "income."
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
The fix: buy the wings. Same crash costs −9% instead of −45%.

But now you barely earn more than zero.

You pick one: cheap premium with a capped tail, or fat premium with a bomb attached.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
The lesson works for every strategy, not just options:

A strategy that only works in the years you measured isn't a strategy.

Check what your backtest window is missing before you trust it.

[LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread E — Drawdown Shield ("hold crypto without the −75%")

```text
After 3.5 million failed backtests, the only thing that reliably worked wasn't a signal.

It was not losing too much.

Here's the one rule that cut crypto drawdowns from 74% to 46% 🧵
```

**#:** #RiskManagement #Backtesting

```text
The rule is almost embarrassingly simple:

• Hold when price is above a slow moving average
• Go to cash when it's below
• Size down when volatility spikes

No indicator soup and no AI.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Tested walk-forward, on data it wasn't tuned on:

Average max drawdown: 74% (hold) → 46% (shield)
Drawdown cut on 18 of 18 coins
86 of 90 walk-forward folds
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
What it does NOT do: beat buy-and-hold on Sharpe.

In a raging bull you give back roughly 29 points. You will watch people who just held do better for a while.

That's the price of insurance.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Why it still matters: −75% needs +300% to get back to even.

−46% needs about +85%.

Most people don't quit crypto because of returns. They quit at the bottom of the drawdown.

The shield is how you stay in.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
"It doesn't make you rich. It makes holding survivable."

That's the only honest claim I can make about it, so it's the only one I'll make.

[LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread F — "Which strategy when" (the regime cheat sheet)

```text
Nothing beats a bull market except holding it.

I got to that conclusion five independent ways. Here's the honest crypto strategy cheat sheet: bull vs bear vs chop 🧵
```

**#:** #Bitcoin #AlgoTrading

```text
BULL: buy-and-hold wins. Every clever strategy we tested lags a sustained bull.

Grid bots, trend following, retuning, risk overlays: all behind.

If you're trying to beat a bull, the most likely outcome is that you just underperform it.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
CHOP / RANGE: grid bots come into their own.

Grid vs buy-and-hold in ranges: +18.7 vs +14.2.

Trend following gets whipsawed to death here.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
BEAR / DOWNTREND: this is where strategies earn their keep.

Grid: −53 vs buy-and-hold −194
Donchian trend following: −44 vs −194

Neither one "made money." They lost far less.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
So:

Bull → hold
Range → grid
Bear → trend following / cash

And across all of it, the edge is defense, not offense.

Your bot isn't a money printer. At best it's a seatbelt.

Full matrix: [LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread G — The one edge I could actually prove (funding fade)

```text
After disproving almost everything in crypto quant, I found exactly one directional edge that survives fees.

It's small and it only works on BTC and ETH. Here it is 🧵
```

**#:** #Bitcoin #AlgoTrading

```text
Perpetual futures have funding rates. When the crowd piles into one side, funding gets extreme.

Fading that crowded funding on BTC & ETH:

t = 3.36
Net Sharpe ~1.15 after costs
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
The fine print, because there's always fine print:

• Majors only
• Small effect
• Needs pooling across assets to even show up
• Run naively, it loses. The risk wrapper is what makes it work.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
It also broke in 2025.

Adding an order-flow imbalance filter took the loss from −74% to −9%.

So even the one edge that's real needs maintenance and a risk wrapper. You can't set it and forget it.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
That's what a real crypto edge looks like: small, specific, and found only after you've disproved everything exciting.

If someone's edge is huge, general and effortless, ask to see the walk-forward.

[LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread H — Market making loses before you pay a fee

```text
"Just provide liquidity and collect the spread."

I tested crypto market making. It loses money before you pay a single fee 🧵
```

**#:** #MarketMaking #CryptoTrading

```text
The raw edge was negative before fees.

Why: a normal 5-minute price range is far wider than the spread you're collecting.

You earn pennies on each fill and give back dollars when price moves through you.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
That's adverse selection. You get filled exactly when someone knows more than you.

The buyer who hits your ask right before a pump wasn't lucky. You were the liquidity they needed.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
Deflated Sharpe: −8.3.

Not "slightly negative" or "needs tuning." This is a strategy that loses, and testing more versions won't save it.

We test this so you don't have to run it. [LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread I — "Just retune the bot constantly"

```text
"The market changed, just retune the bot."

I tested constant retuning. It works, but not the way you think 🧵
```

**#:** #TradingBots #AlgoTrading

```text
Retuning wins when the asset falls. It lags when the asset rises.

It beats holding in fewer than half of months.

So it isn't adapting to find profit. It's mostly getting out of the way of crashes.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
That's the same answer every other test gave me:

Adapting is useful for avoiding crashes, not for generating alpha.

If you retune your bot weekly hoping to find the next edge, you're mostly fitting last week's noise.

[LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

### Thread J — Cross-sectional momentum ("the edge that wasn't")

```text
I found a crypto momentum strategy at +15%.

Then I changed one thing and it went to −10%.

Watch me kill my own result 🧵
```

**#:** #AlgoTrading #CryptoTrading

```text
Cross-sectional momentum: buy the coins that went up most, short the ones that went down most.

+15% in the backtest. Looked like a classic, well-documented factor.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
The standard check: skip the most recent week when ranking.

+15% → −10%.

The whole "edge" was one-week continuation. Coins that pumped last week pumped a bit more this week, and nothing else was there.
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

```text
One small robustness check turned a positive result into a negative one.

That's why we publish the checks, not just the result.

[LINK]
```

**#:** none (mid-thread). Only the first tweet of a thread gets hashtags.

---

## Part 2 — Single posts

### The big numbers (hooks)

```text
This strategy made +63% in a backtest and −42% in real life.

Same code.
```

**#:** #Backtesting #AlgoTrading

```text
3.5 million backtests.

Zero survived the honest test.
```

**#:** #Backtesting #CryptoTrading

```text
I built a CUDA backtester to find the edge.

It proved there wasn't one.
```

**#:** #CUDA #Backtesting

```text
0 of 400 "winning" strategies survived data the search had never touched.

Not on BTC. Not on ETH. Not on any of the 8 coins.
```

**#:** #AlgoTrading #CryptoTrading

```text
Out of 500,000 strategies on Bitcoin, the best one made +0.07% out of sample.

That's not a failure. It's what a search space with nothing in it looks like.
```

**#:** #Backtesting #AlgoTrading

```text
A $200 gaming GPU can run 761 full crypto backtests per second.

That's not a superpower. It's 761 chances per second to fool yourself.
```

**#:** #CUDA #Backtesting

```text
I ran the same search twice with a different random seed.

Different coins won. Different strategies won.

If your edge changes when you re-roll the dice, you don't have an edge.
```

**#:** #Backtesting #AlgoTrading

```text
Every exciting result I found in crypto was noise.

Every boring one survived.
```

**#:** #CryptoTrading #AlgoTrading

### Backtests & overfitting

```text
A backtest is the easiest number in finance to fake.

You don't even have to lie. You just have to try enough things.
```

**#:** #Backtesting #CryptoTrading

```text
3Commas shows you a backtest.

We show you the walk-forward verdict, including when the answer is no.
```

**#:** #Backtesting #CryptoTrading

```text
Questions to ask before trusting any bot's backtest:

1. How many configs were tried?
2. Was the holdout locked BEFORE the search?
3. What's the max drawdown?
4. Does it beat buy-and-hold?
5. Does it survive a different random seed?
```

**#:** #RiskManagement #Backtesting

```text
A holdout you've looked at twice isn't a holdout.
```

**#:** #Backtesting #CryptoTrading

```text
The more strategies you test, the more impressive your best one looks, and the less it means.
```

**#:** #AlgoTrading #CryptoTrading

```text
"Out-of-sample" doesn't mean much if you picked the version that did best out-of-sample.

At that point it's in-sample with extra steps.
```

**#:** #Backtesting #CryptoTrading

```text
My search wasn't measuring the market.

It was measuring how thorough the search was.
```

**#:** #CryptoTrading #AlgoTrading

```text
An ETH strategy showed +128%.

It was one lucky in-sample fold. Honest rolling tests: −5%.
```

**#:** #Backtesting #AlgoTrading

```text
Shorting strategies: 0 survived.
15m, 1h, 4h timeframes: 0 survived on the majors.
Locked holdout: 0 of 400 survived.

Five different tests, all giving the same answer.
```

**#:** #Backtesting #AlgoTrading

```text
I scored the 12 strategies my own product was advertising.

12 of 12 came back FRAGILE.

So I pulled them. That's the job.
```

**#:** #AlgoTrading #CryptoTrading

```text
Bitcoin, Ethereum and BNB: no qualifying strategy across 700,000 tries.

Our catalog says so instead of showing you the least-bad one.
```

**#:** #AlgoTrading #CryptoTrading

### Drawdown & risk

```text
The winner and the loser had the same 27% win rate.

Drawdown was the difference.
```

**#:** #RiskManagement #CryptoTrading

```text
+42% out of sample sounds great.

With a 76% drawdown along the way, nobody actually holds that position long enough to get the +42%.
```

**#:** #RiskManagement #Backtesting

```text
Most strategies don't fail because they lose. They fail because you can't stomach the drawdown and quit at the bottom.
```

**#:** #RiskManagement #TradingBots

```text
−75% needs +300% to break even.

That math is why risk management beat every signal I tested.
```

**#:** #RiskManagement #CryptoTrading

```text
The only thing that survived honest testing was risk management. Not signal.
```

**#:** #RiskManagement #CryptoTrading

```text
Drawdown cut on 18 of 18 coins.
86 of 90 walk-forward folds.

Not a single new indicator involved. Just a moving average and a volatility check.
```

**#:** #RiskManagement #Backtesting

```text
Your crypto bot isn't a money printer.

At best, it's a seatbelt.
```

**#:** #RiskManagement #TradingBots

### Regimes & strategy types

```text
Nobody beats a bull market except by holding it.

I ran the numbers.
```

**#:** #Bitcoin #CryptoTrading

```text
Your grid bot is a bear-market tool.

Grid vs buy-and-hold in a downtrend: −53 vs −194.
In a bull it loses to just holding.
```

**#:** #GridTrading #TradingBots

```text
Trend following isn't alpha. It's crash insurance.

Donchian in a downtrend: −44.
Buy-and-hold: −194.
```

**#:** #RiskManagement #AlgoTrading

```text
Iron condors win 90% of the time, until the other 10% wipes you out.
```

**#:** #CryptoOptions #CryptoTrading

```text
One ordinary −40% crypto month can wipe out 3–4 years of options "income."
```

**#:** #CryptoOptions #CryptoTrading

```text
This options strategy won 92% of the time.

Then I added the two months of crash data it had been missing.
```

**#:** #CryptoOptions #AlgoTrading

```text
My options backtest started October 2023.

No LUNA. No FTX.

I was testing a crash-sensitive strategy on the only window without a crash.
```

**#:** #CryptoOptions #Backtesting

```text
Market making loses money before you pay a single fee.
```

**#:** #MarketMaking #CryptoTrading

```text
Constant retuning beats holding in fewer than half of months.

It wins when the asset falls and lags when it rises. It avoids crashes; it doesn't create alpha.
```

**#:** #AlgoTrading #CryptoTrading

### The honest-brand / positioning posts

```text
Every crypto bot channel hides the same thing: the backtest isn't the walk-forward.
```

**#:** #Backtesting #TradingBots

```text
Most quant accounts post their wins.

I post the strategies I killed, with the numbers that killed them.
```

**#:** #AlgoTrading #CryptoTrading

```text
I could sell you the +63% bot.

The backtest is real. It just lost 42% on data it had never seen.

So I'm not selling it.
```

**#:** #Backtesting #TradingBots

```text
The most valuable feature in a trading tool is the one that tells you NO.
```

**#:** #CryptoTrading #AlgoTrading

```text
If a strategy can't survive a locked holdout, it doesn't go live. No exceptions, including my own favorites.
```

**#:** #Backtesting #AlgoTrading

```text
Publishing negative results is unglamorous.

It's also the only way you'd ever know which positive results to trust.
```

**#:** #CryptoTrading #AlgoTrading

```text
Real crypto edges are small, specific and boring.

If someone's is huge, general and effortless, ask for the walk-forward.
```

**#:** #Backtesting #CryptoTrading

### Engagement / questions

```text
Honest question for algo traders:

How many configurations did you try before finding the strategy you're running now?

(Be honest. Mine was 3.5 million.)
```

**#:** #AlgoTrading #CryptoTrading

```text
Which would you rather run?

A) +63% backtest, never tested on unseen data
B) Drawdown cut from 74% to 46%, tested on 86 of 90 unseen folds

Most people say B and then buy A.
```

**#:** #RiskManagement #Backtesting

```text
What's the worst gap you've seen between a backtest and live trading?

Mine: +63.2% → −42%.
```

**#:** #Backtesting #CryptoTrading

```text
Bot vendors: post your strategy's deflated Sharpe and how many configs you tested.

I'll go first: ≤ ~0, ~20,000 configs per search.
```

**#:** #QuantFinance #TradingBots

---

## Part 3 — Video promo posts

_One per video, using the content plan's title and hook. Post with the thumbnail or a 20–30s
clip._

```text
NEW VIDEO

I ran 3.5 million crypto backtests on a $200 GPU. They all failed, including the one that made +63%.

Every number on screen is a real file on disk.

[LINK]
```

**#:** #CUDA #Backtesting

```text
NEW VIDEO

The Backtest Lie: how +63% becomes −42%.

Why a holdout you looked at twice isn't a holdout, and how to lock one properly.

[LINK]
```

**#:** #Backtesting #CryptoTrading

```text
NEW VIDEO

The stat that kills 99% of strategies: the deflated Sharpe ratio.

Sharpe 1.10 = the luckiest of 20,000 coin flips.

[LINK]
```

**#:** #QuantFinance #AlgoTrading

```text
NEW VIDEO

Market making loses money before you pay a single fee.

Deflated Sharpe: −8.3. Here's why.

[LINK]
```

**#:** #QuantFinance #MarketMaking

```text
NEW VIDEO

Iron condors: picking up pennies in front of a steamroller.

89–100% win rates, but only 15 trades and no vol crash in the sample.

[LINK]
```

**#:** #CryptoOptions #CryptoTrading

```text
NEW VIDEO

My +25%/yr options strategy was a lie. I'd accidentally left the crashes out of the data.

t-stat 25.52 → 0.70 after adding back LUNA and FTX.

[LINK]
```

**#:** #CryptoOptions #AlgoTrading

```text
NEW VIDEO

The one crypto edge I could actually prove.

Funding fade on BTC & ETH: t = 3.36. And how an order-flow filter fixed its 2025 loss (−74% → −9%).

[LINK]
```

**#:** #Bitcoin #CryptoTrading

```text
NEW VIDEO

I tested "just retune the bot constantly."

It works, but only defensively: it beats holding in fewer than half of months.

[LINK]
```

**#:** #TradingBots #AlgoTrading

```text
NEW VIDEO

Cross-sectional momentum: the edge that wasn't.

+15% → −10% after one standard robustness check.

[LINK]
```

**#:** #AlgoTrading #CryptoTrading

```text
NEW VIDEO

The honest crypto strategy cheat sheet: bull vs bear vs chop.

Short version: nothing beats a bull except holding it.

[LINK]
```

**#:** #Bitcoin #AlgoTrading

```text
NEW VIDEO

Grid bots are secretly a bear-market tool.

Range: +18.7 vs +14.2 for buy-and-hold.
Downtrend: −53 vs −194.

[LINK]
```

**#:** #GridTrading #TradingBots

```text
NEW VIDEO

Trend following is crash insurance, not alpha.

Donchian in a downtrend: −44 vs −194 for buy-and-hold.

[LINK]
```

**#:** #RiskManagement #AlgoTrading

```text
NEW VIDEO

Hold crypto without the −75%.

Drawdown 74% → 46% on 18 of 18 coins, 86 of 90 walk-forward folds. And the honest bull-market cost.

[LINK]
```

**#:** #RiskManagement #Backtesting

```text
NEW VIDEO

What actually beats buy & hold in a crypto bull market?

Nothing. Proven with our data.

[LINK]
```

**#:** #Bitcoin #CryptoTrading

---

## Part 4 — Replies (for joining other threads)

_Use these when someone posts a too-good bot backtest, a "92% win rate" claim, and so on. Reply
to make a point, not to dunk on the person._

```text
Nice curve. How many configurations were tested before this one was picked? That number matters more than the return.
```

**#:** none. Hashtags in replies look like spam.

```text
What's the max drawdown on this? I've had a +42% result that hid a 76% drawdown.
```

**#:** none. Hashtags in replies look like spam.

```text
Was the holdout locked before the search started, or just left out of the ranking? I learned the difference the hard way: +63% → −42%.
```

**#:** none. Hashtags in replies look like spam.

```text
High win rates make me nervous. My options strategy won 92% of the time, and one −40% month would have cost 25–48% in a single trade.
```

**#:** none. Hashtags in replies look like spam.

```text
Does it beat buy-and-hold over the same window? In a bull market almost nothing does. I tested that a lot of ways.
```

**#:** none. Hashtags in replies look like spam.

```text
Try re-running the search with a different random seed. If different strategies win, the edge is noise. Happened to me on every coin.
```

**#:** none. Hashtags in replies look like spam.
