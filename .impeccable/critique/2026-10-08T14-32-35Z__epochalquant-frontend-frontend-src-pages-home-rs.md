---
target: Axiom Finance landing page
total_score: 20
max_score: 32
na_heuristics: 7,10
p0_count: 0
p1_count: 3
target_identity: "file:/home/kunhah/Code/EpochalQuant/EpochalQuant_Frontend/frontend/src/pages/home.rs"
target_fingerprint: "sha256:cc0debd580088e74ec6b542cc2a9d16a373de28151626cca6a1d53264fce9242"
target_path: /home/kunhah/Code/EpochalQuant/EpochalQuant_Frontend/frontend/src/pages/home.rs
timestamp: 2026-10-08T14-32-35Z
slug: epochalquant-frontend-frontend-src-pages-home-rs
closed: true
---
# Critique: Axiom Finance landing page (home.rs), 2026-10-08
Method: dual-agent. The design review used the production Axiom site (it matches source except that pricing is still shown). The automated scan ran on the old local June build and was filtered against current source.

## Score: 20/32 (n/a: 7, 10). H1 2, H2 2, H3 3, H4 2, H5 3, H6 3, H8 2, H9 3

## Design specificity
Partly written for this product, but it sells the Bots Terminal to the secondary user. No arbitrage, funding, spread, P2P or buy-and-hold copy; 4 exchanges listed against about 45.

## Priority issues
- [P1] The hero leads with the bots product, so the arbitrage trader has no way in (i18n.rs:1018-1020, home.rs:1403). Fix: make the hero a delayed spread/funding matrix with "Open the free terminal"; Bots Terminal goes second. /impeccable shape
- [P1] The hero shows RSI "Buy/Sell strength" (home.rs:1312), Trades/Profit without buy-and-hold, and "LIVE FEED" over "Demo Feed". Fix: remove the signals; pair any P&L with buy-and-hold; label it honestly. /impeccable clarify
- [P1] Space Grotesk and IBM Plex are never loaded (no @font-face, no font link). Fix: self-host subsetted woff2. /impeccable typeset
- [P2] No evidence band (3.5M backtests, 0/400, 74%→46% 18/18). The "needs more data" chip is gold (landing.css:7141); it should be orange #ff6b35. /impeccable colorize
- [P2] 11 sections, the pipeline explained 4 times, about 21k px on mobile, the cookie dialog covers the hero, text under 11px (about 5px diagram labels on mobile), −0.05em h1 tracking, a 2px mobile text inset, 3.1:1 contrast on the START button. /impeccable distill, /impeccable adapt

## Persona red flags
Rafael (PT arbitrage trader, about US$100k): no spreads, 4 exchanges, profit-framed arbitrage tile, WhatsApp close. Riley: LIVE beside Demo, wrong footer links, 60% referral copy. Casey: cookie sheet covers the h1, truncated title, about 25 scrolls.

## Minor
Duplicate h1/h2 in the DOM; bot-led <title>; legacy green inline styles at home.rs:1293; flat Monte Carlo illustration; 401s and a wasted WASM preload in production.
