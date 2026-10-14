# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

(The free Vision chart-reader app in `EpochalQuant_Vision` is a separate surface; its app-store release is planned for Phase 2. Telegram and Discord bots are companion channels, not design surfaces.)

## Users

**Primary, served first:** arbitrage and funding-rate traders with roughly US$10k–500k spread across centralized exchanges. They hunt funding and spread opportunities, care about the *net* spread after every fee and the order-book depth, and value precision and speed. They want data and execution in one place. Today they assemble that from a data-only tool (p2p.army, DCT Alpha) plus manual exchange work.

**Secondary:** traders who want to automate a strategy honestly. They usually arrive through the YouTube channel or the free tools, want to know whether their idea actually works, and then run it as a bot. **Later:** white-label partners, small funds, and AI agents using the API.

**Not served:** beginners looking for "passive income". That market runs on profit promises, and this product does not make them.

## Product Purpose

The product gives traders tools to build, honestly test, and automate crypto trading strategies, and it tells them when a strategy does not work. It is two products on one platform, sold separately, with shared login, keys, billing, and risk:

- **Arbitrage Terminal:** funding and spread matrices across about 45 exchanges, net spread after fees and depth, a P2P USDT route scanner (Binance, Bybit, OKX, Bitget, KuCoin, HTX, MEXC), and two-leg positions opened and managed with the user's own keys.
- **Bots Terminal:** every bot is compared against buy-and-hold on the same pair. It also offers walk-forward validation, a decision log (including the times the bot chose not to trade), and visible risk limits.

Supporting products: Drawdown Shield (Pro), a verified strategy marketplace, the API, and white-label.

Data is free or cheap and draws the audience. Execution is what users pay for. Success right now means the first 100 paying customers.

## Positioning

The product does not sell profit. It is the platform that measures honesty: every number shows where it came from and what would invalidate it. Every result appears next to the buy-and-hold figure for the same period. Data and execution sit together; competitors offer either deep data without execution or execution with little data. Funds never leave the client's account, because trading runs through their API keys with trade-only permission and no withdrawals. It is built for Latin America.

## Operating Context

- Traders keep the terminals open beside exchange UIs during active sessions. They compare many coin × exchange and exchange × exchange cells at once, then drill down and execute a row.
- Validation is a gate: a strategy has to pass walk-forward testing before real-money mode is unlocked.
- Free tools (chart reader, journal analyzer, portfolio backtest, Trade Risk Card, delayed terminal data) carry a permanent daily free quota. A free account keeps access. There are never "free for 7 days" trials.
- Marketing runs through YouTube (the flagship video "3.5 million backtests that failed") and X threads with the same "show what doesn't work" voice.

## Capabilities and Constraints

- **Brands:** Agon Trade is the public brand as of 2026-10-13, replacing Axiom Finance (2026-10-07), launched with a business partner. EpochalQuant is the underlying platform and engine, and its brand is parked but may return. Design decisions target Agon Trade. One frontend source tree serves both: frontend copy is written as the word `EpochalQuant` and rewritten at build time by `scripts/apply_brand.sh`. Agon logos live in `EpochalQuant_Frontend/brands/agon/images/`; the official kit (PNG + SVG) is `LogosAgonTrade/`.
- **Stack:** Rust/Dioxus 0.7 compiled to WASM (`EpochalQuant_Frontend/frontend`), with a Rust backend. Bundle size matters because the WASM download is on the critical path.
- **Languages:** Portuguese, Spanish, and English on every surface at launch, Latin America first. Prices are shown in local currency, and P2P covers BRL and ARS. Vision also ships in French.
- **Data density:** terminal panels show rich, dense data organized clearly. They are never simplified into "one question, one answer" views. That means matrices, wide tables with grouped columns, in-cell sparklines, linked selection across panels, and drill-down.
- **Open decisions:** billing go-live and legal work (terms, risk disclosures, LGPD) are still in progress. The Funding fade strategy stays paper-only until it is re-audited.

## Brand Commitments

- **Banned language:** profit promises, "guaranteed returns", "X% monthly", "AI-powered profits", "earn while you sleep", and any backtest presented as expected future return. Hype tags and emoji (🚀, #passiveincome, #crypto100x) are banned too.
- **Required framing:** "automate your strategy", "validate before you risk". Every performance figure is labeled as past, in-sample or out-of-sample, and not a forecast.
- **Voice:** rigorous, plain, and willing to show failures ("watch me kill my own results"). The product tells users when their strategy fails.
- AI agent persona: "Agon".
- Public contact email: contato@agontrade.io. The team Telegram and Discord do not exist yet; the landing uses placeholders for them.

## Evidence on Hand

- **Research results:** 3.5 million backtests across five study rounds. Drawdown Shield cut maximum drawdown from 74% to 46% in 18 of 18 coins and 86 of 90 periods. Mean reversion with a volatility filter survived in 28 of 35 altcoins. Indicator signals passed 0 of 400 tests. Sources: `docs/ROADMAP.md`, `TradingResearchResults.md`, `STRATEGY_RESEARCH_COMPLETE.md`.
- **Positioning and copy:** `docs/POSITIONING.md`, `marketing/twitter_posts.md`.
- **Terminal prototypes:** Arbitrage Terminal (claude.ai/artifact/K6gmQXcrPkFFLRLMidtQy7) and Bots Terminal (claude.ai/artifact/XRs39uKeLKny2p9kYSUJr3).
- **Absent:** there are no paying customers, testimonials, case studies, or press yet. Never fabricate them, and never round or "improve" a research number.

## Product Principles

1. **Honesty is the product.** Show provenance, show the buy-and-hold comparison, and show failure. Never imply future returns.
2. **Dense data, simple organization.** Keep units, columns, and color meaning consistent across panels instead of removing data.
3. **Data draws the audience; execution earns the money.** Every free surface ends in a concrete next step inside the platform.
4. **The client keeps custody.** Trade-only keys and visible risk limits come before convenience.
5. **Focus over spread.** Make what exists usable before adding features or chains.
