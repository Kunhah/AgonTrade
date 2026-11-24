# BLUF and atomic content review: Agon

AEO audit step 12 (owner instruction "TASK 8"), 2026-11-15. Course §3.2: **Bottom Line Up Front**, **atomic** sections, **entity-rich**, **simple declarative**.

- **Source:** quotes are from the live pages, crawled 2026-11-15. The step 7, 9 and 11 commits are not deployed.
- **Rewrites:** examples only, from `verified_facts` and the pages' own statements. **Nothing has been changed.**
- **Voice kept:** precise and research-led, says what it does not promise, no hype.

## Scorecard

| Page | BLUF | Atomic | Entity-rich | Declarative | Main problem |
|---|---|---|---|---|---|
| Home `/en-us/` | **weak** | weak | partial | slogans | the real definition is buried in section 4 |
| `/arbitrage-terminal/` | **excellent** | **excellent** | **excellent** | excellent | **model to copy** |
| `/compare/cryptohopper/` | good | good | good | good | one fragment |
| `/tools/position-size/` (and other tool pages) | **weak** | n/a (too short) | weak | slogan H1 | no "what it is", no example (AG-030) |
| `/trade/{asset}/{venue}` (618) | ok | **weak** | partial | ok | sentences without a subject |
| Blog `3-5-million-crypto-backtests` | good | good | good | **good** | keep |

---

## 1. Home page

**Live:**
> H1: "Funding and spreads across the exchanges we connect. Net."
> "Funding rates and price gaps across crypto exchanges, net of taker fees and depth. Execute from your own trade-only keys."

**Weaknesses:**
- **BLUF missing:** the H1 covers only the arbitrage half of the approved category (bots plus arbitrage).
- **Vague:** "the exchanges we connect".
- **Fragment:** "Net."
- **No entity:** the first sentence never says *Agon* or *what kind of product*.
- **Buried definition:** the actual definition sits in the fourth section: "Agon is crypto trading software that turns your trading idea into a bot, tests it against years of history and on data it has never seen…"

**Improved:**
> H1: "Agon: crypto trading bots and an arbitrage terminal, tested before they trade"
> "Agon is crypto trading software with two products: trading bots for centralized and decentralized exchanges, and an arbitrage terminal that shows funding rates and price spreads net of fees. Every bot must pass walk-forward validation before it can trade real money, and trading runs through your own trade-only API keys, so your funds stay on your exchange."

**Live** (section headings):
> "Funding, annualized" · "Most ideas die here. That's the point." · "Research, not promises."

**Weakness:** memorable, but none can be quoted alone. "Here" needs the page around it, and "That's the point" carries no fact.

**Improved headings,** each followed by one declarative sentence:
> "What the Arbitrage Terminal shows: funding rates, annualized and net of fees"
> "Why most strategies fail Agon's testing pipeline" → "Every Agon strategy goes through backtest, Monte Carlo, walk-forward and paper trading, and any stage can reject it."
> "Agon's research: what 3.5 million backtests found" → "Indicator signals passed 0 of 400 locked-holdout tests; risk controls were what survived (past, hypothetical results)."

## 2. Model to copy: Arbitrage Terminal

**Live (keep):**
> "The Agon Arbitrage Terminal shows funding rates and price spreads across crypto exchanges after the taker fee on both legs and the order-book depth at the best price. It also scans P2P USDT routes in Brazilian reais (BRL) and Argentine pesos (ARS) across seven exchanges. Trading runs through your own exchange API keys, so your funds stay in your exchange account."

This repeats the full product name instead of "it" at the start of sections, defines "net", names the seven exchanges, and has a section titled "What the terminal does not promise". It is the standard for every other page.

The one exception is the FAQ heading "Is crypto arbitrage risk-free? No.", which carries a red-flag phrase. Better:
> "What are the risks of crypto arbitrage?"

## 3. Tool pages (e.g. `/tools/position-size/`)

**Live:**
> H1: "Size the trade before you take it."
> "Your account size, an entry, a stop and the loss you accept. Out comes the position size that keeps the loss where you put it — fees included, because a size that ignores them breaks its own limit."

**Weaknesses:**
- **No category:** the H1 never names what the page is (a position size calculator), which is the phrase people search.
- **Fragment:** the opening is a sentence fragment.
- **Too short:** no worked example and no FAQ (AG-030).

**Improved:**
> H1: "Crypto position size calculator"
> "The Agon position size calculator turns your account size, entry price, stop-loss and the most you are willing to lose into the position size that keeps your loss at that limit, with trading fees included. It runs in your browser, and nothing you enter is uploaded."

Then add a worked example as a table (inputs → size → loss at stop) and 3 FAQs, per the step-7 format rules.

## 4. Trade pages (618; template)

**Live** (`/pt-br/trade/cardano/coinex/`, section "ADA na CoinEx"):
> "Lista ativos menores e mais novos antes das grandes. Essa amplitude vem com livros mais rasos, então slippage e tamanho mínimo de ordem merecem mais atenção."

**Weakness:** not atomic. The first sentence has no subject; *who* lists? Quoted alone, it means nothing.

**Improved:**
> "A CoinEx costuma listar ativos menores e mais novos antes das grandes corretoras. Por isso, o livro de ofertas de ADA na CoinEx pode ser mais raso, e o slippage e o tamanho mínimo de ordem merecem mais atenção."

The template fix is to start every venue and asset sentence with the venue or asset name.

## 5. Comparison pages: small fix

**Live:**
> "…including where Cryptohopper is the better pick. Cryptohopper: Cloud SaaS, subscription tiers."

**Weakness:** the last part is a label pasted in as a sentence.

**Improved:**
> "Cryptohopper is a cloud platform sold in subscription tiers."

## 6. Research posts: keep the writing

**Live:**
> "We sealed 20% of the data before the final search and opened it exactly once. Of 400 apparent winners, zero passed that locked holdout on any symbol."

These are short declarative sentences with exact numbers, which makes them strong citation material. The weakness of the live posts is length (AG-031), not style.

---

## Rules to apply when these are rewritten

1. **Name the product and category first:** "Agon is crypto trading software…" or "The Agon X…", never a slogan alone.
2. **Headings that state what follows:** "What X shows" or "Why Y", not "Net." or "That's the point."
3. **Atomic template sentences:** every sentence in the `/trade` and `/trade-on` templates starts with the asset or venue name.
4. **No red-flag phrases,** even negated: "risk-free", "guaranteed", "for beginners".
