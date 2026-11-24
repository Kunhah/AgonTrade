-- Restructures four research posts into the formats that rank (AEO audit, steps 7 and
-- the structure pass of 2026-11-15, owner-approved): answer first, a Key takeaways box,
-- numbered steps or items, a table, and an FAQ whose answers run 2-4 sentences.
--
-- Why a script: the site prerenders posts from marketing/blog-posts/*.html, but the app
-- then replaces each post with the database row in the browser, and the backend seed
-- uses ON CONFLICT DO NOTHING. Until the rows change, readers keep seeing the old, thin
-- versions. Same pattern as blog-posts-cleanup-2026-11-04.sql.
--
-- Backup of the previous files: marketing/blog-posts.backup-2026-11-11.tar.gz.
-- Run the preview first, inside the transaction, and check the counts (4 rows).

BEGIN;

-- 1. Preview: the rows this will change.
SELECT slug, published, title, length(content) AS before_chars
FROM blog_posts
WHERE slug IN ('overfitting-algorithmic-trading', 'funding-rates-explained', 'walk-forward-optimization-explained', 'monte-carlo-backtesting')
ORDER BY slug;

-- 2. overfitting-algorithmic-trading
UPDATE blog_posts
SET title = '7 Signs Your Trading Strategy Is Overfit (and How to Test for Each)',
    excerpt = 'The seven warning signs that a backtest learned its sample instead of the market, and the test that exposes each one.',
    content = $agon$<p><strong>A trading strategy is overfit when it has learned the quirks of its historical sample instead of a repeatable market relationship. The clearest sign is a result that collapses on data it has never seen. The other six below can be tested before you risk money.</strong></p>

<h2>Key takeaways</h2>
<ul>
<li>An overfit strategy learned its sample, not the market; the clearest sign is a collapse on unseen data.</li>
<li>Seven signs each have a test: locked holdout, parameter perturbation, search count, trade concentration, other assets, realistic costs and a pre-registered hypothesis.</li>
<li>Let a failed test retire the idea instead of redesigning around it.</li>
</ul>
<p>Overfitting rarely looks like a mistake. It looks like careful work: more data, more parameters, a clean equity curve and a sensible story after the fact. Each sign below says what it looks like and how to test for it.</p>

<h2>1. Performance collapses out of sample</h2>
<p><strong>What it looks like:</strong> a strong backtest, then losses on later data. One configuration in our search showed +63.2% in the development search; tested once on locked data, it lost 42% to 49%. <strong>How to test:</strong> keep a final period the search never touches, and evaluate on it once, at the end. Past, hypothetical research results.</p>

<h2>2. The result depends on exact parameter values</h2>
<p><strong>What it looks like:</strong> a 14-period setting is excellent while 13 and 15 are poor. <strong>How to test:</strong> perturb each parameter slightly and rerun. A real relationship degrades gradually; an overfit one falls off a cliff.</p>

<h2>3. Many configurations were tried, and only the winner is reported</h2>
<p><strong>What it looks like:</strong> the best of hundreds or thousands of variants. With enough attempts, some will look excellent by chance. <strong>How to test:</strong> record how many configurations were searched, and discount the winner for it, for example with the Deflated Sharpe Ratio.</p>

<h2>4. A handful of trades drive the result</h2>
<p><strong>What it looks like:</strong> remove the best three trades and the strategy no longer works. <strong>How to test:</strong> count the trades and look at how much of the profit the largest winners explain.</p>

<h2>5. It works on one asset or one period only</h2>
<p><strong>What it looks like:</strong> a rule that thrives on one coin in one bull run. <strong>How to test:</strong> run the unchanged rule on other liquid assets and other years, including the conditions it was supposed to survive.</p>

<h2>6. It barely clears costs, or ignores them</h2>
<p><strong>What it looks like:</strong> a positive gross edge that disappears once fees, funding and slippage are included. <strong>How to test:</strong> apply realistic costs per trade, and add a margin, because live execution is usually worse than the model.</p>

<h2>7. The explanation came after the result</h2>
<p><strong>What it looks like:</strong> a story written to fit the curve, or a regime switch that was never itself tested out of sample. <strong>How to test:</strong> write the hypothesis and the success criteria before the test, and test any switching rule on unseen data, as its own strategy.</p>

<table>
<caption>Seven signs of overfitting and the test for each</caption>
<thead><tr><th>Sign</th><th>Test</th></tr></thead>
<tbody>
<tr><td>Collapses out of sample</td><td>Locked final holdout, evaluated once</td></tr>
<tr><td>Fragile parameters</td><td>Perturb each parameter and rerun</td></tr>
<tr><td>Best of many variants</td><td>Count the search; deflate the Sharpe</td></tr>
<tr><td>Few trades drive it</td><td>Remove the top winners; count trades</td></tr>
<tr><td>One asset or period</td><td>Unchanged rule on other assets and years</td></tr>
<tr><td>Barely clears costs</td><td>Realistic fees, funding, slippage, plus a margin</td></tr>
<tr><td>Story after the fact</td><td>Pre-registered hypothesis; test the switch itself</td></tr>
</tbody>
</table>

<h2>How do you respond when a strategy shows these signs?</h2>
<p>Pre-commit the evaluation, test across time and assets, lock the final holdout, and compare against a simple benchmark such as buy-and-hold on the same pair and period. Prefer strategies whose logic survives a modest change to its inputs. Most importantly, let a failed test retire the idea. In Agon, every strategy goes through backtest, Monte Carlo, walk-forward and paper trading, and must pass walk-forward validation before real-money mode is unlocked.</p>

<h2>Frequently asked questions</h2>
<h3>Is a strategy with many parameters always overfit?</h3>
<p>No. The warning sign is not the number of parameters but how much the result depends on their exact values and on the specific sample. A model with many parameters that survives small changes to them and a locked holdout is not, on that evidence, overfit.</p>
<h3>Can walk-forward testing prevent overfitting?</h3>
<p>It reduces it, but repeatedly redesigning a strategy after looking at walk-forward results reintroduces it. Keep a final holdout and decide the success criteria in advance.</p>
<h3>How much historical data is enough?</h3>
<p>There is no fixed amount. The data should include the conditions the strategy must survive, such as a bear market and a range, and contain enough trades for the result not to depend on a few of them.</p>

<p><em>Research, not investment advice.</em></p>$agon$,
    updated_at = NOW()
WHERE slug = 'overfitting-algorithmic-trading';

-- 3. funding-rates-explained
UPDATE blog_posts
SET title = 'Crypto Funding Rates Explained: How They Work and How to Read Them',
    excerpt = 'What funding rates are, how to normalise and compare them across exchanges, what extremes can tell you, and what funding arbitrage really costs.',
    content = $agon$<p><strong>A funding rate is a periodic payment between long and short traders in a perpetual futures contract. When it is positive, longs pay shorts; when it is negative, shorts pay longs. It keeps the perpetual close to the spot price, and extreme readings can show that one side of the market is crowded.</strong></p>

<h2>Key takeaways</h2>
<ul>
<li>A funding rate is a periodic payment between longs and shorts in a perpetual future; positive means longs pay shorts.</li>
<li>Normalise rates to the same period before comparing exchanges, because payment intervals differ.</li>
<li>Extreme funding can signal crowded positioning, but it is information, not a trading instruction.</li>
<li>Funding rate arbitrage is not free yield: funding can flip, fees hit both legs, and the perpetual leg can be liquidated.</li>
</ul>

<h2>What is a funding rate?</h2>
<p>A perpetual future has no expiry date, so nothing forces its price back to the spot market the way settlement does for a dated future. Funding does that job. At each funding time, traders holding a position exchange a payment based on their position size. If the perpetual trades above the index price, funding is usually positive and longs pay shorts, which makes holding the long more expensive and pulls the price down toward spot. If it trades below, funding can turn negative and shorts pay longs.</p>
<p>The payment goes between traders, not to the exchange. On most venues only positions open at the funding time pay or receive it, but the rules differ, so always read the contract specification.</p>

<h2>How is funding calculated?</h2>
<p>Each venue publishes its own formula. Most combine a <em>premium</em> component (how far the perpetual trades from the index) with an <em>interest</em> component, and cap the result. The interval also varies: many contracts settle every eight hours, while some venues settle every four hours or every hour. Two rates that look the same can therefore cost very different amounts per day.</p>

<h2>How to read a funding rate, step by step</h2>
<ol>
<li><strong>Check the interval.</strong> A rate means nothing until you know how often it is paid.</li>
<li><strong>Normalise it.</strong> Convert every rate to the same period, per hour or per year, before comparing venues.</li>
<li><strong>Compare across venues.</strong> The same asset can carry different funding on different exchanges at the same time.</li>
<li><strong>Compare with its own history.</strong> A reading is only extreme relative to what is normal for that asset.</li>
<li><strong>Subtract the costs.</strong> Fees on both legs, slippage and the spread you pay to open the position come out of any funding you collect.</li>
</ol>
<table>
<caption>Normalising funding rates (illustrative arithmetic, not market quotes)</caption>
<thead><tr><th>Quoted rate</th><th>Paid every</th><th>Per hour</th><th>Per day</th><th>Per year (simple)</th></tr></thead>
<tbody>
<tr><td>0.01%</td><td>8 hours</td><td>0.00125%</td><td>0.03%</td><td>10.95%</td></tr>
<tr><td>0.01%</td><td>4 hours</td><td>0.0025%</td><td>0.06%</td><td>21.9%</td></tr>
<tr><td>0.00125%</td><td>1 hour</td><td>0.00125%</td><td>0.03%</td><td>10.95%</td></tr>
</tbody>
</table>
<p>The first and last rows cost the same per day even though the quoted rates differ eightfold. That is why the Agon arbitrage terminal compares funding across exchanges on a common basis and net of fees.</p>

<h2>What can extreme funding tell you?</h2>
<p>Very positive funding means longs are paying heavily to stay long, which can signal crowded long positioning. Very negative funding can signal crowded shorts. That is information, not an instruction: crowded positioning can persist, and a strategy that simply traded against every positive or negative reading lost to costs in our tests.</p>

<h2>What our research found</h2>
<p>For BTC and ETH only, we studied fading the most extreme funding observations, using a conviction gate and approximately one-day holds. Net of a 10-basis-point taker round trip, the pooled walk-forward result was +0.19% per trade with a t-statistic of 3.36 and an estimated net Sharpe near 1.15. It was positive in four of five calendar years, but it also struggled during a 2025 grind-down. These are past, hypothetical research results, not a forecast.</p>

<h2>What is funding rate arbitrage, and what does it cost?</h2>
<p>Funding rate arbitrage tries to collect funding while staying close to market-neutral. The classic version holds the asset on spot and an equal short perpetual when funding is positive, or takes opposite perpetual positions on two venues whose funding differs. It is not free yield:</p>
<ul>
<li>Funding can shrink or flip sign while the position is open.</li>
<li>Fees are paid on both legs, on entry and on exit, and the opening spread can erase several intervals of funding.</li>
<li>The perpetual leg is margined and can be liquidated in a sharp move even when the combined position is hedged.</li>
<li>Each leg sits on an exchange, with that exchange's operational risk.</li>
</ul>

<h2>Frequently asked questions</h2>
<h3>Do I pay funding if I close the position before the funding time?</h3>
<p>On most venues, no: only positions open at the funding time pay or receive it. Check the contract specification, because rules differ.</p>
<h3>What does negative funding mean?</h3>
<p>Shorts are paying longs, usually because the perpetual trades below the index. It can indicate crowded short positioning.</p>
<h3>What are the risks of funding rate arbitrage?</h3>
<p>Funding can shrink or change sign, fees and spreads come out of every trade, and the perpetual leg can be liquidated in a sharp move. Any opportunity has to be judged net of all of them.</p>
<h3>Where can I compare funding across exchanges?</h3>
<p>Exchanges publish their own rates. The Agon arbitrage terminal shows funding and price spreads across exchanges, net of taker fees on both legs and order-book depth.</p>

<p><em>Research, not investment advice.</em></p>$agon$,
    updated_at = NOW()
WHERE slug = 'funding-rates-explained';

-- 4. walk-forward-optimization-explained
UPDATE blog_posts
SET title = 'How to Run a Walk-Forward Test on a Trading Strategy (Step by Step)',
    excerpt = 'Seven steps to a walk-forward test that trains only on the past, reports every fold, and keeps a final holdout.',
    content = $agon$<p><strong>A walk-forward test chooses a strategy's parameters using only past data, then evaluates them on the next period the optimizer has never seen, and repeats the process as it rolls forward through history. It is closer to the decisions a live system faces than one large backtest, and it exposes parameters that only worked in one period.</strong></p>

<h2>Key takeaways</h2>
<ul>
<li>A walk-forward test optimises on past data only, then tests the frozen parameters on the next unseen window, and rolls forward.</li>
<li>Fix the rules, ranges, costs and pass criteria before running it, and report every fold, not the best one.</li>
<li>Keep a final locked holdout: walk-forward reduces overfitting but does not remove it.</li>
</ul>

<h2>Step 1: Fix the rules before you look</h2>
<p>Write down the strategy's rules, the parameter ranges you will search, the costs you will apply and what counts as a pass, for example positive net results in most test windows and no worse than buy-and-hold on the same pair and period. Deciding afterwards turns the test into a search for a story.</p>

<h2>Step 2: Split history into sequential windows</h2>
<p>Divide the data into consecutive pairs of windows: a training window followed by a test window. The test window always comes after its training window, never before or overlapping it.</p>
<table>
<caption>Rolling and anchored walk-forward windows</caption>
<thead><tr><th>Scheme</th><th>Training window</th><th>Suits</th><th>Watch out for</th></tr></thead>
<tbody>
<tr><td>Rolling</td><td>Fixed length; drops the oldest data as it moves</td><td>Markets whose behaviour changes over time</td><td>Fewer data points per fit</td></tr>
<tr><td>Anchored</td><td>Starts at the beginning and grows</td><td>Relationships expected to be stable</td><td>Old regimes keep influencing the fit</td></tr>
</tbody>
</table>

<h2>Step 3: Optimise on the training window only</h2>
<p>Search the parameter ranges on the training window, with costs included, and pick the configuration your pre-set rule selects. Nothing from the test window may influence that choice.</p>

<h2>Step 4: Freeze the parameters and run the next test window</h2>
<p>Apply the chosen parameters, unchanged, to the following test window and record the result, net of fees, funding and slippage.</p>

<h2>Step 5: Roll forward and repeat</h2>
<p>Move both windows forward by the length of the test window and repeat steps 3 and 4 until the end of the data. Each repetition is one fold.</p>

<h2>Step 6: Report every fold, not the best one</h2>
<p>Stitch the test windows together into one out-of-sample record, and also show each fold separately. A strategy that wins in one fold and loses in the rest is a story about that one period. Comparing out-of-sample performance with in-sample performance (sometimes called walk-forward efficiency) shows how much of the backtest survived contact with new data.</p>

<h2>Step 7: Keep a final holdout</h2>
<p>Walk-forward analysis does not remove overfitting if you keep redesigning the strategy around its results. Lock a final period that none of the steps above touches, and evaluate on it once.</p>

<h2>What are the most common walk-forward mistakes?</h2>
<ul>
<li>Choosing the window lengths after seeing which ones look best.</li>
<li>Letting information from the test window leak into the training window, for example through indicators that use future bars.</li>
<li>Reporting only the aggregate equity curve, which hides weak folds.</li>
<li>Leaving out costs, so that a strategy which trades often looks better than it is.</li>
</ul>

<h2>How does Agon use walk-forward testing?</h2>
<p>In Agon, every strategy goes through backtest, Monte Carlo, walk-forward and paper trading, and must pass walk-forward validation before real-money mode is unlocked. In our own research, several attractive ideas weakened or failed when judged fold by fold.</p>

<h2>Frequently asked questions</h2>
<h3>How long should the training and test windows be?</h3>
<p>Long enough for the training window to contain a meaningful number of trades and for the test window to cover more than a few days of the strategy's typical holding period. Choose the lengths before running the test.</p>
<h3>Is walk-forward testing the same as cross-validation?</h3>
<p>No. Standard cross-validation shuffles or reuses data in any order, which lets the future leak into training. Walk-forward testing always trains on the past and tests on the future, as live trading does.</p>
<h3>Does passing walk-forward mean a strategy will make money?</h3>
<p>No. It means the strategy's parameters held up on data they were not chosen on, in the past. Markets change, and live costs can be higher than modelled.</p>

<p><em>Research, not investment advice.</em></p>$agon$,
    updated_at = NOW()
WHERE slug = 'walk-forward-optimization-explained';

-- 5. monte-carlo-backtesting
UPDATE blog_posts
SET title = 'Monte Carlo Backtesting: What It Can and Cannot Validate (Step by Step)',
    excerpt = 'How to use trade reshuffling, bootstrap resampling and execution noise to size drawdown risk, and why none of them replaces unseen data.',
    content = $agon$<p><strong>Monte Carlo backtesting reruns a strategy's results thousands of times with plausible variation (reordered trades, resampled returns, execution noise) to show the range of outcomes it could have produced. It is good at estimating drawdowns and sequence risk. It cannot tell you whether the strategy itself was found by luck.</strong></p>

<h2>Key takeaways</h2>
<ul>
<li>Monte Carlo reruns a backtest's results with plausible variation to show the range of outcomes, especially drawdowns.</li>
<li>Read the pessimistic tail, not the median, when sizing positions.</li>
<li>It cannot tell you whether the strategy was found by luck; only unseen data can.</li>
</ul>

<h2>What does a Monte Carlo simulation do to a backtest?</h2>
<p>A single backtest is one path through history. Monte Carlo creates many alternative paths from the same strategy, so you see a distribution instead of a single number: the typical drawdown, a bad but plausible drawdown, and how often the strategy would have ended below where it started.</p>
<table>
<caption>Common Monte Carlo methods for backtests</caption>
<thead><tr><th>Method</th><th>What it varies</th><th>What it estimates</th><th>Limitation</th></tr></thead>
<tbody>
<tr><td>Trade reshuffling</td><td>The order of the same trades</td><td>Drawdown and sequence risk</td><td>Assumes trades are independent</td></tr>
<tr><td>Bootstrap resampling</td><td>Which trades or returns are drawn, with replacement</td><td>Range of total return and drawdown</td><td>Can only reuse what the backtest produced</td></tr>
<tr><td>Execution noise</td><td>Fills, slippage and fees per trade</td><td>Sensitivity to worse execution</td><td>Depends on realistic noise assumptions</td></tr>
<tr><td>Parameter perturbation</td><td>Small changes to the strategy's settings</td><td>Fragility of the configuration</td><td>Does not test unseen market data</td></tr>
</tbody>
</table>

<h2>How to use Monte Carlo in a backtest, step by step</h2>
<ol>
<li><strong>Start from a backtest with realistic costs.</strong> Noise around an unrealistic result is still unrealistic.</li>
<li><strong>Choose the method for the question.</strong> Reshuffle trades for drawdown risk; add execution noise for cost sensitivity; perturb parameters for fragility.</li>
<li><strong>Run enough simulations</strong> for the distribution to stop changing noticeably when you add more.</li>
<li><strong>Read the tails, not the median.</strong> Size positions for a bad but plausible drawdown, not the one the single backtest happened to show.</li>
<li><strong>Record the result next to the out-of-sample test,</strong> never instead of it.</li>
</ol>

<h2>What can't Monte Carlo validate?</h2>
<p>It cannot rescue a flawed premise. In our GPU search, Monte Carlo initially agreed that several apparent winners looked credible. The locked holdout later rejected every one. The simulation had measured stability conditional on the selected historical strategy; it had not corrected the selection process that found it. If the input strategy is overfit, a sophisticated resampling exercise can simply produce precise confidence around the wrong answer. Past, hypothetical research results.</p>

<h2>In what order should the tests come?</h2>
<p>The hierarchy matters: first protect the evaluation set, then account for costs and search breadth, then use Monte Carlo to understand the remaining uncertainty. In Agon, every strategy goes through backtest, Monte Carlo, walk-forward and paper trading, and must pass walk-forward validation before real-money mode is unlocked.</p>

<h2>Frequently asked questions</h2>
<h3>How many Monte Carlo runs are enough?</h3>
<p>Enough that adding more no longer changes the percentiles you care about. Check by comparing the results of two different run counts.</p>
<h3>Is Monte Carlo a substitute for out-of-sample testing?</h3>
<p>No. It reuses the backtest's own trades or returns. Only data the strategy was not chosen on can show whether its edge was real.</p>
<h3>What is the most useful number Monte Carlo gives?</h3>
<p>Usually a pessimistic drawdown percentile. It is a better basis for position sizing than the single drawdown that one historical path happened to show.</p>

<p><em>Research, not investment advice.</em></p>$agon$,
    updated_at = NOW()
WHERE slug = 'monte-carlo-backtesting';

-- Check: 4 rows; every row now has a Key takeaways box and an FAQ section.
SELECT slug, length(content) AS after_chars,
       strpos(content, 'Key takeaways') > 0 AS has_takeaways,
       strpos(content, 'Frequently asked questions') > 0 AS has_faq
FROM blog_posts
WHERE slug IN ('overfitting-algorithmic-trading', 'funding-rates-explained', 'walk-forward-optimization-explained', 'monte-carlo-backtesting')
ORDER BY slug;

-- If the counts and titles look right:
COMMIT;
-- Otherwise: ROLLBACK;
