# Content briefs: Agon

AEO audit step 14 (owner instruction "TASK 10"), 2026-11-15.

**Rules for every brief:**
- Facts come from `verified_facts` or a cited public source.
- Research figures are always labelled as past, hypothetical results.
- No profit claims, nothing from the red-flag list ("for beginners", "passive income", "guaranteed", "risk-free"), and no invented user numbers.
- Structure follows the step-7 article rules: answer first, key takeaways, table, FAQ.
- **Nothing here is built yet.**

**What already exists:**
- 7 `/compare/*` pages (3Commas rewritten in `main`);
- 102 research posts, of which 12 are live (AG-026, AG-031);
- the strong `/arbitrage-terminal` page;
- the `bot-json-guide` and `broker-api-guide` documentation.

**Already in the database but returning 404, so publish rather than rewrite:** `dex-vs-cex-trading`, `api-key-security-trading-bots`, `crypto-arbitrage-reality`, `cross-exchange-arbitrage-risk`. They need the step-7 restructure before publishing.

## Priority

| # | Resource | Type | Question (evidence) | I | C | E | P | Blocked on |
|---|---|---|---|---|---|---|---|---|
| 1 | Moving from 3Commas v1: rebuild, validate, paper-trade | tutorial | "3commas alternative", "is 3commas worth it" (Autocomplete, step 9); v1 shut down 2026-09-11 | 5 | 5 | 2 | **12.5** | none |
| 2 | Como funciona a arbitragem P2P de USDT em reais / en pesos | tutorial (pt-BR, es) | "como fazer arbitragem p2p", "arbitraje p2p argentina" (step 9) | 5 | 4 | 2 | **10** | none |
| 3 | Robô de trading cripto funciona? O que 3,5 milhões de backtests mostraram | research article (pt-BR, es) | "robo binance funciona", "mejor bot de trading" (step 9) | 4 | 5 | 2 | **10** | none (the research exists) |
| 4 | Agon research methodology | **original research** documentation | makes the existing results citable (Course §3.3: method, sample, limits) | 4 | 3 | 2 | 6 | data from the owner (periods, venues, cost assumptions) |
| 5 | How to evaluate a funding-rate arbitrage scanner: 6 checks | numbered list (method, not rival ranking) | "funding rate arbitrage scanner" (step 9) | 3 | 4 | 2 | 6 | none |
| 6 | Publish the 4 database posts above, restructured | existing assets | CEX vs DEX, API-key safety, arbitrage risk | 3 | 5 | 2 | 7.5 | the SQL plus the step-7 format |

**Rejected:**
- "Top 10 best crypto trading bots": it ranks rivals, there is no fair test data, and it's a credibility risk (Q. G, step 7).
- Case studies: there is no consented user data, and results claims are a red-flag area.

---

## 1. "Moving from 3Commas v1 to Agon: rebuild, validate, paper-trade" (tutorial, EN then pt/es)

- **Opening (verified):**
  > "3Commas deactivated v1 on 11 September 2026, and its bots did not move to v2 automatically, so every strategy has to be rebuilt somewhere. If you are rebuilding anyway, test it first: on Agon, a strategy goes through backtest, Monte Carlo, walk-forward and paper trading, and must pass walk-forward validation before it can trade real money."
- **Steps:**
  1. Export or write down your v1 settings.
  2. Recreate the rules in Agon (bot JSON guide).
  3. Run the backtest against buy-and-hold.
  4. Run walk-forward.
  5. Paper-trade.
  6. Connect a trade-only API key (no withdrawals).
  7. Revoke the old 3Commas key.
- **Table:** v1 setting → where it lives in Agon. Only verified mappings; mark the unknown ones "not supported" or leave them out.
- **Must never claim:** that results transfer, or that Agon is better for everyone. Keep the comparison page's tone ("choose v2 if…").
- **Sources:** the 3Commas help article (dated), the Agon docs.

## 2. P2P arbitrage tutorial (pt-BR "arbitragem P2P de USDT em reais"; es "arbitraje P2P de USDT en pesos argentinos")

- **Opening:**
  > "A arbitragem P2P de USDT compra USDT de um anunciante numa corretora e vende para outro anunciante, na mesma ou em outra, quando a diferença de preço em reais cobre as taxas e o risco. O terminal de arbitragem da Agon lê os livros P2P públicos de sete corretoras (Binance, Bybit, OKX, Bitget, KuCoin, HTX e MEXC) e ordena as rotas em BRL e ARS."
- **Sections:**
  - how a route works;
  - what eats the spread: fees, payment-method limits, time, counterparty risk;
  - safety (verify counterparties; Binance's own P2P guidance says the platform does not resolve disputes over completed payments, so cite it);
  - how the terminal shows routes;
  - what it does not promise.
- **Table:** cost or risk → how it reduces the spread.
- **Must never claim:** profits per day, fixed returns, or currencies other than BRL and ARS.
- **Sources:** the Binance P2P blog and help pages (cited), the Agon terminal page.

## 3. "Robô de trading cripto funciona?" (research article, pt-BR then es)

- **Opening:**
  > "Depende do que o robô faz. Nos testes da Agon (cerca de 3,5 milhões de backtests), sinais de indicadores passaram em 0 de 400 testes com dados bloqueados, enquanto controles de risco sobreviveram. Os resultados são passados e hipotéticos."
- **Content:** this is the existing 3.5-million-backtests research, written for the Portuguese question, not a translation of the thin post.
- **Table:** strategy family → what the tests showed.
- **FAQ:** Is a bot a guarantee of profit? (No.) Can I test before using real money? (Yes: paper mode and walk-forward.)

## 4. Agon research methodology (original research documentation)

- **Why:** the 3.5-million-backtests results are Agon's most citable asset, but no page states the method in one place. The course requires sample sizes, methods, definitions and limitations for research to be credible.
- **Content:**
  - the five study rounds;
  - data periods and venues;
  - cost assumptions (e.g. the 10-basis-point taker round trip in the funding study);
  - locked-holdout rules;
  - Deflated Sharpe;
  - what counts as "passed";
  - known limitations.
- **Blocked on:** the owner supplying periods, venues and assumptions per round. **Nothing is inferred.**

## 5. "How to evaluate a funding-rate arbitrage scanner: 6 checks" (method list)

- **The checks:**
  1. net of fees on both legs;
  2. order-book depth at size;
  3. interval normalisation;
  4. data freshness;
  5. venue coverage you can trade;
  6. what the tool admits it does not promise.

  Each check is defined, with the reason it matters. A short note says how Agon handles each, from the verified facts only.
- **Must never:** rank named scanners. Rivals appear only on `/compare/`, with dated sources.

---

## Questions (for the owner's return)

1. May I build briefs 1–3 and 5 (no new data needed)?
2. For brief 4, can you provide the periods, venues and cost assumptions of each study round?
3. Brief 6: publish the four database posts once restructured?
