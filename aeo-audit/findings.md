# Findings: AgonTrade

IDs are stable: never renumber them. Status is one of `open`, `in-progress`, `resolved` or `wont-fix`.

---

## Step 1: Architecture, purpose, audience, environments (2026-11-05)

### Project profile (Verified unless marked)

| Item | Value | Evidence |
|---|---|---|
| Business | Software to build, test honestly, and automate crypto trading strategies. It is two products: the **Arbitrage Terminal** (funding and spread matrices across about 45 exchanges, net of fees and depth; P2P USDT routes in BRL and ARS) and the **Bots Terminal** (every result shown against buy-and-hold, with walk-forward validation gating real money). Free tools have a permanent daily quota. No custody: trading uses the user's own trade-only API keys. | `PRODUCT.md`; aeo-monitor `verified_facts` |
| Primary audience | Arbitrage and funding-rate traders with roughly US$10k–500k on centralised exchanges | `PRODUCT.md` → Users |
| Secondary audience | Traders automating a strategy, often arriving via YouTube or the free tools. **Explicitly not served:** "passive income" beginners. | `PRODUCT.md` |
| Region and languages | Latin America first; pt-BR, es and en | `PRODUCT.md`; hreflang in `frontend/index.html` |
| Business goal | First 100 paying customers | `PRODUCT.md`; aeo-monitor `goals` |
| Brand | Public name **"Agon Trade"**; source spelling `AgonTrade`, rewritten at build time | `scripts/apply_brand.sh`; live JSON-LD `Organization.name = "Agon Trade"` |
| Stack | Rust/Dioxus 0.7 compiled to WASM (`AgonTrade_Frontend/frontend`), Rust backend, gRPC/proto, Docker on Dokploy (Traefik) | `PRODUCT.md`; `docker-compose.dokploy.yml` |
| Rendering | A static-site generator (`frontend/src/bin/ssg.rs`) prerenders HTML shells, and the WASM app hydrates them. On the live home page, the H1, title, meta and two JSON-LD nodes (Organization, WebSite) are present in raw HTML. | `seo.rs:97-104`; `curl https://agontrade.io/en-us/` |
| SEO surface | `frontend/robots.txt`, `sitemap.xml` (**739 URLs**), `llms.txt`, per-route meta in `seo.rs` (878 lines), `redirects.json` | live 200s; repo |
| URL structure | `/` returns a **302** negotiated on `Accept-Language` (`Vary: Accept-Language`): no header goes to `/en-us/`, `pt-BR` goes to `/pt-br/`. `http://` returns 301 to `https://`. | curl `-D -` |
| Environments | Production `https://agontrade.io` (www is also served). No staging host found. Local: `scripts/build_web.sh`, `serve_web.sh`, `serve_spa.py`. | curl; repo |
| Measurement access | **Not available to the auditor:** GA4 through GTM (`/static/gtm.js`, consent-gated), GSC, Dokploy/Traefik logs. **Available:** the repo, public HTTP, and the aeo-monitor DB (**0 prompts, 0 responses**). | `frontend/index.html`; aeo-monitor |
| Prior AEO work | 2026-11-05 edits (meta and subtitle for blog/research, tools pages, `ssg.rs`) are backed up in `.backup-aeo-2026-11-05/aeo-changes.patch`. **They are not deployed:** the live `/en-us/blog/` title is still "Agon Trade Blog \| Automation Insights". | patch headers; live curl |

### AG-001: Version control is split, and the frontend has a large uncommitted change set
- **Severity:** Medium (process risk). Revised from High on 2026-11-05.
- **Status:** open
- **Correction (step 2):** the step-1 statement "no working version control" was only partly right.
  - The **root** folder's gitfile is broken (points to a missing `EpochalQuant` worktree). Its remote is `git@github.com:Kunhah/AgonTrade.git` (owner-confirmed; `main` = `6edc103`, "rebrand: rename platform to AgonTrade", 2026-10-15). It is reachable over SSH; the `gh` API account cannot see it.
  - **`AgonTrade_Frontend/` is a separate submodule with its own working `.git`**, at remote `Kunhah/AgonTrade_Frontend`, on `main` = `origin/main` = `1f8bf15`. It has **51 modified and 7 untracked files (+5,303 / −1,991 lines) uncommitted**, including `frontend/src/i18n.rs`, `i18n/*.json`, `seo.rs`, `bin/ssg.rs` and `pages/seo_landing.rs`.
- **Hypothesis:** production is built from committed `1f8bf15` or earlier, not from the working tree. Evidence: the live blog title matches the pre-patch text. Not confirmed; Dokploy access is needed.
- **Impact:** source line numbers quoted in these findings refer to the **working tree** and may differ from what is deployed. Uncommitted SEO work can be lost or deployed unreviewed.
- **Recommended action:** the owner commits or branches the pending frontend changes and confirms which commit production runs. No action by the auditor.

### AG-002: Prepared AEO edits are not live; the blog still presents itself as generic "Automation Insights"
- **Severity:** Medium
- **Status:** open (owner decision: deploy, revise or discard)
- **Verified:** live `<title>` of `/en-us/blog/` is "Agon Trade Blog | Automation Insights". The local patch changes it to "Research | Crypto strategy backtests and methodology".
- **Impact:** the blog's search snippet does not reflect what its pages contain: original research and negative results, the brand's strongest differentiator (Course §3.3 on original research). This is a topic/narrative gap.
- **Recommended action:** the owner reviews `.backup-aeo-2026-11-05/aeo-changes.patch` (copy touches performance framing, so regulated-content review applies) and decides whether to build and deploy it. This depends on AG-001.

### AG-003: Live contact channels are unowned, placeholders or non-existent
- **Severity:** **Critical.** Raised on 2026-11-05: the owner confirmed `@AgonTradeSupport` is **not** owned, and step 2 found two more broken channels.
- **Status:** **in-progress.** The fix was approved by the owner on 2026-11-05 ("do the urgent actions"; Telegram/Discord "will be filled later"). It is committed on the local branch `fix/contact-channels` (`6938955`, based on `origin/main` `1f8bf15`) in the worktree `~/Code/AgonTrade/.worktrees/fix-contact-channels`. It is **not pushed and not deployed**; the live site still shows all three channels until the owner merges and deploys.
  - `home.rs`: Telegram and Discord links removed; the comment explains why and when to restore them.
  - `support.rs`: `SUPPORT_EMAIL` changed to `contato@agontrade.io`, the address the home page, `/terms` and backend emails already use.
  - The same edit is applied to the uncommitted `AgonTrade_Frontend` working tree, so committing that work won't reintroduce the old channels.
  - Verified: `cargo check -p agontrade_frontend` passes for the WASM web build (`--target wasm32-unknown-unknown --no-default-features --features web`) and the SSG binary (`--bin ssg --features ssg`). After the change, `grep` finds 0 occurrences of the old handle, the invite or the `.com` address in `frontend/src`.
  - Not covered: the build output in `~/Code/AgonTrade/web-dist/` still contains the old support email (it is regenerated by the build), and AG-008 (whether `contato@` receives mail) is still unconfirmed.
- **Verified:**
  1. **Telegram `@AgonTradeSupport`** (not owned, per the owner) is linked from the home page in **en-us, pt-br and es** (`frontend/src/pages/home.rs:2072,2077`).
  2. **Discord `discord.gg/agontrade-example`**, a literal placeholder, is linked from the same block on all three home pages (`home.rs:2081,2086`).
  3. **`support@agontrade.com`** is shown on `/en-us/support/` (`frontend/src/pages/support.rs:9`). **`agontrade.com` does not exist**: DNS `NXDOMAIN` for A, MX and NS via `dns.google`. The verified contact is `contato@agontrade.io`.
- **Business impact:** for a crypto product this is an active impersonation and phishing exposure. Anyone can register `@AgonTradeSupport`, the Discord vanity URL, or the domain `agontrade.com`, and receive support requests from users who were sent there by the official site. Those users connect exchange API keys. AI answers that list "official support channels" may repeat these too. Separately, every support email sent to the `.com` address bounces.
- **Recommended action (needs approval; code is in the Frontend submodule):** remove the Telegram and Discord links, or replace them with channels the company controls. Change `SUPPORT_EMAIL` to the verified address. Consider registering or defensively holding the exposed names; that is a purchase, so it is the owner's decision. I will not register anything.

### AG-004: The brand appears in two spellings across public machine-readable surfaces
- **Severity:** Low
- **Status:** open
- **Verified:** live home JSON-LD and the title use "Agon Trade". Live `llms.txt` uses "Agon Trade" in the heading and summary, then "AgonTrade is available in…" in the next paragraph. The aeo-monitor aliases already include both spellings.
- **Impact:** small. Engines usually resolve close variants, but a consistent primary name strengthens entity matching (Course §2.2). Search behaviour for either spelling is unverified because we have no GSC.
- **Recommended action:** cover this in the entity/narrative step: list every public spelling, then propose a single rule (for example "Agon Trade", with "AgonTrade" as an alternate name in JSON-LD `alternateName`). Do not change anything until approved.

### AG-005: There is no AI-visibility baseline, and the monitor profile language is English while the market is LatAm
- **Severity:** High for measurement
- **Status:** open
- **Verified:** aeo-monitor `agontrade` has **0 prompts** and 0 responses. The profile is `country: BR, language: en`, but `PRODUCT.md` targets pt-BR and es first. Competitors on record: DCT Alpha, p2p.army, Chart Detector AI, each sourced from repo docs.
- **Impact:** nothing can yet be said about how AI engines describe or recommend AgonTrade. An English-only cohort would miss the primary market.
- **Recommended action:** draft a prompt cohort (Course §2.10: awareness, evaluation and provider selection; pt-BR, es and en) from real buyer questions in the repo docs. The owner reviews it, then a costed run is planned with `confirm=false`.

### AG-006: The dead `agontrade.cloud` domain remains in production compose config
- **Severity:** Info for AEO (it may matter functionally; outside this audit's scope)
- **Status:** open
- **Verified:** `docker-compose.dokploy.yml:320,335` sets `SAML_ISSUER_BASE_URL` default and a Traefik router on `api.agontrade.cloud`, which has no DNS. The live public pages, `llms.txt` and the sitemap contain **0** references to `agontrade.cloud`.
- **Impact on AEO:** none observed. It could break SAML SSO for organisations, which is not an SEO concern.
- **Recommended action:** report to the owner as an operational note only.

### AG-007: The www host serves pages instead of redirecting, but canonicals point to the apex
- **Severity:** Low
- **Status:** open
- **Verified:** `https://www.agontrade.io/` returns a 302 to `https://www.agontrade.io/en-us/`, which returns 200. Its canonical is `https://agontrade.io/en-us/`.
- **Impact:** a duplicate host, mitigated by the canonical. A 301 from www to the apex is cleaner, but the canonical makes this low priority.
- **Recommended action:** revisit in the crawl/HTTP step. This would be an ops change (Traefik) and needs approval.
- **Update 2026-11-05 (step 3):** confirmed. The `www` page is byte-identical to the apex page (same md5) and canonicalises to the apex; `www/robots.txt` is the same file. The apex domain routing is not in `docker-compose.dokploy.yml`, so it is probably configured as a domain in the Dokploy UI. That is also where a www → apex 301 (Traefik `redirectregex` middleware) would go. Severity stays Low.

### Observations to carry forward (not findings yet)
- The sitemap holds 739 URLs for a pre-revenue product. Its composition (blog posts per language, tool pages, thin or duplicate pages?) is to be checked in the indexing step.
- `robots.txt` is `Allow: /` for all agents with no AI-specific policy, and app routes (dashboard, portfolio, login) rely on per-route `robots_for_path()` in `seo.rs:141`. This will be verified in the crawler step.

---

## Step 2: Brand entity audit (2026-11-05)

Course refs: §2.2, §2.4 #2, §4.7, §5.6 (regulated market).
**Method:** read-only GETs at one per second of 29 live pages (all English non-programmatic routes, plus pt-br and es home and terminal pages), `llms.txt`, and the sitemap (739 URLs). Fields extracted: title, meta, H1, canonical, JSON-LD. Scans covered named entities, research figures, contact channels, custody wording, and the banned language in `PRODUCT.md`. Source traced in the `AgonTrade_Frontend` working tree (see AG-001: line numbers are working-tree numbers). Public registry and DNS lookups (npm, PyPI, crates.io, `dns.google`) were made to check claims; no accounts were created and nobody was contacted.

### Brand entity map

| Entity type | Entity | Live description (where) | Consistent? |
|---|---|---|---|
| Brand | **Agon Trade** (source spelling `AgonTrade`) | JSON-LD `Organization.name` "Agon Trade" on every page checked; titles "… \| Agon Trade". `llms.txt` mixes both spellings. Handles and SDK names use `agontrade` / `AgonTrade`. | ⚠️ AG-004 (minor) |
| Legacy and parallel brands | **EpochalQuant** (root worktree path), **Axiom Finance** (frontend commit `556d383`, "Axiom Finance brand build") | Not found on live pages checked | ℹ️ internal only |
| Operator / legal | **Not named anywhere public.** `/terms` and `/privacy` name no company, jurisdiction or address. | — | ❌ AG-015 |
| Category | — | "Crypto funding and spread **terminal**" (home title, Org JSON-LD); "A **research platform** for crypto trading" (footer, `i18n.rs:1420`); "**software** for building, testing and automating…" (`llms.txt`); "**Automated Trading Bots**" (`/trade/*`, `/trade-on/*` titles); "the entire **backend a fund or fintech needs**" (`/business/`); compared against **bot platforms** (`/compare/`) | ❌ AG-010 |
| Product | **Arbitrage Terminal** | `/arbitrage-terminal/` (en, pt-br, es): funding and spreads net of taker fees and depth; P2P USDT in BRL/ARS across **seven** named exchanges | ✅ matches verified facts, except the coverage count (AG-012) |
| Product | **Bots Terminal** and validation pipeline | Named only on `/arbitrage-terminal/` and `llms.txt`; home describes it without the name | ⚠️ weakly named |
| Product | **Drawdown Shield** | Home (en, pt-br, es), `/trade/bitcoin/` | ✅ |
| Product | **Trading Presets** | `/trading-presets/` ("Pick a preset whose risk profile matches you… the software runs the configuration"; "Beginner mode") | ❌ AG-011 |
| Product | **Copy Trading** | `/copy-trading/` ("Mirror real top traders from OKX and Bitget…, copies start in simulation by default") | ⚠️ AG-013 (not in product doc or verified facts) |
| Product | **Business / white-label infrastructure**, plus SDKs `@agontrade/sdk`, PyPI `agontrade`, crates.io `agontrade` | `/business/` (`i18n.rs:699`) | ❌ AG-009 (SDKs not published), ⚠️ AG-013 |
| Product | **Agon Trade Vision** (Android, reads a chart from a photo) and **Android platform client** (sideloaded arm64 "early test build") | `/download/`, `/freebies/` | ⚠️ AG-013 |
| Product | **Free tools**: Position Size Calculator, Trade Journal Analyzer, Buy-and-Hold Portfolio Backtest, Chart Screenshot Reader | `/tools/*` ("Four free tools…"); `llms.txt` | ✅ |
| Product | **Trade Risk Card** (offline calculator) | `/freebies/` only | ⚠️ overlaps with the Position Size tool; relationship not stated |
| Product | Strategy marketplace | `/terms` and `/compare` mention only | ℹ️ |
| Program | Affiliate program | `/affiliate/` (with a disclosure rule against guaranteed-results claims) | ✅ |
| Feature | Trade-only API keys, no withdrawals, funds stay on the exchange | Home, `/arbitrage-terminal/`, `/broker-api-guide/`, `/trade/*`, `/business/`, pt-br and es | ✅ consistent. Note: `/broker-api-guide/` says "read+trade" and lists an "On-chain wallet" option |
| Feature | Walk-forward validation gate; buy-and-hold comparison | Home, `/trade/bitcoin/` ("Walk-forward validation free on every plan") | ✅, but see AG-011 |
| Research | 3.5M backtests / five rounds; 0 of 400; 28 of 35; 74%→46%; 18 of 18; 86 of 90 | Home (en, pt, es), blog, `/compare/3commas/`, `/trade/bitcoin/`, `llms.txt` | ✅ identical wherever they appear |
| Exchanges (execution) | Binance (spot and futures), Coinbase, Kraken (spot and futures), Bybit, OKX, Bitget, KuCoin, MEXC, CoinEx, BloFin (12 `/trade-on/` pages), plus "On-chain wallet" | `/trade-on/*`, `/broker-api-guide/` | ⚠️ AG-012 |
| Exchanges (data) | "about 45" (verified fact; `PRODUCT.md:23`; `docs/ROADMAP.md:49` "45 corretoras conectadas") | **Not stated anywhere live** | ❌ AG-012 |
| Persona | "Agon" AI agent | `PRODUCT.md`; live pages show a "Chat with AI" widget | ℹ️ |
| People | None named. Home "founder-contact" block says "A person answers, not a bot" without naming anyone. | — | ℹ️ AG-015 |
| Geography | Latin America first; BRL and ARS | `llms.txt` and terminal page only. **Home (en, es) names no country or region.** Spanish is tagged **`es-ES`** / `og:locale es_ES` (Spain). | ❌ AG-014 |
| Contact | `contato@agontrade.io` (verified) | Home, `/terms`, `llms.txt`, es | ⚠️ AG-008 (no MX) |
| Contact | Telegram, Discord, `support@agontrade.com` | — | ❌ AG-003 (Critical) |
| Competitors | DCT Alpha, p2p.army, Chart Detector AI (aeo-monitor) vs. Cryptohopper, 3Commas, Bitsgap, Coinrule, Pionex, WunderTrading (`/compare/*`) | — | ⚠️ AG-010 |

**Positive checks (Verified):** no banned language from `PRODUCT.md` appears as a claim. "risk-free" appears only in the negation "Is crypto arbitrage risk-free? No." "guaranteed" appears only in disclaimers and the affiliate disclosure rule. "profitable" appears only in critical context. The research figures are identical across all pages and languages. The custody wording is consistent.

### AG-008: The verified contact domain has no MX record
- **Severity:** High if mail is in fact undeliverable (unconfirmed)
- **Status:** open
- **Verified:** `dns.google` `agontrade.io` type MX: status 0 with **no answer records**. The domain has an A record.
- **Hypothesis:** mail to `contato@agontrade.io` falls back to the A host (RFC 5321 implicit MX) and most likely fails, unless something listens for SMTP there. **Not tested:** I did not send any email (rule 8).
- **Impact:** the only verified contact channel, listed in `llms.txt` and the AI-facing facts, may not reach anyone. Combined with AG-003, every public contact path may be broken.
- **Recommended action:** the owner sends a test email to `contato@agontrade.io` from an outside account and reports whether it arrives.

### AG-009: The advertised SDK packages are not published, and their names are unclaimed
- **Severity:** High (false capability claim plus supply-chain exposure)
- **Status:** open
- **Verified:** `/en-us/business/` says "All three SDKs (**@agontrade/sdk**, **agontrade on PyPI**, **agontrade on crates.io**) share one resource architecture…" (`frontend/src/i18n.rs:699`). Registry lookups on 2026-11-05: `registry.npmjs.org/@agontrade%2fsdk` returned **404**, `pypi.org/pypi/agontrade/json` returned **404**, and `crates.io/api/v1/crates/agontrade` returned **404**.
- **Impact:** (1) The site claims a capability that a prospective B2B buyer, or an AI answer, cannot verify. (2) Anyone can publish packages under these exact names, and developers following the site's wording would install them. That is a classic package-squatting vector.
- **Recommended action:** remove or qualify the SDK sentence until the packages exist (code change, needs approval). Whether to reserve the names is the owner's decision; I will not publish anything.

### AG-010: The product category is described five different ways
- **Severity:** High (narrative gap)
- **Status:** open
- **Verified:** see the Category row in the entity map. Also: the `Organization` JSON-LD description, repeated on every page, describes only the Arbitrage Terminal. The bot, validation and research side the footer leads with is absent. The `/compare/` hub benchmarks against bot platforms (Cryptohopper, 3Commas and others), while `PRODUCT.md` names data tools (p2p.army, DCT Alpha) as the primary user's current alternatives.
- **Impact:** an engine asked "what is Agon Trade?" can truthfully answer arbitrage terminal, bot platform, research site, or B2B backend. The primary buyer (arbitrage and funding traders) may not see it described as their tool. Which competitor set an AI places it in is also undetermined. This links to AG-002 (the blog still titled "Automation Insights").
- **Recommended action:** the owner states the one-sentence category, with the two products underneath it, and confirms the competitor set (data tools, bot platforms, or both, per product). Then align the Org JSON-LD description, footer, `llms.txt` and the `/trade*` title templates.

### AG-011: Trading Presets contradicts the validate-first positioning
- **Severity:** Medium (revised from High on 2026-11-05: the owner confirmed Presets are live and gated; only `/compare/` and "Beginner mode" are inconsistent). Regulated-copy sensitivity, Course §5.6.
- **Status:** open
- **Verified:**
  - `/en-us/trading-presets/`: "Apply a pre-built strategy preset to your own account. **Pick a preset whose risk profile matches you, set how much to allocate, and the software runs the configuration.**" The page also has a "**Beginner mode**" (`frontend/src/pages/trading_presets.rs:21`).
  - `/en-us/compare/`: "[walk-forward] is the test… that **stopped us from shipping a catalog of profitable-looking presets**" (`seo_landing.rs:1749`).
  - Verified fact: "A strategy has to pass walk-forward validation before real-money mode is unlocked." `PRODUCT.md`: beginners are explicitly **not served**.
- **Impact:** the site asserts both that it refused to ship presets and that it offers them, with a beginner mode. An AI comparing platforms could cite either. Copy that frames presets by risk profile and allocation is close to the "pick and earn" framing the brand bans.
- **Recommended action:** the owner decides whether Presets is a live product and whether presets are gated by walk-forward. Then reconcile both pages. Copy needs subject-matter review before publishing.

### AG-012: Exchange coverage is never stated, and data and execution coverage are conflated
- **Severity:** Medium
- **Status:** open
- **Verified:** the verified fact and internal docs say about **45** exchanges (`PRODUCT.md:23`; `docs/ROADMAP.md:49`: "45 corretoras conectadas"). No live page checked states a number for funding and spread coverage; `/arbitrage-terminal/` says "across crypto exchanges". Execution pages cover **12** venues (`/trade-on/*`, `/broker-api-guide/`). The P2P scanner states **seven**.
- **Impact:** when asked "how many exchanges does Agon Trade cover?", engines have no first-party number and may guess or take one from elsewhere. "45 connected" (ROADMAP) vs. 12 tradable venues is a real ambiguity: data coverage is not the same as execution coverage.
- **Recommended action:** the owner confirms the current figures (data venues vs. tradable venues). Then state both on `/arbitrage-terminal/` and in `llms.txt`, worded as separate facts.

### AG-013: Several live products are absent from the product doc and verified facts
- **Severity:** **High** (raised on 2026-11-05: the owner says Copy Trading does not exist yet, and Business and Android are planned, but their pages are live and indexable)
- **Status:** open
- **Verified:** Copy Trading, Trading Presets, Business/white-label (SSO, webhooks, per-tenant theming, SDKs), the Android platform client (sideloaded "early test build"), Agon Trade Vision (Android) and the Trade Risk Card are all live and in the sitemap or navigation. None of them appear in the aeo-monitor `verified_facts`, and only white-label and Vision are mentioned in `PRODUCT.md`.
- **Impact:** the audit cannot confirm whether these descriptions are accurate (rule 3). Pages for products that are pre-release or not for sale dilute the entity and invite questions the company cannot answer.
- **Recommended action:** the owner marks each as live / beta / planned / retired. Live ones get added to verified facts; non-live ones are labelled or de-indexed after review.

### AG-014: The Latin American focus is invisible on core pages, and Spanish is tagged for Spain
- **Severity:** Medium
- **Status:** open
- **Verified:** the `/es/` page has `<html lang="es-ES">`, hreflang `es-ES` and `og:locale es_ES`. The en-us and es home pages mention no country or region (scan for Brazil/Brasil/Argentina/Latin America/LatAm/México/Colombia/Chile: 0 hits). LatAm appears only in `llms.txt` and through BRL/ARS on the terminal page. `x-default` is `/en-us/`.
- **Impact:** the target market (Latin America first) is not machine-readable on the main pages. `es-ES` tells search engines the Spanish version is for Spain. *Hypothesis:* `es-419` (Latin American Spanish, which Google supports in hreflang) would match the stated audience. This needs the owner's confirmation of which Spanish-speaking markets matter.
- **Recommended action:** the owner confirms the target Spanish markets. Then assess in the indexing/hreflang step; no change now.

### AG-015: No operator, legal entity or responsible person is named
- **Severity:** Medium (trust, for a financial product)
- **Status:** open
- **Verified:** `/terms` and `/privacy` name no company, jurisdiction or address; the only legal phrasing is "taxes… based on your jurisdiction". The `Organization` JSON-LD has no `legalName`, `logo`, `sameAs` or `contactPoint`. No person is named, and the home founder-contact block is anonymous. `PRODUCT.md` says terms, risk disclosures and LGPD are "still in progress".
- **Impact:** users and engines evaluating a tool that receives exchange API keys cannot identify who operates it. AI answers may describe it as anonymous. This is also an LGPD transparency issue for the privacy policy (legal review, not SEO).
- **Recommended action:** owner and legal decide what to disclose. Once disclosed, mirror it in the Organization JSON-LD. Nothing should be invented.

### AG-004 update (step 2)
Live JSON-LD and titles consistently use "Agon Trade". Remaining variants: `llms.txt` ("AgonTrade is available in…"), the unowned handle (AG-003), and the SDK names (AG-009). Severity stays Low.

### Outstanding questions for the owner (step 2)
1. What are the replacement Telegram and Discord channels, or should the links simply be removed? Does `contato@agontrade.io` receive mail? (AG-003, AG-008)
2. Are the SDKs published under other names, or planned? (AG-009)
3. What is the one-sentence category, and which competitor set applies to which product? (AG-010)
4. Are Trading Presets live, are they gated by walk-forward, and is "Beginner mode" intended? (AG-011)
5. What are the current data-venue and execution-venue counts? (AG-012)
6. What is the status of Copy Trading, Business/white-label, the Android client, Vision, and the Trade Risk Card? (AG-013)
7. Which Spanish-speaking markets are targeted: Argentina only, or LatAm broadly? (AG-014)
8. What operator or legal entity can be disclosed? (AG-015)
9. Which commit does production run, and will the 51 uncommitted frontend files be committed? (AG-001)

### Owner answers to the step-2 questions (2026-11-05)
| # | Owner answer (paraphrased faithfully) | Effect on findings |
|---|---|---|
| 1 | Telegram and Discord **"will be filled later"**. `contato@` deliverability was not answered. | **AG-003** fixed on a branch (see its status). **AG-008 still open:** a test email from an outside account would settle it. |
| 2 | SDKs are **planned**. | **AG-009 confirmed:** `/business/` describes three SDKs in the present tense, and none exists. Severity stays **High**. |
| 3 | The platform runs **automated trading bots on DEX and CEX, plus arbitrage**. Competitors: **Cryptohopper, 3Commas**, etc. | **AG-010:** the owner's category is *bot platform plus arbitrage*. The live Org JSON-LD and home title ("funding and spread terminal") describe only the arbitrage half, and DEX support appears only on `/business/` ("15+ CEX and DEX adapters") and `/broker-api-guide/` ("GMX v2, PancakeSwap, SushiSwap on-chain"). The `/compare/` set (Cryptohopper, 3Commas, Bitsgap, Coinrule, Pionex, WunderTrading) matches the owner. **The aeo-monitor competitor list (DCT Alpha, p2p.army, Chart Detector AI) does not**, so updating the profile is proposed (R-16; needs approval). |
| 4 | Presets: **yes**, live and gated by walk-forward. | **AG-011 reframed, downgraded to Medium:** the stale sentence is `/compare/`'s "stopped us from shipping a catalog of profitable-looking presets" (`seo_landing.rs:1749`), which now contradicts a live product. "Beginner mode" still contradicts `PRODUCT.md` ("beginners not served"); either the doc or the page is out of date. Regulated-copy review applies (§5.6). |
| 5 | Exchange counts: **unknown**. | **AG-012 open.** The site now shows four different figures: 7 (P2P), 12 (`/trade-on/`), "15+ CEX and DEX adapters" (`/business/`), and "about 45" (verified facts and `PRODUCT.md` only). The aeo-monitor `verified_facts` entry "about 45 exchanges" can't be confirmed by the owner, so it should be demoted from verified (R-16). Until a count is known, live copy should state none. |
| 6 | **No copy trading** currently; **Business tier planned**; **Android app planned**, launching soon. | **AG-013 raised to High.** `/copy-trading/` ("Mirror real top traders from OKX and Bitget…") and `/business/` ("We help crypto funds… launch compliant, automated trading experiences") are indexable and in the sitemap in all 3 locales (9 URLs: `/copy-trading/`, `/business/`, `/business/request/`), and describe products that don't exist yet. `/download/` offers a sideloaded "early test build"; that matches "launching soon" only if the build is meant to be public. |
| 7 | Spanish market: **all of South America**. | **AG-014 decided:** `es-419` (Latin America) fits better than `es-ES` (Spain), and the home pages should name the region. This is a code change in `seo.rs`/`index.html` and needs approval. |
| 8 | Didn't understand the legal-entity question. | **AG-015 still open.** Clarified in the step-3 report: which registered company, or which person, legally runs Agon Trade (e.g. a Brazilian CNPJ, a foreign LLC, or a sole trader). |

---

## Step 3: Crawler access and HTTP health (2026-11-05)

Course refs: §3.8, §3.9, §3.10.
**Method (read-only, ~200 GETs, paced at about one per second):**
- live `robots.txt` on the apex and `www`;
- a 16-user-agent matrix on `/`, `/en-us/` and `/en-us/trade/xrp/` (published bot UA strings; real bot IPs not tested);
- redirects for http, www, locale and trailing slashes;
- 404 handling for 6 non-existent URLs;
- `noindex` checks on 5 private routes;
- TLS checks on 2 hosts;
- the sitemap parsed (739 URLs), with a seeded random sample of **80** fetched;
- DNS for the apex and for the legacy domain;
- the raw origin IP on ports 80, 5000 and 8080.

Vantage point: the origin answered in about 0.09–0.15 s.

### AG-016: The origin server is reachable directly over plain HTTP, including a legacy "EpochalQuant" build
- **Severity:** **High** (security first: credentials could travel unencrypted; brand second)
- **Status:** open (ops change; owner approval needed)
- **Verified:**
  - `http://72.62.107.127:8080/en-us/` returns **200** with the full live site over **plain HTTP**, outside Traefik and TLS. `/en-us/login/` is served there too (200).
  - `http://72.62.107.127:5000/en-us/` returns **200** with a separate older build titled **"EpochalQuant Trading | Automated Crypto Trading Bots"**. It is `index, follow`, has 14k characters of text, a canonical to `https://epochalquant.cloud/en-us/` and a `/en-us/login/` page (200).
  - `epochalquant.cloud` resolves to Cloudflare (172.67.173.232, 104.21.30.229), and its root returns **404**.
  - Port 80 on the IP returns 404.
  - The cause is `docker-compose.dokploy.yml:150` (`"${FRONTEND_PORT:-5000}:5000"`, legacy service) and `:204` (`"…:-8080}:5000"`, the Agon frontend). Both publish container ports on every host interface.
- **Impact:**
  1. **Security.** Anyone who reaches a login form on the raw IP sends credentials unencrypted. *Hypothesis:* the legacy service shares the production backend (`depends_on: backend`), so these may be real user credentials. Not tested; I did not submit any form.
  2. **Brand.** A second, indexable site under a former brand describes the product as "Automated Crypto Trading Bots". Its canonical points to a domain that returns 404, so a search engine could index the IP URL itself. *Unverified:* whether it is indexed; this needs a `site:` search, which I haven't run.
  3. **Process.** Traefik headers, rate limits and any future WAF are bypassed on these ports.
- **Recommended action (ops, needs approval):** stop publishing host ports. Dokploy/Traefik reaches containers over the Docker network, so `ports:` mappings are only needed for direct debugging. The alternatives are binding them to `127.0.0.1` or firewalling 5000/8080 on the VPS. Retire or stop the legacy `EpochalQuant` frontend service if it is unused. Confirm Dokploy's domain targets before changing anything, because the comment at `:200-203` says a Dokploy domain must target the container port.

### Positive checks (Verified)
| Check | Result |
|---|---|
| Crawl access per agent | All 16 UAs get identical responses on all 3 pages: same md5, 200, `index, follow`, self-canonical, 1 H1. No UA-based blocking or cloaking. |
| Rendering without JS | SSG HTML contains the full text: 10.8k characters on the home page and 4.8k on a `/trade/` page. The WASM app hydrates afterwards. Complies with §3.9. |
| robots.txt | `User-agent: * Allow: /`, plus the sitemap and an `llms.txt` pointer. No AI-specific policy (owner decision; see question 1). |
| Locale root | `/` → **302** `/en-us/` with `Vary: Accept-Language` and `no-store`, the same for every UA. `x-default` is `/en-us/`. `/en-us` → 307 `/en-us/`; `/en/` → 308 `/en-us/`. |
| Redirects | `http://` → 301 `https://` (apex and www). `www` is not redirected (AG-007). |
| hreflang | Reciprocal `en-US`, `pt-BR`, `es-ES` and `x-default` on home and `/trade/` pages. Spanish tag: AG-014. |
| Private routes | `/dashboard/`, `/login/`, `/register/`, `/profile/` and `/arbitrage/` all have `noindex, follow`. robots.txt does not block them, so `noindex` can be read (correct). |
| 404 handling | 6 non-existent URLs (top level, locale, trade, blog, compare, vault) return a real **404** with `noindex`. Their canonical points to `/en-us/` (harmless with a 404, but could be removed). |
| Duplicates | `/en-us/index.html` and the locale-less `/support/` return 200 but canonicalise correctly. |
| TLS | Apex and www: Let's Encrypt, valid to 2027-01-11 (67 days). HSTS is set. |
| Sitemap | 739 URLs, all on the apex: en-us 259, pt-br 240, es 240 (618 are `/trade/`). A random sample of 80 returned **80/80** 200, self-canonical, indexable, 1 H1. Only 12 URLs carry `lastmod`; leaving it out is better than inventing it. |
| Response time | Average TTFB 0.13 s in the sample; 0.09–0.15 s on core pages. |
| DNS | Delegated to `dns-parking.com` (Hostinger), consistent; A record 72.62.107.127. No CDN proxy. |

### Outstanding questions for the owner (step 3)
1. Training crawlers (GPTBot, ClaudeBot, CCBot, Google-Extended…): allow or deny? Search and user-triggered agents stay allowed either way.
2. Is the legacy `EpochalQuant` frontend on port 5000 still needed, and does it talk to the production backend? (AG-016)
3. Do you own `epochalquant.cloud`? It is live on Cloudflare and returns 404. (AG-016)
4. Until Copy Trading and Business launch, should their pages be labelled "coming soon", set to `noindex`, or removed? (AG-013)
5. Which registered company or person runs Agon Trade publicly? (AG-015)

---

## Owner decisions and fixes (2026-11-05, after step 3)

**Owner answers:**
- (1) AI crawlers: **allow everything**. Already the case (`Allow: /` for all); no change.
- (2) **Owns `epochalquant.cloud`**; port 5000 is "not necessary anymore".
- (3) Unlaunched pages: **hidden**.
- "You can do the proposed actions."

**Implemented and pushed to `main` (`c4733fa`, 2026-11-05). Nothing is deployed:** deployment is manual (`scripts/publish_images.sh`, then paste the compose into Dokploy).

| Finding | Change | Where | Status |
|---|---|---|---|
| AG-003 | Telegram/Discord removed; support email → `contato@agontrade.io` | `AgonTrade_Frontend` branch `fix/contact-channels` `6938955`, **pushed** | in-progress (merge + deploy) |
| AG-013 | `/copy-trading/`, `/business/`, `/business/request/` (3 locales): `noindex, follow` (`unlaunched_segments` in `robots_for_path`) and removed from the sitemap (9 URLs); pages stay reachable | branch `aeo/hide-unlaunched-and-copy` `c4733fa` (on top of the contact fix), **pushed** | in-progress |
| AG-009 | Business copy no longer names `@agontrade/sdk` / PyPI / crates.io and says the SDKs are planned and not yet published | same branch | in-progress |
| AG-011 | `/compare/` sentence → "the gate every trading preset has to pass before it can run with real money". "Beginner mode" vs `PRODUCT.md` not changed (doc, owner) | same branch | in-progress |
| AG-014 | `es-ES` → `es-419` (hreflang, `<html lang>`, `index.html`); `og:locale` → `es_LA` via `i18n::og_locale`; `es-419` accepted by the language matcher | same branch | in-progress |
| AG-016 | `docker-compose.dokploy.yml` (root folder, no working git): legacy `frontend` host port removed; `frontend-agon` bound to `127.0.0.1:8080`. Backup: session scratchpad `docker-compose.dokploy.yml.bak-2026-11-05`. YAML parses. | local file | in-progress (owner pastes into Dokploy and removes the leftover container) |
| AG-010, AG-012 | aeo-monitor profile: competitors → Cryptohopper, 3Commas, Bitsgap, Coinrule, Pionex, WunderTrading. "About 45 exchanges" removed from `verified_facts`. Added CEX+DEX bots, presets gated, unlaunched products. `AgonTradeSupport`, `agontrade.com`, `@agontrade/sdk` added as red flags. | aeo-monitor DB | resolved |

**Checks:**
- `cargo test -p agontrade_frontend --features ssg --lib seo::`: 4/4, including the new `unlaunched_product_pages_are_noindex`.
- `cargo check` WASM `--features web`: OK (pre-existing unused-import warnings only).
- `cargo check --bin ssg`: OK.

**Working tree:** the same edits are mirrored into the uncommitted `AgonTrade_Frontend` working tree. Three files applied as a patch; `seo.rs` and `ssg.rs` were adapted by hand because that tree already differs (e.g. `beginner-guide` is `noindex` there). The working tree was **not compiled**.

**AG-016, important:** the legacy `frontend` service is behind `profiles: ["agontrade"]` and is "OFF by default" in this compose, yet port 5000 still answers. The running container is a **leftover from an earlier deploy**; Compose does not stop containers for disabled profiles. Removing the port from the file is not enough. On the VPS: `docker ps --filter publish=5000` and then `docker rm -f <id>`, or stop it in Dokploy. After the compose is pasted and redeployed, re-check that `http://72.62.107.127:8080/` and `:5000/` no longer answer.

---

## Step 4: Indexability: sitemap composition, canonicals, hreflang (2026-11-05)

**Method:** all 739 sitemap URLs classified. Page pairs compared by `<main>` text similarity. Canonicals and hreflang come from step 3 (80/80 self-canonical; reciprocal hreflang).

| Family | en-us | pt-br | es | Total |
|---|---|---|---|---|
| `/trade/{asset}/{venue}/` | 162 | 162 | 162 | 486 |
| `/trade/{asset}/` | 43 | 43 | 43 | 129 |
| `/trade-on/{venue}/` | 12 | 12 | 12 | 36 |
| Blog posts / compare | 12 + 7 | — | — | 19 (English only, correctly not hreflang'd to other locales) |
| Core, tools, legal, hubs | 23 | 23 | 23 | 69 (9 of them hidden by `c4733fa` after deploy) |

### AG-017: The `/trade/` matrix (651 URLs, 88% of the sitemap) is mostly shared template text
- **Severity:** Medium (Hypothesis on impact; needs GSC)
- **Status:** open
- **Verified:**
  - BTC/Binance vs LINK/KuCoin share **83%** of their text; `/trade/bitcoin/` vs `/trade/xrp/` share **84%**.
  - The unique part per page is the asset name, an asset-class line, a venue description, the venue's credential fields and a short per-asset research paragraph.
  - The pt-br version is a real translation (17% overlap with en-us), so the locale copies are not duplicates.
- **Impact:** same mechanism as Connect Cleaner's CC-019, at smaller scale. 486 asset×venue pages that are 83% identical are unlikely all to be indexed or cited. The 129 asset pages carry the per-asset research, the most distinctive content.
- **Recommended action:** with GSC data, consider keeping `/trade/{asset}/` and `/trade-on/{venue}/` indexable and setting asset×venue pages to `noindex` (or canonical to the asset page) where they get no impressions. No change until data is seen.

### Outstanding questions (step 4)
1. GSC access or exports for agontrade.io? (AG-017)
2. Confirm in Dokploy → Domains that agontrade.io targets service `frontend-agon`, port **5000** (container port). The compose comment says so; this keeps AG-016 safe.

---

## AG-001 correction (2026-11-05, step 5): production is built from the local working tree, not from git
- **Verified:**
  - The live `llms.txt` text ("Agon Trade is software for building, testing and automating crypto trading strategies…") exists **only** in the uncommitted working tree (`AgonTrade_Frontend/frontend/src/bin/ssg.rs:1917`); `git show HEAD:frontend/src/bin/ssg.rs` has 0 matches.
  - `scripts/publish_images.sh:81` tags images with the root repo's `git rev-parse`, which fails because the root gitfile is broken, so tags end in `-nogit`.
  - `docker-compose.dokploy.yml` runs `agontrade-frontend:20261105-110631-nogit`, and local Docker holds `…-nogit` images.
- **This reverses the step-1/2 hypothesis** that production runs committed code. Production runs whatever is in `~/Code/AgonTrade/AgonTrade_Frontend` (including the 51 uncommitted files) at publish time.
- **Consequences:**
  1. Pushing to GitHub `main` (done 2026-11-05) does **not** change what ships.
  2. The next `publish_images.sh` ships the working tree, which already contains the mirrored AEO edits (AG-003/009/011/013/014). Those were compile-checked in the working tree on 2026-11-05; see the session log.
  3. GitHub `main` (`c4733fa`) and production will keep diverging until the working tree is committed.
- **Severity:** AG-001 raised to **High** (release provenance: there is no record of which code is live).
- **Recommended action:** commit the working tree (so GitHub matches production), and fix the root git link (or have `publish_images.sh` take the SHA from `AgonTrade_Frontend`) so image tags identify a commit.

---

## Step 5: Brand positioning and narrative (2026-11-05, owner instruction "TASK 2")

Course refs: §2.4 #2, §3.2, §3.3, §4.7, §5.6 (regulated market: subject-matter review before publishing any of the copy below), Template F.

**Method:**
- Live en-us, pt-br and es home pages: title, meta, H1, all H2/H3 with the paragraph that follows, Organization JSON-LD, footer.
- Live `llms.txt`.
- Term counts in body text.
- Source lines are **working-tree** line numbers (that is what production is built from; see the AG-001 correction).
- The owner's category (2026-11-05): automated trading bots on CEX and DEX, plus arbitrage; competitors Cryptohopper, 3Commas, etc.

**Retrieval test:**

| Question | What the site's machine-readable text says | Verdict |
|---|---|---|
| What is Agon Trade? | Title/meta/Org: "Crypto funding and spread terminal, net of fees". H1: "Test a strategy on this market before it trades". First paragraph: "crypto trading software that turns your trading idea into a bot…". Footer: "A research platform for crypto trading". `llms.txt`: "software for building, testing and automating crypto trading strategies" | ❌ four answers; the owner's terms "trading bots" and "arbitrage" are absent from title, meta and Org JSON-LD in all 3 locales (AG-018) |
| Who is it for? | Not stated on any core page (AG-019) | ❌ |
| What makes it different? | Validation before real money, a written verdict, a research ledger including failures, trade-only keys with withdrawal keys refused, independent risk limits | ✅ **strong and evidenced** (AG-021) |
| How much does it cover? | "every venue we connect", "dozens of venues" | ⚠️ vague (AG-012, AG-020) |

### AG-018: The primary positioning lines omit the owner's category terms, and the H1 is not self-contained
- **Severity:** High (narrative gap; extends AG-010 with the concrete lines to change)
- **Status:** open (wording needs owner approval and subject-matter review)
- **Verified:**
  - `meta.home.title` (`i18n.rs:548`) "AgonTrade | Crypto funding and spread terminal, net of fees" and `meta.home.description` (`:549`), also used as the Organization JSON-LD description on every page.
  - pt-br and es carry the same "Terminal de funding e spreads / funding y spreads" framing.
  - Body term counts on the en-us home page: "arbitrage" 2, "bot" 35, "DEX" 8. On pt-br, "arbitragem" 2; on es, "arbitraje" 2.
  - The words that name the category ("trading bot", "arbitrage") are therefore in the body but **not** in the title, meta or Organization description, the fields search snippets and entity summaries are built from.
  - H1 (`:1126`) "Test a strategy on this market before it trades.": "this market" refers to a live widget, so the sentence means nothing when retrieved on its own (§3.2, atomic content).
  - Footer (`:1431`) "A research platform for crypto trading…" is a fourth category.
- **Impact:** for "best crypto trading bot" or "crypto arbitrage tool" prompts, the page's own summary fields describe something else ("funding and spread terminal"). Compare pages place Agon Trade beside Cryptohopper and 3Commas, but its home page doesn't say it is the same kind of product.
- **Recommended copy (en; mirror in pt-br/es after approval):**

| Surface | Before | After |
|---|---|---|
| `meta.home.title` | "AgonTrade \| Crypto funding and spread terminal, net of fees" | "AgonTrade \| Crypto trading bots and arbitrage terminal, tested before they trade" |
| `meta.home.description` + Org JSON-LD | "Funding rates and price gaps across crypto exchanges, net of fees and depth, with execution from your own trade-only keys. Every strategy is tested before it trades." | "Crypto trading bots for centralized and decentralized exchanges, plus a funding-rate and price-gap arbitrage terminal net of fees. Every bot must pass walk-forward validation before it can use real money. Trade-only keys." |
| H1 (`:1126`) | "Test a strategy on this market before it trades." | "Crypto trading bots that must pass validation before they trade." |
| Footer (`:1431`) | "A research platform for crypto trading: test your strategy against history, prove it on new data, practice it with no money on the line, then automate it — on your own exchange account, with your keys encrypted." | "Crypto trading bots and arbitrage tools, validated before they trade: test your strategy against history, prove it on new data, practice it with no money on the line, then automate it on your own exchange account, with your keys encrypted." |
| `llms.txt` summary (`ssg.rs:1917`) | "> Agon Trade is software for building, testing and automating crypto trading strategies, with evidence-led quantitative research." | "> Agon Trade is crypto trading software for Latin America: automated trading bots on centralized and decentralized exchanges that must pass validation before using real money, and an arbitrage terminal for funding rates and price spreads net of fees." |
| pt-br title | "Agon Trade \| Terminal de funding e spreads cripto, líquido de taxas" | "Agon Trade \| Robôs de trading cripto e terminal de arbitragem, testados antes de operar" |
| es title | "Agon Trade \| Terminal de funding y spreads cripto, neto de comisiones" | "Agon Trade \| Bots de trading cripto y terminal de arbitraje, probados antes de operar" |

### AG-019: No core page says who the product is for, or who it is not for
- **Severity:** Medium (narrative gap; overlaps with AG-014)
- **Status:** open
- **Verified:**
  - None of the en/pt-br/es home pages names an audience (trader type, capital range, region); scans for Brasil, América Latina and Latinoamérica return 0.
  - `PRODUCT.md` defines the primary audience (arbitrage and funding traders with roughly US$10k–500k) and says "passive income" beginners are not served.
  - The owner states the market is Brazil plus Spanish-speaking South America.
  - Trading Presets has a "Beginner mode" (AG-011), so the "not for beginners" line conflicts with the product.
- **Impact:** an AI asked "is Agon Trade for beginners?" or "is it for Brazil?" has no first-party answer. That matters in a regulated category, where the right answer protects the brand.
- **Recommended copy:** add one sentence under the H1, in each locale. The owner must confirm the beginner stance first.
  - Before: *(none)*
  - After (en): "For traders in Brazil and Latin America who automate strategies or trade funding and price-gap arbitrage across exchanges. Not built for anyone looking for passive income."
  - After (pt-br): "Para traders no Brasil e na América Latina que automatizam estratégias ou operam arbitragem de funding e spreads entre corretoras. Não é para quem busca renda passiva."

### AG-020: Vague scope, unsupported comparison and claims that conflict with product status
- **Severity:** Medium
- **Status:** open

| Location | Before | Problem | After |
|---|---|---|---|
| `i18n.rs:1036` | "Funding rates and price gaps across every venue we connect…" | Unbounded; no number or list (AG-012) | "Funding rates and price gaps across the exchanges listed below…" (the live roster), or a number once the owner confirms it |
| `i18n.rs:1075` | "Agon Trade screens dozens of venues and many more spot and perpetual pairs" | Vague quantity a model will repeat as fact | Name the venues, or "the exchanges in the live roster below" |
| `i18n.rs:1301` | "The part most bot platforms skip." | Comparative claim about competitors with no support on the page | "Backtest, Monte Carlo, walk-forward and paper trading: every strategy goes through all four before it can touch real money. See how other platforms compare →" (link `/compare/`) |
| `i18n.rs:1316` | "…each preset says plainly whether it cleared validation or not." | Implies uncleared presets are offered; the owner says presets are gated | "Presets become available only after they clear walk-forward validation." *(owner to confirm)* |
| `i18n.rs:3253` (mobile prompt, shown to phone visitors) | "A mobile app version is available." | The owner says the Android app is planned; `/download/` offers an "early test build" | "An early test build of the Android app is available to try." |

### AG-021: The differentiator is strong and evidenced (positive), but the method has no consistent name
- **Severity:** Low (opportunity, §3.3)
- **Status:** open
- **Verified (positive):**
  - "Most ideas die here. That's the point."
  - The five gates: Backtest → Monte Carlo → Walk-forward → Paper → Live.
  - "Every run ends in APPROVED, REJECTED, or NEEDS MORE DATA — stored against the exact settings".
  - "3.5 million backtests. Most failed. Here is the ledger. … what we tested, what came out, on how much data".
  - Trade-only keys, with withdrawal-permission keys refused at connect time.
  - Risk limits that run independently of the strategy.
  - Specific, consistent across the three languages, backed by published research with sample sizes, and free of banned language. This is the best-positioned copy in either audit.
- **Gap:** the pipeline is called "validation stack" (home), "validation pipeline" (`llms.txt`), "Bots Terminal" (`llms.txt`) and "the same battery" (home). A named, consistently used method is easier for engines to attach to the brand (§3.3; naming does not guarantee credit).
- **Recommended action:** the owner picks one name for the gate sequence plus verdict (e.g. "the Agon validation pipeline") and uses it in the H2, `llms.txt`, blog methodology posts and compare pages.

### Outstanding questions (step 5)
1. Approve or adjust the category line: "Crypto trading bots and arbitrage terminal, tested before they trade"? (AG-018)
2. Is Agon Trade for beginners (Presets has "Beginner mode") or not (`PRODUCT.md`)? (AG-019, AG-011)
3. Are any presets offered that have not cleared walk-forward? (AG-020)
4. What should the validation method be called? (AG-021)
5. Still open: exchange counts (AG-012), legal entity (AG-015), `contato@` deliverability (AG-008).
6. Will you commit the working tree so GitHub matches production? (AG-001)

---

## Owner answers to the step-5 questions (2026-11-09)

| # | Owner answer | Effect |
|---|---|---|
| 1 | Category line **approved**: "Crypto trading bots and arbitrage terminal, tested before they trade" | **AG-018/AG-010 decided.** Apply the AG-018 before/after table (title, meta, Org JSON-LD, H1, footer, `llms.txt`, pt-br/es titles). |
| 2 | **Not for beginners** | **AG-019 decided:** add the audience sentence ("…Not built for anyone looking for passive income."). **AG-011:** Trading Presets' "Beginner mode" (`trading_presets.rs:21`) contradicts this; recommend renaming it to describe what it does (e.g. "Guided mode") without inviting beginners. That is a product decision for the owner. |
| 3 | **No preset is available without passing validation** | **AG-020:** replace "each preset says plainly whether it cleared validation or not" (`i18n.rs:1316`) with "Presets become available only after they clear walk-forward validation." Also makes the `/compare/` fix (already done in `c4733fa`) consistent. |
| 4 | Validation method name: **"Testing pipeline"** | **AG-021:** use "testing pipeline" (pt-br "pipeline de testes", es "pipeline de pruebas") consistently in the home H2/H3s, `llms.txt` ("Bots Terminal and validation pipeline" → "Bots Terminal and testing pipeline"), blog methodology posts and compare pages. |
| 5 | **Will commit the local frontend folder** | **AG-001 / R-19:** the owner's action. After it lands, GitHub `main` must be reconciled with `c4733fa` (both contain the same AEO edits; a merge should be clean apart from `seo.rs`/`ssg.rs`, which were adapted by hand). |

All copy remains subject to the regulated-content caution (§5.6). The owner has now approved the wording for items 1–4.

---

## Implementation of step 5 (2026-11-09, owner: "implement")

Commit **`a85c451`** on `main` (fast-forwarded from `d052d3c`; pushed). The owner had committed the working tree first, so GitHub `main` and the local folder (what `publish_images.sh` builds) are identical. **Not deployed yet.**

| Finding | Change (en / pt-br / es) |
|---|---|
| AG-018 | Title "AgonTrade \| Crypto trading bots and arbitrage terminal, tested before they trade" (rendered "Agon Trade" by `apply_brand.sh`). New `meta.home.description`, which also feeds the Organization JSON-LD. H1 "Crypto trading bots that must pass validation before they trade." Footer description and `llms.txt` summary rewritten. |
| AG-019 | Hero subtitle adds the audience: Brazil and Latin America; automation and funding/price-gap arbitrage; "not for beginners or for anyone expecting effortless returns". "Passive income" is avoided because it is a monitored red flag. "Beginner mode" on Presets is not renamed (product decision). |
| AG-020 | `home.cap.strategy.body` → "presets become available only after they clear walk-forward validation"; `home.cap.validation.body` lists the four gates instead of "the part most bot platforms skip"; "every venue/exchange we connect" → "the exchanges we connect"; "dozens of venues" removed; `mobile_app.body` → "early test build of the Android app". |
| AG-021 | "Testing pipeline" / "Pipeline de testes" / "Pipeline de pruebas" (home capability title, `llms.txt` product line). |

**Checks:**
- `cargo check` WASM (`--features web`) and SSG: OK.
- `cargo test --lib`: 215/216. The failing `branding::tests::css_override_emits_accent_variants_and_glow` fails identically on `d052d3c` without these changes: pre-existing and reported, not fixed.

## Step 6: Competitor research (2026-11-09, owner instruction "TASK 3")

Course refs: §5.1 B6, §5.4 (COMPETITOR with rationale), §2.9, §2.11, §4.7 (factual accuracy).

**Method:**
- 3 public web searches plus 2 to verify the 3Commas transition.
- Read-only, paced GETs of each candidate's home page, `robots.txt`, `llms.txt` and sitemap, using the same extractor for each (`scratchpad/compprobe.py`).
- Feature pages read: Cryptohopper `/features/backtesting`, `/features/exchange-arbitrage` and `/pt-br`; WunderTrading `/en/spread-trading` and `/pt`.
- 3Commas help-centre article "3Commas V2: Everything You Need to Know".
- AgonTrade's live `/en-us/compare/3commas/` and its source (`frontend/src/pages/seo_landing.rs:1442-1600`).

QuantPilot, Sharpe and WunderTrading's arbitrage page returned 403 or 429 to automated requests; anything about them comes from search results and is marked accordingly. Nothing here measures market share, traffic or AI visibility.

### Competitor set

AgonTrade sells two things (owner-approved category, 2026-11-09): **bots on CEX and DEX** and an **arbitrage terminal**. Each has its own competitor set.

**A. Bot platforms** (owner-named 2026-11-05 and already on the aeo-monitor profile with rationale):

| Competitor | Model and positioning (home title/H1, verified) | Languages (hreflang) | Evidence on its site | Notes |
|---|---|---|---|---|
| Cryptohopper | "The world's most customizable crypto trading bot"; marketplace, copy bot, AI, arbitrage, market making, paper trading, backtesting | 14 incl. **pt-br, es** | `AggregateOffer`/`SoftwareApplication` JSON-LD; Trustpilot widget; 3,120-URL sitemap; `llms.txt` | Home page uses "passive income" (3 times) |
| 3Commas | **v1 deactivated 2026-09-11** (own help centre). Successor "v2" was "built in partnership with WunderTrading". Separately launched **QuantPilot**, positioned in press releases as an agentic AI platform to "research markets and test strategies before live trading" | sitemaps for EN, **ES, BR**, TR, RU | home page not readable (403; one request was redirected to `quantpilot.com?utm_source=3commas…homepage_redirect`) | see AG-022 |
| Bitsgap | "Universal Platform for Crypto Trading and Trading Bots"; grid, DCA, demo mode, terminal | 18 incl. **pt, es** | `AggregateRating`, `Review`, `FAQPage` JSON-LD; hundreds of per-coin/per-exchange bot pages; `llms.txt` | |
| Coinrule | "Create AI Trading Bots", crypto **and stocks** (Trading 212, Webull) | none | `AggregateRating`, `Review`, Trustpilot (7 mentions); `llms.txt` | Home page uses "passive income" and "guarantee" |
| Pionex | "Exchange for Crypto Trading Bot": an **exchange** with built-in bots, no API-key model | 8 incl. **pt, es** | home page is a JS shell (255 words in the raw HTML), no JSON-LD | different custody model |
| WunderTrading | "Crypto Trading Bot for Automated Trading"; TradingView bots, DCA, grid, **Spreads & Arbitrage terminal**, multi-exchange; now also 3Commas' v2 partner | 12 incl. **pt, es** | per-exchange bot pages; Trustpilot; `llms.txt`; blocks only Bytespider | overlaps **both** products |

**B. Arbitrage and funding tools** (not on the profile; candidates from public sources, **owner to confirm**):

| Candidate | Evidence | Overlap |
|---|---|---|
| p2p.army | Already named in the repo docs (the earlier aeo-monitor list); independently described in a 2026 scanner round-up as a P2P/CEX/DEX arbitrage scanner covering Binance P2P and Bybit P2P (search result, site not fetched) | The terminal's **P2P USDT routes in BRL/ARS** |
| Sharpe (sharpe.ai) | Own pages (search result text): its cross-exchange scanner "normalizes funding to per-hour rates", ranks the venue pair "adjusted for opening spread"; its DEX scanner compares DEX pools with CEX spot. Home page returned 429. | The terminal's **funding and spread, net of costs** |
| WunderTrading Spreads & Arbitrage terminal | Read directly: "run arbitrage across two exchanges", futures and calendar spreads, two-leg entries | Spreads, cross-exchange |
| Cryptohopper exchange arbitrage | Read directly: "Prices between exchanges and pairs differ. Profit from that." | Cross-exchange arbitrage (bots) |

Also seen in search, not evaluated: ArbitrageScanner, P2P Surfer, Uniqum, Otomato's funding scanner. They are listed only so the AI baseline can confirm or drop them.

### What the comparison shows

- **The testing pipeline is a verifiable difference on the pages read.** "walk-forward", "Monte Carlo" and "out-of-sample" appear **0 times** across the Cryptohopper, Bitsgap, Coinrule, Pionex and WunderTrading home pages and the Cryptohopper backtesting page; AgonTrade's home page uses them 5, 4 and 2 times. This supports the `/compare/` rows that say "Not documented", **only** as "not on the pages we read on 2026-11-09". Help centres and docs were not searched.
- **The closest positioning rival is now QuantPilot (3Commas),** which markets testing strategies before live trading. That is AgonTrade's core line ("Every strategy is tested before it trades"). Its feature depth (walk-forward? Monte Carlo?) is **unverified**; the site returned 403.
- **Languages are not a differentiator.** 5 of the 6 bot platforms publish Portuguese and Spanish; only Coinrule doesn't. AgonTrade's specific LatAm assets are the **BRL/ARS P2P routes** and its trilingual research, not the languages themselves.
- **Evidence of expertise:** rivals use review platforms (Trustpilot) and rating markup (Bitsgap, Coinrule). AgonTrade has none, but it has something none of them publishes on the pages read: **negative-results research** (3.5 million backtests; "indicator signals passed 0 of 400 tests"). This is its strongest citable asset. It must stay labelled as past, hypothetical results.
- **Claims language:** Cryptohopper and Coinrule use "passive income"; AgonTrade's red-flag list bans it. That is a positioning contrast already in AgonTrade's favour (AG-019: not for beginners or passive income).

### AG-022: The live 3Commas comparison describes a product that was shut down

- **Severity:** High (factual accuracy about a named competitor, on a page built to be cited)
- **Verified:**
  - **3Commas' own help centre:** "3Commas v1 was deactivated on September 11, 2026. All bots and automations have stopped". v2 is "the successor to 3Commas, built in partnership with WunderTrading"; bots were not migrated automatically.
  - **AgonTrade's live page:** `https://agontrade.io/en-us/compare/3commas/` (title "Agon Trade vs 3Commas: An Honest Comparison (2026)") still describes v1: SmartTrade "the strongest in the category", "DCA bot presets are the reference implementation", and futures "around $50/mo at time of review".
  - **No date anywhere:** there is no "as of" or "checked on" date on the page; `seo_landing.rs` holds the text with "at time of review" but no date.
  - The `/compare/wundertrading/` page says nothing about WunderTrading now running 3Commas v2.
- **Impact:** a page titled "Honest Comparison (2026)" that is wrong about the rival's current product is a credibility risk, both with readers and with engines that check facts across sources (Course §4.7). It also misses that AgonTrade's closest positioning rival in that family is now QuantPilot.
- **Recommended action (owner choice):**
  - **(a)** rewrite `/compare/3commas/` around the v1 → v2 transition, citing 3Commas' own help article with its date, and drop v1 feature claims we can't re-verify; or
  - **(b)** retire the page (410 or redirect to `/compare/`) until v2 or QuantPilot can be evaluated.

  In either case:
  - add a visible "Checked on YYYY-MM-DD" date to every comparison page and its competitor rows;
  - note the 3Commas v2 partnership on the WunderTrading page.

  Code: `frontend/src/pages/seo_landing.rs:1507-1526` and the 3Commas entry in `seo.rs`. Golden or SSG tests may need updating (`frontend/tests/routes.rs` lists the slug).

### AG-023: Comparison pages state an unconfirmed exchange count, and their claims about rivals carry no source or date

- **Severity:** Medium
- **Verified:**
  - Every `/compare/*` page renders `OUR_VENUES` = "12 exchange adapters covering spot and USDT-M perpetuals" (`seo_landing.rs:1481`; live on `/en-us/compare/3commas/`). The verified-facts rule (AG-012) is that the count is **not confirmed by the owner, do not state one**.
  - Rival rows such as "Not documented" and "top tier around $107.50/mo at time of review" carry no source URL or check date.
- **Impact:**
  - The count contradicts other figures on the site (7 / 12 / "15+", AG-012).
  - Undated rival prices go stale silently, as 3Commas just showed.
- **Recommended action:**
  - Replace `OUR_VENUES` with a description that doesn't count (e.g. "Spot and USDT-M perpetual adapters; see the supported-exchange list"), or with the code-derived count once R-12 confirms it.
  - Give each rival row a source link and a check date; the evidence for "Not documented" is in this section.
  - Do not add any QuantPilot claims until its pages can be read.

### AG-024: The arbitrage terminal has no competitor set, and no page answering "how is this different from a scanner?"

- **Severity:** Medium
- **Verified:**
  - All 6 `/compare/` pages are bot platforms. The aeo-monitor profile has only bot platforms.
  - Tools selling the same job as the terminal exist and describe themselves in near-identical terms. Sharpe's text: funding normalised per hour, ranked net of opening spread. p2p.army: P2P/CEX/DEX scanner, already named in the repo's own docs.
- **Impact:** the goal's second buyer (arbitrage and funding-rate traders, LatAm first) asks questions like "best funding-rate arbitrage scanner" or "arbitragem P2P USDT BRL". AgonTrade has no comparison content for them, and the baseline would have nothing to measure against.
- **Hypothesis (unverified):** the BRL/ARS P2P routes, net of taker fees on both legs and order-book depth, across 7 named exchanges, are a narrower and more LatAm-specific offer than the global scanners. This must be checked against each tool's own pages before any page claims it.
- **Recommended action:**
  1. The owner confirms or replaces the arbitrage set (p2p.army, Sharpe, WunderTrading Spreads & Arbitrage; others only if named).
  2. Add it to aeo-monitor as a second group (profile edit; needs approval).
  3. Draft one pt-BR/es page on how the terminal computes a net spread, using only verified mechanics. A comparison page waits until the rivals' pages are read.

### AG-025: English-only comparison pages in a LatAm-first market

- **Severity:** Low (decision needed; no data either way)
- **Verified:**
  - `seo_landing.rs:1446-1450` makes `/compare/*` English-only, on the stated reasoning that "comparison-intent search for this category is overwhelmingly English".
  - Five of six rivals publish Portuguese and Spanish versions (hreflang). Cryptohopper's `/pt-br` home page is translated ("O bot de trading de criptomoedas mais personalizável do mundo").
- **Unverified:** the code comment's claim about search intent. No GSC or search-volume data was available, and none is invented.
- **Recommended action:** keep as is until GSC shows how pt-BR/es users reach `/compare/`. Then decide. If AG-024's arbitrage page is built, write it in pt-BR and es first, since that buyer is LatAm-specific.

### Questions for the owner (step 6)

1. 3Commas comparison: rewrite around the v2 transition, or retire it for now? Should QuantPilot be evaluated as a competitor? (AG-022)
2. Approve replacing "12 exchange adapters" on the comparison pages? (AG-023, linked to AG-012)
3. Arbitrage competitors: are p2p.army, Sharpe and WunderTrading's spread terminal the right set? Any others you see? (AG-024)
4. Do you have Search Console data for `/compare/` from Portuguese and Spanish users? (AG-025)

## Owner answers to the step-6 questions (2026-11-11)

| # | Question | Answer | Effect |
|---|---|---|---|
| 1a | 3Commas page: rewrite around the shutdown, or retire it? | "Add that information about the page" (rewrite) | Draft below (AG-022) |
| 1b | Treat QuantPilot as a competitor? | Yes | **Done:** added to aeo-monitor `agontrade` with rationale. Its site returns 403 to every automated fetch, so there is no comparison page until it can be read; the 3Commas page mentions it, quoting 3Commas' own help centre. |
| 2 | Replace "12 exchange adapters"? | Yes | Draft below (AG-023); "12 exchange adapters" added to the profile's red flags. |
| 3 | Is the arbitrage set right (p2p.army, Sharpe, WunderTrading spreads)? | Yes | **Done:** p2p.army and Sharpe added to aeo-monitor; WunderTrading's rationale now covers its spreads terminal and its 3Commas v2 role (AG-024 set confirmed). |

### Source for the rewrite (read 2026-11-11)

3Commas help centre, "3Commas V2: Everything You Need to Know" (`https://help.3commas.io/en/articles/16245835-3commas-v2-everything-you-need-to-know`, dated 11 September 2026):

- "3Commas v1 was deactivated on September 11, 2026. All bots and automations have stopped, and any orders already placed on your exchange remain live but are no longer managed by 3Commas."
- "V2 is the successor to 3Commas, built in partnership with WunderTrading". It "keeps the tools you know and adds new features, including Hyperliquid integration and Multi-API trading".
- **Migration:** strategies "do not transfer to v2 automatically"; they are rebuilt by hand in v2.
- **Funds:** "They always sit on your own connected exchange, never with 3Commas."
- **QuantPilot:** "a new AI-powered trading product developed by the 3Commas team" that "lets you generate, edit, and run trading strategies using AI, research markets, and build automations through natural-language workflows".
- **Not mentioned:** SmartTrade, DCA and grid are not mentioned in the article. For QuantPilot, it mentions no backtesting, walk-forward or Monte Carlo, no exchanges and no pricing. `quantpilot.com` returns 403.

### Draft: `/compare/3commas/` rewrite (AG-022)

**Status:** draft only. **File:** `frontend/src/pages/seo_landing.rs`, the `3commas` entry (`:1507-1526`).

- **`model`:** "Cloud SaaS. Version 1 was shut down on 11 September 2026; its successor, v2, was built with WunderTrading"
- **`strength`:** "3Commas was one of the best-known bot platforms, and its successor keeps that lineage: 3Commas says v2 'keeps the tools you know' and adds Hyperliquid integration and multi-API trading. If you ran bots on 3Commas before the switch-off, v2 is the closest continuation of what you had. 3Commas has also launched QuantPilot, which it describes as an AI product to 'generate, edit, and run trading strategies using AI, research markets, and build automations'."
- **`pick_them_if`:** "you ran bots on 3Commas v1 and want the nearest continuation of those tools. Note that v1 strategies did not move across automatically and have to be rebuilt in v2."
- **`difference`:** "If you are rebuilding your bots anyway, it is a natural point to test them first. Every strategy on Agon Trade goes through backtest, Monte Carlo, walk-forward and paper trading, and must pass walk-forward validation before it can trade real money. A strategy that worked on 3Commas v1 is not evidence that it will work now; that is the question we built the platform to answer."
- **Rows** (replacing the 9 current rows). Every "theirs" cell is from the help article above. The rows we cannot re-verify for v2 are removed: SmartTrade, DCA/grid presets, futures price, entry price.

| axis | ours | theirs |
|---|---|---|
| Status | Live | "3Commas v1 was deactivated on September 11, 2026"; v2 built "in partnership with WunderTrading" |
| Moving existing bots | — | v1 strategies "do not transfer to v2 automatically"; rebuilt manually |
| Rolling walk-forward validation | `OUR_WALKFORWARD` | Not mentioned in 3Commas' v2 article |
| Monte Carlo simulation | `OUR_MC` | Not mentioned in 3Commas' v2 article |
| Explicit rejection verdict | `OUR_VERDICT` | Not mentioned in 3Commas' v2 article |
| Exchange connections | new `OUR_VENUES` (below) | v2 adds Hyperliquid integration and multi-API trading |
| Custody | `OUR_CUSTODY` | Funds "always sit on your own connected exchange" |

- **Visible line under the table:** "3Commas information checked on 11 November 2026 against 3Commas' own help centre ([source](https://help.3commas.io/en/articles/16245835-3commas-v2-everything-you-need-to-know))." This needs a small template addition: a per-competitor `checked_on` and `source` field rendered on every comparison page (AG-023). The other five pages show their own date; until each is re-checked, their date is the last review, and the template says "Last reviewed".
- **Title in `seo.rs`:** keep "Agon Trade vs 3Commas"; change the description to mention v1's shutdown and v2. Hub (`compare_hub_seo`): no change.

### Draft: WunderTrading page addition (AG-022)

Add to the `wundertrading` entry's `strength`, at the end:

> "Since September 2026 it also runs the platform behind 3Commas v2, which 3Commas built 'in partnership with WunderTrading'."

Source: the same help article.

### Draft: replacing "12 exchange adapters" (AG-023)

`seo_landing.rs:1481`: replace with

> `const OUR_VENUES: &str = "Spot and USDT-M perpetual connections through your own trade-only API keys";`

This states no count. When R-12 settles the count from the code, the number can return. Verify after the build that no other page renders "12 exchange" (`grep -rn "12 exchange" frontend/src`).

### How it ships

- **Changes needed:** AG-022 (3Commas and WunderTrading entries, plus the `checked_on`/`source` field) and AG-023 (`OUR_VENUES`).
- **Edits go in two places:** the `AgonTrade_Frontend` `main` branch **and** the local working tree, because production builds from the working tree (AG-001).
- **Checks:** `frontend/tests/routes.rs` lists the `3commas` slug; the slug stays, so routes are unaffected; the SSG still prerenders the page. Check with the WASM build plus SSG plus the `seo::` tests.
- **Then you deploy:** `publish_images.sh` and Dokploy.

### Implementation (2026-11-11, owner: "Implement")

- **Commit `b499768` on `main`, pushed** (from a worktree off `origin/main`). The local folder was fast-forwarded; the owner's 17 uncommitted files were untouched.
- **What changed** (`frontend/src/pages/seo_landing.rs`):
  - the `3commas` entry, as drafted;
  - the WunderTrading note;
  - `OUR_VENUES` now reads "Spot and USDT-M perpetual connections through your own trade-only API keys";
  - new `reviewed` and `source` fields on `Competitor`. 3Commas shows "November 2026" and links the help article; the other five keep "August 2026" and their home page; the hub note now says each page shows its own date.
- **Correction to AG-023:** the pages already showed a single "Comparison reviewed August 2026" note linking the rival's home page. The gap was that one date covered all six, and none of them linked the actual source checked.
- **Checks:**
  - worktree: WASM `cargo check` ✓, SSG `cargo check` ✓, `cargo test --lib … seo` 11/11, `--test routes` 2/2;
  - the local working tree, with the owner's changes: WASM ✓, SSG ✓;
  - no "12 exchange" left in `frontend/src`.
- **Not done:** deploy. The owner runs `scripts/publish_images.sh`, updates the image tags and deploys in Dokploy. Then I re-check `/en-us/compare/3commas/` live.

## Step 7: Content formats modelled on ranking pages (2026-11-11, owner instruction)

**Owner instruction:** articles should be "How to", "Best ways to", "Top 10" and similar, copying the *structure and writing style* of pages that rank well. For AgonTrade: **restructure the existing articles** too.

Course refs: §2.6–2.8, §3.1 (listicles with genuine selection criteria, how-tos with tested examples, original research), §3.2, §3.3.

**Method:**
- 3 web searches: "best crypto trading bots 2026", "how to backtest a crypto trading strategy", "melhores robôs de trading de criptomoedas".
- 10 top results fetched once each and measured with the same extractor; 7 were readable.
- The blog was measured from the live API (`/api/blog/posts`, 102 posts), the repo (`marketing/blog-posts/`, plus `pt-br/` and `es/`) and the live URLs.

**Limit:** the search tool is US-based, not Google Brazil; "ranking" means returned at the top for the query. No search-volume data.

### What the ranking pages do (measured)

| Page | Words | Title pattern | Structure |
|---|---|---|---|
| Coin Bureau, "How to Backtest a Crypto Strategy in 2026: Tools, Data, Fees and Real Examples" | **7,421** | How to + year + what's covered | **"Quick Answer" H2 first**, then "Step 1 … Step 5" H2s, "How to read the results", "Examples", "Biggest mistakes"; 11 tables, 8 numbered lists, FAQPage, author, updated date, TOC |
| Koinly, "10 Best Crypto Trading Bots November 2026 \| Expert Review" | 2,585 | number + best + **month and year** | "How to pick the best bot" (criteria), a comparison table, FAQ, author, updated date |
| CoinLedger, "The 10 Best Crypto Trading Bots in 2026 (Reviewed)" | 2,723 | number + best + year | per-bot sections, "limitations of bots", features to look for, FAQ |
| Guru99 (pt), "8 melhores bots de negociação de criptografia (2026)" | 9,127 | number + melhores + year | **"Como escolhemos…" (method)**, 10 tables, setup how-to, FAQ, verdict |
| Cryptonews BR, "Robôs de Criptomoedas: Qual o Melhor Para Trading em 2026?" | 4,879 | question + year | "9 Melhores Robôs…" list, then 6 question H2s ("São legítimos?", "É lucrativa?"), TOC |
| Coinbase (pt), "Como fazer o backtest de uma estratégia…?" | 663 | How-to question | short; ranks on brand authority |

**Common to the ranking pages:**
- a direct answer first;
- numbered steps or numbered picks;
- a stated selection method for any "best" list;
- comparison tables;
- an FAQ;
- a visible author and updated date.

Most are 2,500–9,000 words. The course finds no fixed word-count effect (§3.1), but these queries are answered at that depth.

### AG-026: 90 of 102 articles, and every Portuguese and Spanish article, are not published

- **Severity:** High
- **Verified:**
  - The blog API returns **102** published posts, but only **12** have a working URL: the 12 English posts in the sitemap (`/en-us/blog/…`). Sampled: `trading-model-risk` and `walk-forward-optimization-explained` return **404** in en-us, pt-br and es; `funding-rates-explained` is 200 in en-us and 404 in pt-br and es.
  - **Why only 12:** `bin/ssg.rs:252` prerenders `get_blog_posts()`, which falls back to the **12 posts bundled in `blog.rs`** when `BLOG_API_URL` is unset at build time (`blog.rs:954-961`). The production build evidently doesn't set it.
  - **Why English only:** `bin/ssg.rs:399-401` renders posts only in English, "Research articles are currently written in English". But the repo holds **100 pt-BR and 98 es** versions, of **953–1,284 words** each (median 1,076 / 1,119), with about 7 H2s each. That is **4–6× longer than the English originals** (108–281 words).
- **Impact:** for a LatAm-first business, the Portuguese and Spanish research is written but invisible, and 90 English topics exist only in the database.
- **Quality caveat:**
  - The translations read as machine-generated. Example H2: "Colocando em prática a otimização Walk Forward explicada", a literal rendering of the English title.
  - They were not fact-checked here, and need a human review before publishing.
- **Recommended action:** decide the publication path (both are code changes; approval needed):
  - (a) set `BLOG_API_URL` in the image build so all DB posts prerender; and
  - (b) remove the English-only guard for posts that have a reviewed translation, with hreflang between the versions.

### AG-027: The 12 live articles are too thin and not in the formats that rank

- **Severity:** High (the owner's instruction)
- **Verified:**
  - The 12 live posts are **174–281 words** each, with 1–3 H2s and rarely a list.
  - Titles are mostly "X Explained" or "Why X …"; only 2 of 102 start "How to", and **none** is numbered or a "best" list.
  - The ranking pages for the same topics run 2,500–9,000 words, with steps, tables and FAQs.
- **Recommended action:** restructure in place, keeping every slug and URL. One article per format, following the rules below. Plan follows.

### Proposed rules for AgonTrade articles

**Formats:**
1. **How-to:** "How to [task]: step by step ([year])". A "Quick answer" section first, then "Step 1 … Step N". After the steps: "How to read the result", "Common mistakes" and an FAQ.
2. **Numbered list:** "[N] ways to …", "[N] signs your backtest is overfit", "[N] risk rules …". One numbered H2 per item, all items with the same shape. N is the real count.
3. **"Best" list:** "Best [tools/methods] for [job] ([year])". It must open with a **"How we chose"** section stating the criteria. If it names platforms, including AgonTrade, a disclosure line comes first: "We make Agon Trade, one of the platforms below". Rows hold only verifiable facts, with a check date, the same rule as `/compare/`. No performance or return figures for anyone.
4. **Original research:** keep the format the 3.5-million-backtests post uses. Add a numbered "Key findings" list, a method table (sample, period, test), "Limitations" and an FAQ. Results always carry the "past, hypothetical" label.
5. **"X vs Y":** "[A] vs [B]: which matters more?", with a side-by-side table.

**Every article:**
- quick answer first;
- question-style H2s where natural;
- at least one table;
- an FAQ with FAQPage markup;
- author and updated date;
- a table of contents above about 1,500 words.

**Never:**
- copy another site's text, tables or rankings; model the structure only;
- red-flag language ("passive income", "guaranteed", "% monthly", "for beginners");
- profit claims, or untested "best strategy" picks.

### Restructure plan for the 12 live articles (slugs unchanged)

The proposed titles are drafts. Any number in a title must match the finished content.

| Slug | Now | Proposed format and title |
|---|---|---|
| `3-5-million-crypto-backtests` | 281 w, research | Research: "What 3.5 Million Crypto Backtests Showed: Key Findings, Method and Limits" |
| `locked-holdout-backtesting` | 256 w | How-to: "How to Use a Locked Holdout in Backtesting (Step by Step)" |
| `deflated-sharpe-ratio` | 213 w | How-to: "How to Calculate the Deflated Sharpe Ratio, and When a Great Backtest Means Nothing" |
| `why-crypto-indicators-fail` | 231 w | Question + list: "Do Crypto Trading Indicators Work? What Testing RSI, MACD and Bollinger Bands Showed" |
| `overfitting-algorithmic-trading` | 241 w | Numbered list: "N Signs Your Trading Strategy Is Overfit (and How to Test for Each)" |
| `funding-rates-explained` | 245 w | How-to: "Crypto Funding Rates Explained: How They Work and How to Read Them" |
| `order-flow-imbalance-explained` | 231 w | How-to: "How to Read Order Flow Imbalance in Crypto Markets" |
| `risk-management-beats-prediction` | 204 w | Numbered list: "N Crypto Risk Management Rules That Matter More Than Prediction" |
| `drawdown-more-important-than-win-rate` | 218 w | X vs Y: "Drawdown vs Win Rate: Which Matters More? (With a Recovery Table)" |
| `crypto-market-regimes` | 221 w | How-to: "How to Identify Crypto Market Regimes, and Why They Matter More Than Entry Signals" |
| `grid-bots-bear-market-tool` | 229 w | Question: "When Do Grid Bots Work? Market Conditions for Grid Trading" |
| `trend-following-crash-insurance` | 203 w | Question: "Does Trend Following Work in Crypto? What It Protects Against and What It Costs" |

**Order of work:**
1. Restructure the 12 English posts, using each pt-BR version as a starting outline where it helps.
2. Fact-check every research figure against the verified facts.
3. Write the pt-BR and es versions of the same 12 from the restructured English (not the machine translations).
4. Fix publication (AG-026).
5. The other 90 posts follow in batches, prioritised by business fit: arbitrage and funding first, for the terminal's buyers.

**New "best" and "top" articles worth adding** (formats 2–3):
- "Best ways to backtest a crypto strategy (2026)"
- "N best tools for crypto funding-rate arbitrage (2026)", using the arbitrage set confirmed on 2026-11-11, with "How we chose" and a disclosure
- "Melhores formas de fazer arbitragem P2P de USDT em reais"

A "Top 10 best crypto trading bots" list naming rivals is possible under rule 3, but AgonTrade ranking its own competitors is a credibility risk. If done, it must have published criteria and no AgonTrade-first ordering by default. Owner decision.

### Questions for the owner (step 7)

- **E.** Approve the article rules and the 12-article plan? Then I restructure them, the content work, in batches of 3–4 for your review before anything is published.
- **F.** Publication (AG-026): set `BLOG_API_URL` in the build, and publish pt-BR/es once reviewed? (Code and build change.)
- **G.** Do you want a "best crypto trading bots" list naming rivals, or only method and tool lists?

## Step 8: Six-gap analysis (2026-11-11, owner instruction "TASK 4")

Course refs: §2.4, §2.5, §2.3.

**Evidence base:**
- **New today:**
  - aeo-monitor `get_visibility_report`: **0 responses**, and the profile has **0 prompts** (no cohort imported yet);
  - Search Console is not configured in aeo-monitor;
  - live `/en-us/` and `/pt-br/` home pages re-read;
  - `/compare/3commas/` re-read (`b499768` not yet deployed);
  - 1 web search for "Agon Trade" / "AgonTrade";
  - live sitemap topic check.
- **Carried from earlier steps:** findings AG-001…AG-027.

**Labels:** Verified, Hypothesis or Missing data, as in the other projects.

### 1. Visibility gap

| | |
|---|---|
| **Verified** | **Nothing to measure yet:** 0 prompts and 0 responses. 9 competitors configured (6 bot platforms, QuantPilot, p2p.army, Sharpe). AI crawlers allowed. The **brand name collides**: a search for "Agon Trade" OR "AgonTrade" returned **no page about AgonTrade**. It returned the **AGON Agent token** (Coinbase, Investing.com, CoinPaprika, MEXC articles) and an "Agonx402" Solana token. |
| **Supporting evidence (indirect)** | The "best crypto trading bots" listicles returned for English and Portuguese queries (Koinly, CoinLedger, Guru99 pt, Cryptonews BR) list Cryptohopper, Pionex, 3Commas, Coinrule and Bitsgap; none lists AgonTrade (step 7). |
| **Hypotheses** | (H1) Engines name the listicle platforms, not AgonTrade, for bot prompts. (H2) Brand prompts ("what is Agon Trade?") get answered about the AGON token. |
| **Missing data** | A trilingual prompt cohort (AG-005, still to draft), a costed baseline, GSC. |
| **Status** | **Unmeasured.** The name collision is a verified risk to visibility, not yet a measured gap. |

### 2. Narrative gap

| | |
|---|---|
| **Verified** | **Fixed live:** title and meta now state the approved category ("Crypto trading bots and arbitrage terminal, tested before they trade", en-us and pt-br). **Still inaccurate live:** `/compare/3commas/` describes 3Commas v1 and states "12 exchange adapters". Fixed in `b499768`, **not deployed** (0 occurrences of "November 2026" live). **Partial:** the live H1 reads "Funding and spreads across the exchanges we connect. Net." That covers the arbitrage half only and gives a vague scope (AG-018, AG-020). **Brand spelling:** "Agon" (home title), "Agon Trade" (comparison titles), "AgonTrade" (profile, sitemap host). That compounds the token collision (AG-004). |
| **Hypothesis** | Engines describe AgonTrade as an arbitrage or funding terminal only, or confuse it with the AGON token. |
| **Missing data** | Brand prompts in the baseline. |
| **Status** | **Actual gap, partly fixed:** the deploy closes the comparison part; the H1 and the spelling remain. |

### 3. Topic gap

| | |
|---|---|
| **Verified** | **Live topics:** 12 English research posts (backtesting, overfitting, funding, regimes, grid, trend), `/compare/*`, tools, the arbitrage terminal pages. **Absent from what is live:** (a) **P2P USDT arbitrage in BRL/ARS**, a verified product feature and the most LatAm-specific one, with no article (the sitemap's only arbitrage-related article is `funding-rates-explained`); (b) **DEX bots**, a verified category half, with no live article (`dex-vs-cex-trading` returns 404); (c) **any Portuguese or Spanish article**, though the business is LatAm-first and about 100 translations sit unpublished (AG-026). |
| **Hypothesis** | Engines don't associate AgonTrade with P2P arbitrage in reais or pesos, or with DEX automation. |
| **Missing data** | Prompts on those topics; GSC. |
| **Status** | **Actual gap on the site** (verified absences); the AI effect is unmeasured. |

### 4. Format gap

| | |
|---|---|
| **Verified** (step 7) | **Strengths, formats the niche cites:** original research (3.5 million backtests), comparison pages (6), interactive free tools. **Gaps:** live articles are 174–281 words; no how-to, numbered or "best" formats; no FAQ or tables in posts. The ranking pages run 2,500–9,000 words, with steps, tables, FAQs, author and date (AG-027). |
| **Status** | **Actual gap** (measured). Plan drafted (Questions E–G). |

### 5. Web-mentions gap

| | |
|---|---|
| **Verified** | No independent mention of AgonTrade found (1 search); the name space is occupied by the AGON token. Competitors appear across independent listicles and reviews in English and Portuguese (step 7). No review-platform presence (none found). |
| **Missing data** | Backlink and mention data; the baseline's cited domains. |
| **Status** | **Likely actual gap**, compounded by the name collision. |

### 6. Demand gap

| | |
|---|---|
| **Verified** | No demand data (no GSC in aeo-monitor; GA4/GTM exist but no access; topic 9 not audited). Indirect signs: many publishers maintain Portuguese "melhores robôs de trading de criptomoedas" pages (Cryptonews BR, Guru99 pt, Bitsgap pt, Plisio pt, KuCoin pt), and AgonTrade has no Portuguese article. |
| **Hypothesis** | (H3) Portuguese and Spanish bot and arbitrage queries have demand AgonTrade doesn't address. |
| **Missing data** | GSC queries; Keyword Planner volumes for BR, AR and other ES markets; GA4 acquisition. |
| **Status** | **Hypothesis.** |

### Prioritisation (Priority = I × C / E, 1–5)

| # | Gap | Type | Action | Ref | I | C | E | P |
|---|---|---|---|---|---|---|---|---|
| 1 | Narrative | FIX (ops) | Deploy `b499768` (`publish_images.sh` + Dokploy) | R-24, R-25 | 4 | 5 | 1 | **20** |
| 2 | Topic, demand | FIX | Publish the existing posts: set `BLOG_API_URL` at build; publish pt-BR/es after review | AG-026, Q. F | 4 | 4 | 2 | **8** |
| 3 | Visibility, demand | MEASURE | Draft the trilingual prompt cohort (incl. brand-vs-token prompts); connect GSC; costed baseline | R-03 | 4 | 5 | 2 | **10** |
| 4 | Format | BUILD | Restructure the 12 live posts (how-to, numbered, research formats) | AG-027, Q. E | 4 | 4 | 3 | 5.3 |
| 5 | Topic | BUILD | P2P arbitrage article in pt-BR/es (how-to format, verified mechanics only) | AG-024 | 4 | 3 | 2 | 6.0 |
| 6 | Narrative | FIX | One brand spelling everywhere, plus `alternateName`; an H1 covering bots plus arbitrage | AG-004, AG-018 | 3 | 4 | 1 | **12** |
| 7 | Web mentions | INFLUENCE | Research where the listicles get their picks; any outreach only with approved text | new | 3 | 2 | 3 | 2.0 |

### Questions for the owner (step 8)

- **M.** Which spelling is the brand, "Agon", "Agon Trade" or "AgonTrade"? It decides how to separate it from the AGON token.
- **N.** Search Console access for `agontrade.io`, and GA4 read access?
- **O.** May I draft the trilingual prompt cohort and a costed baseline plan (no spend)?

### Owner answers to the step-8 questions (2026-11-11)

- **M. Brand: "Agon".** aeo-monitor updated: brand "Agon", aliases "Agon Trade", "AgonTrade" and "agontrade.io". New verified fact: unrelated to the AGON / AGON Agent tokens. Red flags added: "AGON token", "AGON Agent".
  - **Risk:** the bare name "Agon" collides with the token even more than "AgonTrade" did.
  - Wherever the brand appears alone, pair it with the category and the domain (as the title already does: "Agon | Crypto trading bots and arbitrage terminal…").
  - Organization JSON-LD: `name: "Agon"`, `alternateName: ["Agon Trade", "AgonTrade"]`, `url: https://agontrade.io/`.
  - **Remaining spellings to change** (code, needs "implement"): comparison titles "Agon Trade vs …" (`seo.rs:606`, `seo_landing.rs`), hub title "AgonTrade vs Cryptohopper…" (`seo.rs:617`), "AgonTrade" in page copy and FAQs (`seo_landing.rs`).
- **N. Search Console:** "I don't know how to do that." Instructions given in the session.
- **O. Prompt cohort and plan:** yes. Imported `lat-v1`: **14 prompts**, 5 pt-BR, 4 es, 5 en, including 3 brand prompts that name the domain to separate Agon from the token. Cost plan: **0 executable calls** (no provider keys). With keys: **14 × 3 × 3 = 126 calls**. No price stated; a pilot is suggested.

## Step 9: Keyword and search-intent research (2026-11-11, owner instruction "TASK 5")

Course refs: §2.6, §2.7, §2.8, §2.10.

### Data used, and what wasn't available

- **Real query evidence:** Google Autocomplete localised per market: pt-BR/BR (13 seeds), es/AR (10), en/US (13). 36 requests, 1 every 1.2 s, raw output in `aeo-audit/evidence/autocomplete-br-ar-us-2026-11-11.jsonl`. Autocomplete shows a phrasing **exists**: **no volume, CPC or difficulty**.
- **Difficulty evidence:** who the search tool returned for "como fazer arbitragem p2p binance", "funding rate arbitrage scanner", and the step-7 bot and backtest queries. Qualitative only. US-based tool, not Google BR/AR.
- **Not available:** Search Console, GA4, Keyword Planner, paid tools. No volume, CPC or difficulty figure appears in this step.

### Seeds and modifiers (from the verified product: CEX/DEX bots, arbitrage terminal with funding, spreads and P2P USDT in BRL/ARS, testing pipeline)

- **pt-BR seeds:** robô de trading (cripto, para Binance), arbitragem (cripto, P2P, USDT), funding rate, backtest, walk forward, grid bot.
- **es seeds:** bot de trading (cripto), arbitraje (cripto, P2P, USDT), funding rate, backtesting, grid bot.
- **en seeds:** crypto trading bot, crypto arbitrage (scanner), funding rate arbitrage, P2P arbitrage, backtest, walk forward, Monte Carlo, "[competitor] alternative", brand.
- **Modifiers seen:**
  - **Country:** "argentina" in es.
  - **Exchange:** Binance, Bybit.
  - **Decision words:**
    - pt: "melhor", "vale a pena", "funciona";
    - es: "mejor";
    - en: "that work", "worth it", "alternative".
  - **Tool words:** "scanner", "calculator", "strategy", "software", "bot", "como fazer" / "como hacer".

### Keyword matrix

The full matrix is `aeo-audit/keyword-matrix.csv` (16 clusters). Summary:

| Cluster | Example (exact suggestion) | Market | Intent | B | D (observed) | Target | Action |
|---|---|---|---|---|---|---|---|
| P2P arbitrage | "arbitragem p2p binance", "como fazer arbitragem p2p" | BR | info / commercial | **High** | medium-high: KuCoin pt, Binance blog, Cryptohopper news | `/pt-br/arbitrage-terminal` + **new pt-BR how-to** | BUILD |
| P2P arbitrage | "arbitraje p2p argentina", "arbitraje usdt argentina" | AR | info / commercial | **High** | not measured | `/es/arbitrage-terminal` + **new es how-to** | BUILD |
| Funding arbitrage | "funding rate arbitrage scanner", "… calculator", "… strategy" | en (also in BR/AR lists) | commercial | High | **High:** Sharpe, p2p.army, Otomato, Apify actors | terminal + how-to | BUILD |
| Alternatives | "3commas alternative", "is 3commas worth it", "cryptohopper alternative" | US | commercial | **High:** 3Commas v1 shut down | not measured | `/compare/3commas/` (`b499768`, undeployed) | FIX (deploy) |
| Bots | "mejor bot de trading", "melhor robôs de trading", "robo binance funciona" | AR / BR | commercial | High | **High:** Cryptonews BR, Guru99, Bitsgap pt, KuCoin pt, Koinly | pt/es home + new article | BUILD (Q. G) |
| Validation | "walk forward optimization", "walk forward validation", "monte carlo backtesting" | US / BR | informational | **High** (the differentiator) | not measured | the posts exist but **return 404** (AG-026) | FIX (publish + restructure) |
| Backtest | "how to backtest a trading strategy for free", "backtesting que es", "backtest gratuito" | US / AR / BR | informational | Medium-high | **High:** Coin Bureau, Coinbase | `/backtest` + posts | FIX + BUILD |
| Funding (learn) | "funding rate negativo", "funding rate binance" | BR / AR | informational | Medium | Coinglass appears in the suggestions | pt/es versions of `funding-rates-explained` (unpublished) | FIX (publish) |
| Brand | "agon" → agonal, agony, agonist; "agon trading" → "agon trading wll", "agon egypt for trading and industry" | US | navigational | — | **very high collision** | home, Organization `alternateName` | FIX |
| Excluded | "robô de trading xp / rico / clear" (B3 broker robots), "como fazer backtest no profit", "best crypto trading bot for beginners" | — | — | none | — | — | exclude |

### AG-028: "Agon" competes with dictionary words and other companies called "Agon Trading"

- **Severity:** Medium (brand decision already made by the owner; this is the evidence to manage it)
- **Verified:** Autocomplete for "agon" returns only dictionary terms (agonal breathing, agony, agonist). "agon trading" returns **"agon trading wll"** and **"agon egypt for trading and industry"**, which are other businesses. Step 8 found the AGON Agent token.
- **Impact:** a bare "Agon" query will almost never mean this product, so discovery depends on category queries plus a consistent "Agon + category + agontrade.io" pattern.
- **Recommended action:**
  - Never use "Agon" alone in titles, meta or the Organization description. Keep the "Agon | Crypto trading bots and arbitrage terminal" pattern.
  - JSON-LD `alternateName`: "Agon Trade", "AgonTrade".
  - Brand prompts in the cohort already include the domain (`lat-v1-12…14`).

### What the research supports, in order (Priority = I × C / E)

| # | Opportunity | Type | I | C | E | P |
|---|---|---|---|---|---|---|
| 1 | Deploy `b499768` for "3commas alternative" intent | FIX (ops) | 4 | 5 | 1 | 20 |
| 2 | Publish the existing validation, funding and backtest posts and their pt/es versions (AG-026); targets "walk forward", "monte carlo backtesting", "funding rate negativo", "backtesting que es" | FIX | 4 | 4 | 2 | 8 |
| 3 | pt-BR "como fazer arbitragem P2P de USDT" and es "arbitraje P2P de USDT en Argentina" how-tos, verified mechanics only | BUILD | 5 | 3 | 2 | 7.5 |
| 4 | "Funding rate arbitrage: how to read net funding" how-to (en, then pt/es); a calculator later if wanted | BUILD | 4 | 3 | 2 | 6 |
| 5 | "Is a crypto bot worth it? What testing shows" (pt "vale a pena / funciona", es "mejor bot"), research-led, no profit claims | BUILD | 4 | 3 | 3 | 4 |

### Questions for the owner (step 9)

- **U.** Does Agon run Google Ads? If yes, Keyword Planner gives free volumes for BR and AR. If not, should a free Ads account be created just to use it?
- **V.** Is Argentina the Spanish market to prioritise? The suggestions also show Venezuela and Colombia for P2P arbitrage, but only BRL and ARS routes are verified.

### Owner answers to the step-9 questions (2026-11-11)

- **U. Keyword data:** create a **free Google Ads account** just to use Keyword Planner. The owner does it (`~/Code/aeo-monitor/SETUP-TODO.md` part E); the auditor can't create accounts. Without active spend, Keyword Planner may show volumes as **ranges**; report them as ranges.
- **V. Spanish market: all of Latin America, not only Argentina** (matches the verified fact "the Spanish version targets all of South America").
  - Spanish content is written for LatAm in general.
  - **Constraint:** only **BRL and ARS** P2P routes are verified. Spanish P2P content may explain P2P arbitrage generally, but must say the terminal's local-currency routes are BRL and ARS. It must not imply COP, VES, MXN or other routes.
  - The Venezuela and Colombia P2P suggestions ("arbitraje p2p venezuela", "arbitraje p2p colombia") have real search interest, but they are a **product question** (new fiat routes?), not a content one.
  - Matrix updated; prompt `lat-v1-06` already asks about "Latinoamérica".

## Implementation of steps 7 and 9 (2026-11-11, owner: "apply it in the best way possible, and merge to main")

### Correction to AG-026 (important)

The pt-BR and es files are **not** good translations waiting to be published:
- all 100 pt-BR and 98 es files contain the templated `<!-- expanded-2026-08 -->` block;
- that block was **deliberately removed** from the English posts on 2026-11-04 (`marketing/blog-posts-cleanup-2026-11-04.sql`: "identical across posts … generated from the slug");
- their real content is about 200–300 words, as thin as the English, and their extra length is that filler.

**They must not be published as they are.** Portuguese and Spanish versions should be written from the restructured English articles.

### What was done

- **4 articles restructured** in `marketing/blog-posts/`:
  - `funding-rates-explained` (how-to, normalisation table, funding-arbitrage costs);
  - `overfitting-algorithmic-trading` ("7 Signs…", exactly 7, plus a test table);
  - `walk-forward-optimization-explained` (7 steps, rolling vs anchored table);
  - `monte-carlo-backtesting` (methods table, 5 steps).
- **In every article:** the answer first, an FAQ, Agon's research figures kept verbatim and labelled past and hypothetical, and nothing from the red-flag list.
- **Backup:** `marketing/blog-posts.backup-2026-11-11.tar.gz`.
- **Not in git:** `marketing/` has no working git (AG-001). The edits live in the working folder that production builds from.
- **Database:** `marketing/blog-posts-restructure-2026-11-11.sql` updates the 4 rows (title, excerpt, content), with a preview, inside a transaction. **The owner runs it**: in the browser the app replaces each post with its database row, so until it runs readers keep the old text.
- **Frontend repo, `main`:**
  - `walk-forward-optimization-explained` and `monte-carlo-backtesting` were added to the prerendered list (`blog.rs`), so they stop returning 404 and enter the sitemap;
  - new titles and excerpts went into the fallback and the backend seed (the old funding excerpt said "beginner-friendly", a red flag);
  - the one "Agon Trade" literal became the `AgonTrade` token, so the build renders "Agon";
  - Organization JSON-LD gained `alternateName: ["Agon Trade"]`. "AgonTrade" itself is left out because `publish_images.sh` refuses an Agon build containing that word.
- **Not done (next batches):** the other 8 live posts, and pt-BR/es versions. An FAQPage in the blog JSON-LD needs the FAQ in structured post data; today it is HTML only.


## Step 10: AI prompt research and visibility baseline (2026-11-11, owner instruction "TASK 6")

Course refs: §2.3 (AI baseline fields), §2.10 (prompt clusters), §4.5 (repeated testing), §5.5 (Templates A and B).

**Result:** a reproducible study, **ready to run and not run.** aeo-monitor has no provider API keys (`SETUP-TODO.md`, part A), and the course rules require the owner's approval of a costed plan first. **No observation is reported or invented**: `get_visibility_report` returns 0 stored responses.

**Deliverables (this folder):**
- `ai-visibility-study.md`: the protocol. It covers metrics, clusters, platforms, models and search mode, location, repetitions, the manual sample, recording, review and schedule.
- `ai-prompt-inventory.csv`: 23 prompts (course Template A), cohort as listed.
- `ai-observation-log-manual.csv`: blank log for the consumer-app checks (Template B, plus columns for location, login state and screenshot).

**Brand mentions and website citations are tracked separately:** mention rate and owned-citation rate, a 4-cell table (mentioned and cited / mentioned only / cited only / neither), plus cited domains and competitor citations.

### Evidence gathered for the design (verified 2026-11-11)

- **The tool records everything the course's AI baseline asks for:** platform, model actually answering, search flag, date, country, prompt, cluster, stage, brand and competitor mentions with context, canonicalised citations marked owned or not, red-flag hits, the raw response, and human-review fields (`src/core/prompts.mjs`, `src/lib/extract.mjs`).
- **Search mode per platform:** OpenAI Responses API with `web_search`; Perplexity `sonar` (always searches); Anthropic with web search, at most 5 searches. Gemini grounding sends **no** location.
- **Location defect, fixed in aeo-monitor:** every prompt used to be asked with the business country, ignoring each prompt's `region`. Now each prompt is asked from its own region (`promptCountry`), and the country sent is stored. Tests: 27/27. This mattered for Agon, whose Spanish and English prompts were being asked "from Brazil".
- **Name collisions in automatic detection,** tested: **High:** the detector counts "AGON Agent token" as Agon; every brand hit is reviewed by a person.
- **Prompt coverage** was uneven across stages; prompts were added so the main clusters cover awareness, comparison and selection. Synthetic, from step-9 Autocomplete phrasings. Now 23 prompts.

### AG-029: No AI-visibility baseline exists yet

- **Severity:** High (measurement)
- **Verified:** 0 stored AI responses; 0 executable calls (no provider keys).
- **Impact:** visibility and demand stay hypotheses (step 8). No change made since the audit began can be shown to have moved AI answers, and nothing can be compared later without a pre-deploy baseline.
- **Recommended action:**
  1. Create the 3 provider keys with spend limits (`SETUP-TODO.md` A).
  2. Pilot: 1 platform × 1 repetition × 23 prompts = 23 calls, to read the real cost per call.
  3. Owner approves the full baseline: 23 × 3 × 3 = **207 calls**.
  4. Review, then report.
  5. Repeat monthly with the same cohort.
- **Competitors in the study:** 9 (bot platforms and arbitrage tools).

### Questions for the owner (step 10)

- Once the keys exist, approve the **pilot** (23 calls on one platform)? Which platform first: Perplexity, OpenAI or Anthropic?
- Who does the 10 manual consumer-app checks per baseline, and from where?
- Spanish prompts are asked from Argentina (`AR`). If other Latin American countries matter for the baseline (owner: "Latam, not only Argentina"), say which. Each country added multiplies the Spanish calls.

### Owner answers to the step-10 questions (2026-11-11)

- **Pilot:** approved; the auditor picks the platform: Perplexity, 1 repetition, 47 calls, once the keys exist. The full baseline (423 calls) waits for approval after the pilot.
- **Manual checks:** nobody assigned. The baseline is API-only; manual checks are optional.
- **Spanish markets:** "most of Latin America". The 4 general Spanish prompts were copied to MX, CO, CL, PE, VE and EC (24 prompts; 47 in total; ids ending in the country code, same text and cohort). The P2P arbitrage prompts stay AR-only, because only BRL and ARS routes are verified.

## Step 11: Content inventory and quality (2026-11-15, owner instruction "TASK 7")

**Method:**
- Live sitemap: 730 URLs.
- Paced, read-only GETs of **104 pages**: every page outside the programmatic templates, plus random samples of `/trade/*` (20 of 618) and `/trade-on/*` (8 of 36).
- Same metrics as the other projects. Page-level table: `aeo-audit/content-inventory.csv`.
- **Live state:** `b499768`, `217b9d7` and `ee7fd32` are **not deployed**. Walk-forward still returns 404, and the old comparison text is live. The verdicts below are for what is live.
- **No changes made.**

| Type | URLs | Median words | Overlap | Verdict |
|---|---|---|---|---|
| Home (3 locales) | 3 | 1,854 | 0.03 | keep: answer-first, FAQ, category line |
| `/trade/{asset}/{venue}` | 618 | 649 | **0.66** (up to 0.80) | templated (AG-017) |
| `/trade-on/{exchange}` | 36 | 679 | 0.57 | templated |
| `/compare/*` | 7 | 615 | 0.46 | **inaccurate live:** "12 exchange adapters" on 6; 3Commas v1 (fixed in `main`) |
| Blog posts (EN) | 12 | **342** | 0.15 | thin; 4 restructured but undeployed; "beginner-friendly" excerpt live (DB) |
| Tools (3 locales) | 15 | 229 | 0.23 | **9 thin** (under 300 words of explanation on a tool page) |
| `/arbitrage-terminal` | 3 | 873 | 0 | keep. The FAQ question "Is crypto arbitrage risk-free? No." uses a red-flag term even though it negates it |
| `/bot-json-guide`, `/broker-api-guide` | 3 + 3 | 2,689 / 335 | — | keep: real documentation |
| `/news` | 3 | **9** | 1.00 | **empty page in the sitemap** |
| `/support`, `/affiliate`, `/trading-presets` | 3 each | 159–290 | — | thin |

### AG-030: Empty and thin pages are in the sitemap

- **Severity:** Medium
- **Verified:** `/news` renders 9 words in every locale. 9 of 15 tool pages, plus `/affiliate` (159), `/support` (246) and `/trading-presets` (290), are under 300 words.
- **Impact:** thin pages in the sitemap dilute site quality, and the tools are commercial pages ("free crypto position size calculator") that need an explanation, an example and an FAQ to be cited.
- **Recommended:** drop `/news` from the sitemap until it has items. Each tool gets an answer-first explanation, a worked example and an FAQ (format rules, step 7).

### AG-031: The live research content is thin, and what fixes it is not deployed

- **Severity:** High
- **Verified:** 12 live posts at a median of 342 words. The restructured four (with takeaways, tables and FAQ, about 520–800 words) and the publication of walk-forward and Monte Carlo are in `main` and in `marketing/`, but not deployed. The database SQL has not been run.
- **Impact:** what engines read today is the thin version; the differentiator topics (walk-forward, Monte Carlo) are 404s.
- **Recommended (owner):**
  1. run `marketing/blog-posts-restructure-2026-11-11.sql`;
  2. run `publish_images.sh` and Dokploy.

  Then restructure the next 8 posts.

**Missing content:** P2P USDT arbitrage in BRL/ARS (pt/es), DEX bots, every Portuguese and Spanish article, and a "3Commas alternative" landing (step 9).

**Questions:** may `/news` leave the sitemap until it has content? Which tool pages matter most commercially, so they get explanations first?

## Step 12: BLUF and atomic content (2026-11-15, owner instruction "TASK 8")

**Deliverable:** `aeo-audit/bluf-atomic-review.md` (live quotes, weaknesses, improved versions; **no files changed**).

- **Model page:** `/arbitrage-terminal/`, which names the product in every section opener, defines "net" and lists the seven exchanges.
- **Weakest:** the home page. Its H1, "Funding and spreads across the exchanges we connect. Net.", covers only half the category; the real definition sits in the 4th section; headings like "Most ideas die here. That's the point." can't be quoted alone.
- **Tool pages:** slogan H1s ("Size the trade before you take it.") with no category name ("position size calculator").
- **Trade template:** sentences without a subject ("Lista ativos menores…").

### AG-032: The home page and tools don't state what they are in the first sentence

- **Severity:** Medium
- **Recommended:** the rewrites in §1 and §3 of the review. Template rule: every `/trade` and `/trade-on` sentence starts with the venue or asset name. Also replace "Is crypto arbitrage risk-free? No." with "What are the risks of crypto arbitrage?".

### Questions (for the owner's return)

1. Approve the home H1 and opening rewrite?
2. Should the tool H1s use the searched names ("Crypto position size calculator")?

## Step 13: Content freshness and sleeper pages (2026-11-15, owner instruction "TASK 9")

- **No historical performance data** (no Search Console, analytics or backlink data), so **no sleeper page can be identified or claimed.**
- **Measured:** dates and time-bound claims on 104 pages; all 18 external links; sitemap `lastmod`.

| Cause | Evidence |
|---|---|
| **Content deterioration** | the `/compare/*` claims ("reviewed August 2026"; Cryptohopper "around $107.50/mo at time of review"; 3Commas "around $50/mo", for a product shut down on 2026-09-11) |
| **Indexing problems** (not content age) | 90 database posts and every pt/es post return 404 (AG-026); walk-forward and Monte Carlo are 404 until deploy; `/news` is empty (AG-030) |
| **Backlink loss** | unknown (no data) |
| **Changing demand** | the 3Commas v1 shutdown created "3commas alternative" demand (step 9; external event verified, size unknown) |

- **Links:** 16 of 18 are fine. The 2 that return 403 are exchange API-key pages that need a login (MEXC, BloFin), which is expected.
- **Not a staleness risk:** no page states exchange fee figures (checked).
- **Sitemap dates:** `lastmod` is real-only (the 12 posts carry the 2026-08-07 catalogue date).

### Ranked update candidates

| # | Page(s) | Evidence | Value | Meaningful update |
|---|---|---|---|---|
| 1 | `/compare/*` (7) | review date August 2026; rival prices "at time of review" unverified since; 3Commas fixed in `main` but not deployed | **High** (comparison intent) | Deploy; re-check Cryptohopper, Bitsgap, Coinrule, Pionex and WunderTrading against their own pages; set each `reviewed` date and `source` (fields exist since `b499768`) |
| 2 | 12 live posts | thin rather than stale; 4 restructured but undeployed | High | Deploy plus the SQL; next batch of 4 |
| 3 | `/trade-on/{exchange}` (36) | exchange features change (venues add and drop markets); pages are templated | Medium | Re-verify each exchange's listed capabilities against the adapters in code, quarterly |

**Question (for the owner's return):** may the comparison pages be re-reviewed every quarter, with the date shown per page?


## Step 14: Comparison pages, FAQs and original research (2026-11-15, owner instruction "TASK 10")

**Deliverable:** `aeo-audit/content-briefs.md`. Nothing is built.

| # | Brief | Priority |
|---|---|---|
| 1 | Moving from 3Commas v1: rebuild, validate, paper-trade (tutorial) | 12.5 |
| 2 | P2P USDT arbitrage tutorial (pt-BR, es) | 10 |
| 3 | "Robô de trading cripto funciona?" from the existing research (pt-BR, es) | 10 |
| 6 | Publish 4 existing database posts after restructure | 7.5 |
| 4 | Research methodology page | 6, blocked on owner data |
| 5 | "6 checks for a funding-rate scanner" (method list, no rival ranking) | 6 |

**Rejected:** a "Top 10 crypto bots" list (it ranks rivals, with no fair data), and user case studies (no consented data, and results claims are a red-flag area).


## Step 15: Robots.txt and AI crawler policy (2026-11-15, owner instruction "TASK 11")

Course §3.8. **No access control was changed.**

**Method (read-only):**
- live `robots.txt` on the apex and `www`;
- a 15-user-agent matrix on `/en-us/` and a blog post (Chrome, Googlebot, Bingbot, OAI-SearchBot, ChatGPT-User, GPTBot, ClaudeBot, Claude-User, PerplexityBot, Perplexity-User, CCBot, Applebot, meta-externalagent, Bytespider, curl);
- `X-Robots-Tag` and meta robots on 15 URLs;
- source: `frontend/src/bin/ssg.rs:1790` (robots generation), `frontend/robots.txt`, `seo.rs:141` (`robots_for_path`), `backend/src/main.rs` (rate limits), `backend/src/admin_trap.rs`, `docker-compose.dokploy.yml`.

**Limit:** only user-agent strings were tested, not the crawlers' real IP addresses. No server logs.

**Crawler roles:** the same as in Connect Cleaner's step 15:
- Google-Extended is a robots.txt token only and "does not impact a site's inclusion in Google Search";
- OAI-SearchBot (ChatGPT search) and GPTBot (training) are independent;
- ChatGPT-User and Perplexity-User may ignore robots.txt;
- sources are OpenAI, Google, Anthropic and Perplexity's own bot pages, read 2026-11-15.

### Current policy (verified)

| Layer | State |
|---|---|
| `robots.txt` | `User-agent: *`, `Allow: /`, sitemap, plus a comment pointing to `llms.txt`. Generated by `ssg.rs`. **No crawler-specific rules** (owner decision of 2026-11-05: allow everything) |
| UA matrix | **all 15 user agents get 200 and byte-identical pages** on both URLs |
| Meta robots | public pages `index, follow, max-snippet:-1, max-image-preview:large` ✓; private and unlaunched pages (`dashboard`, `copy-trading`, `beginner-guide`) `noindex, follow` ✓ (not blocked in robots, so the `noindex` can be read ✓) |
| `X-Robots-Tag` | only on the `/admin` decoy page (`noindex, nofollow, noarchive`) ✓ |
| Hosts | `http` → 301 to `https`; `/` → 302 to `/en-us/`; `www` serves the same `robots.txt` (the known `www` duplicate, which canonicalises to the apex) |
| WAF / CDN | **none.** DNS points straight at the VPS (`72.62.107.127`), behind Traefik with no Cloudflare headers. Cloudflare appears only as Turnstile, the challenge on the login, register, reset, business-request and copyright forms. That's correct: it doesn't gate content |
| Rate limits | `tower_governor` only on auth, register, affiliate, reseller, newsletter, admin and landing-beacon routes. **Pages, static files and `/api/blog/posts` aren't rate limited**, so crawlers aren't throttled |
| Admin decoy (`admin_trap.rs`) | a flag blocks only the admin API, never the public pages, so a crawler that hits `/admin` loses nothing |

**Accidental restrictions found:** none.

### AG-033: The crawler policy is allow-all, training included; the trade-off is sharper for Agon

- **Severity:** Low. **Status:** verified.
- **Evidence:** the table above.
- **Business impact:**
  - **Search and user crawlers allowed:** required for ChatGPT, Perplexity, Claude and Google to cite the research. Correct.
  - **Training crawlers allowed:** Agon's main asset is its research (3.5 million backtests). In training data, models may repeat the findings without visiting or citing Agon. They may also learn what Agon is, which helps brand answers. Which matters more is a business choice; the owner chose "allow".
- **Recommended action:** keep it, unless the owner now prefers to protect the research. If so, use the named-group draft in Connect Cleaner's CC-037 (training bots `Disallow: /`, search bots untouched), generated in `ssg.rs`. Not applied.

### AG-034: The real admin path is shipped in the public WASM bundle (security note, outside AEO)

- **Severity:** Medium (defence in depth). **Status:** verified.
- **Evidence:**
  - `admin_trap.rs` says the real console "lives behind an unguessable path";
  - that path is listed in `seo.rs` `robots_for_path` `private_segments`;
  - it appears **8 times** in the live `/agontrade_frontend_bg.wasm` (11.5 MB, fetched 2026-11-15).
- **Impact:** the path is not secret to anyone who downloads the app. Protection still rests on the device-bound admin JWT, which is unchanged. The decoy only works against scanners that don't read the bundle.
- **Recommended action:** don't rely on the path being secret. Removing it from `seo.rs` alone won't hide it, because the SPA router also needs it. Options: serve the admin console as a separate bundle, or accept and document that the path is public. Robots.txt must not list it either. **No change made.**

### AG-035: The blog API exposes 102 posts whose HTML pages return 404

- **Severity:** Low. **Status:** verified.
- **Evidence:** `GET /api/blog/posts` returns 200 with 102 posts, all `published: true`, in English, with no `X-Robots-Tag`, and `/api/` isn't blocked in robots. A sampled slug at `/en-us/blog/<slug>/` returns 404 (AG-026, AG-031).
- **Impact:** crawlers can read the posts only as JSON, which isn't a citable page. The real fix is publishing the pages (AG-031).
- **Recommended action:** fix AG-031. Optionally send `X-Robots-Tag: noindex` on `/api/*` JSON. Don't block `/api/` in robots: the SPA loads posts from it, and Googlebot renders the SPA.

### Info: the source `frontend/robots.txt` has a relative `Sitemap: /sitemap.xml`

- The live file is correct because `ssg.rs` overwrites it with an absolute URL.
- If a build ever skipped the SSG step, the stale file would ship with an invalid sitemap line (the spec requires an absolute URL).
- Low priority: make the source file match the generated one.

### Questions (for the owner's return)

1. Keep "allow everything", training included, given that the research is the main asset (AG-033)?
2. AG-034: accept that the admin path is public, or split the admin console into its own bundle?
3. Can ops provide one week of Traefik access logs for a crawler report?

### Step 15 follow-up: owner answers and server check (2026-11-15)

**Owner answers:**
- (1) Training crawlers: **keep allowing them** for all sites. AG-033 closed, no change.
- (2) Logs: I read them myself over SSH on `72.62.107.127`, read-only. **Traefik writes no access log:** `traefik.yml` has no `accessLog` section and `dynamic/access.log.tmp` is empty. So crawler visits to Agon (and Mandra) **can't be measured** today.
- The only partial source is the Agon app's own bootstrap log, which records only visitors that run the WebAssembly. Since the container started (2026-11-10) it holds 430 renders: Googlebot 148, Bingbot 8, other bots 216, browsers 58. AI crawlers don't run JavaScript, so they never appear there; they read the SSG HTML.
- (3) AG-034: the owner says the admin dashboard is not public. Correct: you can't get in without the admin login. The finding is narrower; see the plain explanation below.

**AG-034, in plain terms:**
- The admin dashboard opens at a hidden web address (a path under `agontrade.io`).
- That address is written inside the app file (`agontrade_frontend_bg.wasm`) that every visitor's browser downloads. Anyone who opens that file can read the address, though nobody can get in without your admin login on your device.
- So the protection is the login, and the hidden address adds nothing. "A separate download" meant building the admin screens as a second app file that only loads after an admin signs in; that's a larger rework.
- **Recommendation:** accept it and record that the address is not a secret. The login is the real lock. **Status:** owner to confirm "accept".

### AG-036: Traefik has no access log, so crawler and bot traffic can't be measured

- **Severity:** Medium (measurement). **Status:** verified.
- **Evidence:** as above.
- **Impact:** for Agon and Mandra there's no way to see which AI crawlers fetch which pages. That's the evidence that showed Connect Cleaner's guides are under-crawled (CC-039).
- **Recommended action** (server config change, needs approval): add a JSON access log to `/etc/dokploy/traefik/traefik.yml` that keeps the `User-Agent` and `Referer` headers and drops the rest; restart Traefik. Rotate with logrotate (14 days) and send Traefik `USR1` after rotation. IP addresses are personal data under GDPR and LGPD, hence the 14-day limit, with only counts kept in the audit. Draft (not applied):

```yaml
accessLog:
  filePath: /etc/dokploy/traefik/dynamic/access.log
  format: json
  bufferingSize: 100
  fields:
    defaultMode: keep
    headers:
      defaultMode: drop
      names:
        User-Agent: keep
        Referer: keep
```

### AG-037: Security, outside AEO: the firewall is off, and the Dokploy panel and a leftover frontend are reachable over plain HTTP

- **Severity:** High (security). **Status:** verified.
- **Evidence:**
  - `ufw`: inactive;
  - `http://72.62.107.127:3000/` serves the Dokploy control panel over HTTP (Dokploy v0.30.5, published on `0.0.0.0:3000`);
  - the old container `epochalquant-full-stack-ibvubd-frontend-1` still publishes `0.0.0.0:5000` (it answers 302). That's the AG-016 leftover, still running;
  - Mandra's app answers on `:28527` (MD-026);
  - the Traefik dashboard (`api.insecure: true`) is **not** exposed, because port 8080 isn't published.
- **Impact:** the panel controls Agon, Mandra and the other apps on this server. Logging in over HTTP exposes the password on the network.
- **Recommended action** (ops, needs approval; **nothing changed**):
  - put the panel behind HTTPS on a domain, or reach it only over an SSH tunnel;
  - enable a firewall allowing 22, 80 and 443 (plus any UDP ports the screen-sharing app needs);
  - remove the AG-016 leftover container;
  - set `api.insecure: false`.

### Questions (step 15 follow-up)

1. AG-034: accept that the admin address is not a secret (the login protects it)?
2. AG-036: may I enable the Traefik access log (the config above, 14-day rotation)?
3. AG-037: may ops close ports 3000 and 5000 and enable the firewall?

### Step 15 implementation (2026-11-15; owner approved items 26, 27 and 30)

- **AG-034: closed, accepted.** The admin address is not a secret, and the device-bound admin login is the protection. No code change.
- **AG-036: done.** The Traefik access log is on, on `72.62.107.127`:
  - added to `/etc/dokploy/traefik/traefik.yml` (backup: `traefik.yml.bak-20261115-aeo`): JSON, every field kept except headers, of which only `User-Agent` and `Referer` are kept;
  - writes to `/etc/dokploy/traefik/dynamic/access.log`;
  - rotated daily and kept 14 days, by `/etc/logrotate.d/traefik-access` (`USR1` to Traefik);
  - Traefik restarted with an automatic restore if the sites didn't come back: they were up in 3 s;
  - the first entries show `request_User-Agent` present.
  - **Note:** if Dokploy's UI rewrites `traefik.yml`, the `accessLog` block may need re-adding.
  - Crawler measurement for Agon and Mandra can start in about 2 weeks.
- **AG-037: done.**
  - **Dokploy panel over HTTPS:** `https://dokploy-72-62-107-127.sslip.io/`, via the new file `/etc/dokploy/traefik/dynamic/panel-https.yml` (Let's Encrypt; HTTP redirects to HTTPS). Deploys for Agon and Mandra are now done there.
  - **New firewall `vps-harden`**, on the same design as Connect Cleaner's `cc-harden`: targeted iptables, not ufw. Files: `/usr/local/sbin/vps-harden.sh`, `vps-harden.service` (re-applied at boot) and `/usr/local/sbin/vps-unharden.sh` (undo).
    - Closes published ports 3000, 5000, 28527 and 28528, plus the single-node swarm ports (2377 and 7946 tcp; 7946 and 4789 udp).
    - **Covers both IPv4 and IPv6.** The host has `2a02:4780:66:37fa::1`, and 3000, 5000 and 28527 also answered over IPv6.
  - **Applied with a 4-minute automatic undo armed.** Verified from outside before cancelling it:
    - SSH, Agon, Mandra (including `/admin/login`), the previews host and the HTTPS panel all work;
    - the four ports time out over IPv4 and IPv6, and 2377 is closed;
    - 27613 (zynqoralabs), 48731/48732 (propmage relay), 3478 and 50000–50040 (screego) are untouched.
  - **Not done:**
    - the AG-016 leftover container `epochalquant-full-stack-ibvubd-frontend-1` still runs (its port is now closed). Removing it is the owner's call;
    - `api.insecure: true` is left as is (port 8080 isn't published, and changing it could affect Dokploy's Traefik view).
- Pre-existing, not caused by this change: Traefik logs ACME errors for `api.agontrade.cloud`, which has no DNS record.


## Step 16: Server-side rendering and HTML accessibility (2026-11-15, owner instruction "TASK 12")

Course §3.9. **No rendering architecture was changed.**

**Method:**
- 41 URLs: every template in the sitemap (3 locales for key pages), plus 11 app routes that exist in the WASM router but not in the sitemap;
- each fetched as raw HTTP HTML (what non-JS AI crawlers read) and rendered in headless Chromium (what Googlebot sees);
- compared: words, links, H1, title, canonical, robots and JSON-LD;
- line diffs on pages with gaps.

Script and results (temporary): `scratchpad/t12/`.

**Framework:** Dioxus 0.7 compiled to WASM. `frontend/src/bin/ssg.rs` prerenders HTML for the routes it lists, and the WASM app hydrates it. Routes the SSG doesn't list are served as an empty shell: 200 with `noindex` for known app routes, 404 for unknown ones (`spa_status.rs`). Content the app loads in `use_resource` / `use_effect` is absent from the SSG HTML: the non-WASM build doesn't fetch.

### Result by template

| Template | Raw words / rendered | Raw links / rendered | Verdict |
|---|---|---|---|
| Home (en-us, pt-br, es) | 1,870 / 2,290 (82%) | 50 / 60 | SSG ✓. The live funding table (11 venues, rates) is client-only, which is right for live data |
| Arbitrage terminal, backtest, tools, compare (incl. 3commas), trade, trade×venue, trade-on, guides, legal, support, freebies, affiliate | **82–99%** | all but 1 | SSG ✓ |
| Blog post (`funding-rates-explained`) | 439 / 474 | | SSG ✓ (BlogPosting, FAQPage, Breadcrumb) |
| **Blog index** (en-us, pt-br) | **616 / 3,172 (19%)** | **33 / 124** | **list is client-only (AG-039)** |
| **Trading presets** | **305 / 4,541 (7%)** | 21 / 32 | **catalogue is client-only (AG-038)** |
| `/copy-trading` (noindex) | 40 / redirected | | **redirect in the browser only (AG-040)** |
| `/copyright` | **404** raw / page rendered | | **not prerendered (AG-040)** |
| `/markets`, `/scanner`, `/options`, `/solana`, `/evm`, `/marketplace`, `/funds`, `/automation` | **0** / 110–522 | 3 / 24+ | app screens: empty shell, `noindex`, generic title "Agon" (AG-041) |
| `/download` | 496 / 531 | | SSG ✓ but **no H1**, in raw or rendered |
| `/login`, `/register`, `/business`, `/beginner-guide` | | | `noindex` ✓ |

The constant +35 words after JavaScript on every page is client-side UI chrome, not content.

**Verdict:** the SSG design is sound and most public pages comply with §3.9. Two content assets, the presets catalogue and the full research list, exist only after JavaScript. GPTBot, ClaudeBot, PerplexityBot and OAI-SearchBot never see them.

### AG-038: The trading-presets catalogue is rendered only in the browser

- **Severity:** High (for AEO). **Status:** verified.
- **Evidence:**
  - `/en-us/trading-presets/` raw HTML has 305 words (hero and "how it works"); rendered has 4,541;
  - the missing part is `BuiltInStrategiesSection` (`src/components/strategy_presets.rs:29`), which loads `/api/strategy-library` via `use_resource` (line 33, `fetch_strategy_library_full` in `bot_form.rs:6382`). The non-WASM (SSG) build doesn't fetch;
  - the client-only text is exactly the citable, compliant content: each preset's regime ("Best for: Choppy / high-volatility"), the validation checklist ("✓ Walk-forward validated · ✓ Costs included · ○ Statistically significant · ○ Live tested") and the caveats ("situational tools, not always-on money machines"; "the automatic regime filter lags").
- **Impact:** AI answers about "backtested crypto bot presets" can't quote Agon's own honest framing; non-JS crawlers see a thin page.
- **Recommended (same pattern as AG-026's `BLOG_API_URL`):**
  1. In `bin/ssg.rs` `render_trading_presets` (line 1099), load the library at build time: from `STRATEGY_LIBRARY_URL` (the production API) or a committed snapshot JSON.
  2. Give `strategy_presets.rs` a non-WASM branch that renders the cards from that data instead of the loading state.
  3. The WASM app hydrates and refreshes as today.
  4. Add a visible "presets as of <build date>" line, so prerendered numbers are never presented as live.

### AG-039: The blog index lists about 100 posts in the browser, but most of them return 404 to crawlers

- **Severity:** Medium. **Status:** verified (complements AG-026 and AG-031).
- **Evidence:**
  - the raw `/en-us/blog/` lists the 12 bundled posts (33 links);
  - after rendering, the database list replaces it (124 links, 3,172 words);
  - a sampled database-only post returns **404** from the server (AG-035).
- **Impact:**
  - **Googlebot,** which renders: it discovers about 90 links that answer 404, which looks like a broken site.
  - **Non-JS AI crawlers:** they see only 12 posts.
- **Recommended:**
  - (a) Preferred: set `BLOG_API_URL` in the image build so `ssg.rs` (around line 252) prerenders every published database post (AG-026). Rewrite the thin ones first (AG-031).
  - (b) Until then, have the WASM list in `pages/blog.rs` show only slugs that have a prerendered page (a manifest written by `ssg.rs`).

### AG-040: `/copy-trading` redirects only in the browser; `/copyright` exists only in the browser

- **Severity:** Low. **Status:** verified.
- **Evidence:**
  - `app.rs:1265` `CopyTradingRoute` does `navigator.replace(TradingPresets)` in `use_effect`;
  - the SSG still prerenders a 40-word "Copy Trading" page (`noindex`, no H1);
  - `/en-us/copyright/` answers **404** from the server, but renders a "Copyright notices" page with a form after JavaScript.
- **Impact:**
  - **Copy trading:** non-JS crawlers and link previews get a thin page instead of a redirect.
  - **Copyright:** the page is a compliance channel, and a 404 status tells crawlers and auditors it doesn't exist.
- **Recommended:**
  - Make `/copy-trading` (all locales) a server 301 to `/trading-presets` (backend or `redirects.json`) and drop it from the SSG list. That matches the code comment: "removed for compliance positioning".
  - Add `/{lang}/copyright` to the SSG render list (`ssg.rs`, next to terms and privacy), so it answers 200 with server HTML.

### AG-041: App screens are empty shells with `noindex`. Correct, unless one of them should rank

- **Severity:** Info. **Status:** verified.
- `/markets`, `/scanner`, `/options`, `/solana`, `/evm`, `/marketplace`, `/funds` and `/automation` return 200 with 0 words and a generic title "Agon", set to `noindex`. That's appropriate for logged-in tools.
- **Exception to decide:** step 9 found demand for "funding rate arbitrage scanner". If `/scanner` is meant to win that query, give it an SSG landing (description, method, screenshot, FAQ) like `/arbitrage-terminal`, which renders 96% server-side.

### Also: `/download` has no H1

Add one ("Download Agon for Android") in `pages/download.rs`.

### Questions (step 16)

1. AG-038: may the SSG build read the strategy library (production API URL or a snapshot file)?
2. AG-039: which first, `BLOG_API_URL` at build (with the AG-031 rewrites), or the manifest filter?
3. AG-041: should `/scanner` get a public, indexable landing page?


## Step 17: Indexing, metadata and site architecture (2026-11-18, owner instruction "TASK 13")

Course §3.3, §3.10, §6. **Report only; nothing changed.**

**Method (live output):**
- a paced crawler (0.4 s between requests, generic user agent, no IPs kept) read `robots.txt` and the sitemap (730 URLs), fetched a stratified sample of 137 sitemap URLs (up to 10 per path group), crawled from `https://agontrade.io/` following internal links (380 fetches in total), and status-checked 400 more link targets;
- for each page: redirect chain, status, `lang`, title, description, robots, canonical, hreflang, `og:url`, H1, internal and nav links;
- probes: `http`, `www`, slash, case, tracking parameter, `/index.html`, random 404s, `Accept-Language` pt/es/en;
- hreflang hrefs re-checked by hand on a pt-BR trade page;
- causes traced in `frontend/src/seo.rs`, `frontend/src/app.rs` and `backend/src/main.rs`.

Evidence: scratchpad `t13/ag.json` (temporary).

### Result at a glance

| Check | Result |
|---|---|
| robots.txt | 200, allow-all, `Sitemap:` present; **no `Disallow` at all** (the app relies on per-page `noindex`) |
| Sitemap | 730 URLs, one host, all sampled URLs 200, indexable, self-canonical; 615 are the `/trade/` matrix (AG-017); `lastmod` on 12 of 730 (the blog posts, 2026-08-07) |
| Canonicals | Every indexable page has one absolute, self-referencing canonical; app screens canonicalise correctly (e.g. `/en-us/arbitrage/` → `/en-us/dashboard/`, `noindex`) |
| hreflang | 355/356 indexable pages: `en-US`, `pt-BR`, `es-419`, `x-default` (= en-US), reciprocal, self-referencing, slash-terminated. **Correct.** English-only pages (compare, blog posts) carry `en-US` + `x-default` only, also correct |
| Root | `/` → **302** → `/{lang}/` by `Accept-Language` (`x-default` = en-US). Acceptable for language negotiation |
| Status codes | Real 404s for unknown paths; upper case 404; `/index.html` 200 with canonical to `/en-us/` (harmless) |
| Titles | 302 distinct indexable pages; only 2 real duplicate groups (below); 33 over 65 characters; 12 under 25 |
| Descriptions | 77 over 160 characters, 13 under 70 |
| Hosts | `http` → 301 → `https` ✓. **`www.agontrade.io` still serves the site** (302 → `/en-us/` on www; AG-007 unchanged) |

### AG-042 (Medium): Every internal link points to a URL that answers with a temporary redirect

- **Verified:**
  - the app's links are rendered without a trailing slash (`/en-us/blog`, `/en-us/tools`, …), but the prerendered pages live at the slash form;
  - every such request gets **307 Temporary Redirect** → `/en-us/blog/`. 629 of the linked URLs redirect;
  - the 25 header/footer links redirect on every one of the ~235 crawled pages that carry them;
  - sitemap, canonicals and hreflang all use the slash form, so the site's own links disagree with its own canonical URLs.
- **Cause:**
  - Dioxus routes are declared without a slash (`app.rs`, e.g. `#[route("/blog")]`), so `Link` renders slash-less hrefs;
  - tower-http `ServeDir` (`backend/src/main.rs:904`) redirects directories to the slash form with a 307.
- **Impact:**
  - every crawler fetch through a link costs two requests: crawl budget on a 730-URL site that already spends most of it on `/trade/` (AG-017);
  - a **temporary** redirect tells search engines the slash-less URL may come back, so the internal-link signal is split between two URL forms;
  - for AI crawlers, which re-fetch often (step 15 logs), it doubles the load.
- **Recommended action (needs approval; production code):**
  - (a) emit hrefs with the trailing slash: one helper used by the nav/footer, or a post-processing pass in `ssg.rs` that rewrites internal `href`s to their canonical slash form;
  - (b) add a small middleware before `ServeDir` that answers slash-less page paths with **308** to the slash form.

  (a) removes the redirects; (b) makes the remaining ones permanent. Do both. Verify with a re-crawl: 0 internal links should redirect.

### AG-043 (Medium): The home pages link to 404s

- **Verified:**
  - `/{en-us,pt-br,es}/copyright` → 404 and `/{en-us,pt-br,es}/business-request` → 404 (linked from each language's home page);
  - `/es/compare` → 404 (linked from the Spanish home; the comparison pages exist only in English, AG-025);
  - AG-040 already noted that `/copyright` exists only in the browser. `business-request` and `/es/compare` are new. The business request form actually prerenders at `/en-us/business/request/` (noindex).
- **Impact:** broken links on the most-crawled page in every language, and a Spanish-speaking visitor's "compare" link ends in a 404, in the market the product is built for (AG-014).
- **Recommended action:** point the links at the real, prerendered URLs (`/business/request/`), prerender `/copyright` or drop the link (AG-040), and either hide "Compare" in pt-BR/es or point it to `/en-us/compare/` until translated comparison pages exist.

### AG-044 (Low): The main navigation links to pages the site keeps out of search

- **Verified:** links from about 290 pages each go to `/beginner-guide/` and `/business/` (`noindex`; "not built for beginners" and "unlaunched" in `seo.rs:141`) and to login, register and profile (`noindex`, correct for app screens).
- **Impact:** small. Sitewide links pass importance to pages excluded on purpose, and present unlaunched products in the main menu (also an AG-011/AG-013 consistency issue).
- **Recommended action:** owner decision. If Business and the beginner guide stay unlaunched, take them out of the main nav (keep the URLs); otherwise launch them and remove the `noindex`.

### AG-045 (Low): Small metadata gaps

- **Verified:**
  - `/pt-br/news/` and `/es/news/` have the English title and description ("News & product updates | Agon"), on a 9-word page (AG-030);
  - `/download/` has no H1 in any language;
  - 77 descriptions are over 160 characters and 33 titles over 65 (research posts up to 82);
  - the sitemap has `lastmod` only on 12 blog URLs;
  - robots.txt has no `Disallow`, so crawlers follow the login page's `/api/auth/*` links into OAuth redirects.
- **Recommended action:** translate the news metadata, or drop `/news` from the sitemap as AG-030 says; add an H1 to `/download/`; trim the long titles and descriptions in `seo.rs`; add `Disallow: /api/` (the API isn't content); emit `lastmod` only where a real date exists (posts, tool pages when changed).

### Outside AEO (seen during the crawl): Discord and X sign-in are unconfigured

- **Verified:** `/api/auth/discord` and `/api/auth/x` redirect to the provider with an **empty `client_id`** (Discord answers 400). `/api/auth/google` carries a real client ID. Both buttons are on `/login/` and `/register/`.
- **Impact:** a visitor who picks Discord or X can't sign up: a conversion loss, not an indexing issue.
- **Recommended action:** set the missing OAuth env variables in Dokploy (names only checked: the IDs are empty in the redirect), or hide those two buttons until configured. Owner/ops.

**Not issues (checked):** hreflang (an apparent redirect problem in the raw crawl was a measurement artefact; the hrefs are slash-terminated and resolve 200), canonicals, sitemap validity, duplicate titles (only News across languages; "Programa de afiliados" is correct in both Portuguese and Spanish), soft 404s.


## Step 18: Performance and crawl reliability (2026-11-18, owner instruction "TASK 14")

Course §3.9, §6. **Report only; nothing changed.**

**Methods and labels:**
- **Server timing:** `curl` × 5 per URL from Brazil (same region as the VPS, ~10 ms RTT).
- **Logs:** Traefik JSON access log on 72.62, about 21 hours (17 Nov 21:47 → 18 Nov 18:51 UTC; earlier days had rotated), with `Duration`, `OriginDuration` and status for every request. Aggregated on the server; no IPs kept.
- **Lab:** Playwright/Chromium with a Lighthouse-like mobile profile (4× CPU, slow 4G, cold cache), 2 runs. **Not Lighthouse and not field data**: PSI had no API key and Lighthouse couldn't be installed.
- **Bundle:** sizes measured on the live asset URLs. Release profile read from `AgonTrade_Frontend/Cargo.toml` and the `Dockerfile`.

### Measurements

| URL | TTFB median | Lab LCP | Lab TBT | Lab CLS |
|---|---|---|---|---|
| `/en-us/` | 139 ms | 2.25–2.43 s | **3.6 s** | 0 |
| `/pt-br/` | 127 ms | 2.15–2.48 s | **3.6–4.1 s** | 0 |
| `/en-us/arbitrage-terminal/` | 129 ms | 1.95–2.20 s | 0 | 0.03 |
| `/en-us/trade/ethereum/okx/` | 130 ms | 1.92–1.97 s | 0 | 0.02 |

- **Server is fast.** Traefik: Agon p50 3 ms, p90 10 ms, p99 341 ms over 4,087 requests; prerendered HTML p99 21 ms at origin. 4 requests over 1 s, one 499, **no 5xx**.
- **Compression and caching are right:** Brotli everywhere; assets `max-age=31536000, immutable` with a version query; HTML `no-cache` (revalidated).
- **WASM bundle:** `agontrade_frontend_bg.wasm` is **11.5 MB raw, 2.46 MB Brotli** (3.76 MB gzip). The release profile is already size-tuned (`opt-level="s"`, fat LTO, `codegen-units=1`, stripped, `wasm-opt`).

### AG-046 (Medium): A 2.5 MB WebAssembly download stands between the prerendered page and an interactive one

- **Verified:**
  - every page loads the same 11.5 MB (2.46 MB Brotli) WASM;
  - on the home pages the lab shows **3.6–4.1 s of main-thread blocking** after first paint (Dioxus hydration);
  - the prerendered HTML paints first, so LCP stays near 2.2–2.4 s and crawlers get full text (step 16).
- **Estimate (labelled):** on the "slow 4G" profile, the WASM alone takes about 12 s to download (2.46 MB at 1.6 Mbps), plus compile time, before buttons work. The lab window (load + 3 s) ended before that, so the TBT above is a **lower bound**.
- **Impact:** mobile visitors on weak connections, a large share of the LatAm market (**hypothesis**, no analytics read), see a page that doesn't respond to taps for several seconds; on INP this would be "poor". Crawlers aren't affected, because the text is in the HTML.
- **Recommended action (dev, needs approval):**
  - validate the existing experimental `WASM_SPLIT=1` build (`dx build --wasm-split`; per the Dockerfile, ~70% smaller first download) in a browser and make it the default if lazy routes and the SSR→client swap work;
  - consider serving content-only routes (`/trade/`, `/blog/`, `/compare/`, tools explanations) without loading the app WASM at all, hydrating only where interaction exists.
- **No AI-citation benefit is claimed:** this is a user-experience fix.

### AG-042 update: the slash redirects are a quarter of all traffic

- **Verified in the Traefik log:** **1,033 of 4,087 Agon requests (25%) were 307 redirects**, including 247 from GPTBot, 100 from Meta's crawler, 7 from Bingbot and 4 from Googlebot.
- **Impact:** each costs a round trip for crawlers and visitors. Raises the priority of R-28.

**Crawl reliability:** no crawler timeouts or 5xx in the window. Containers `frontend-agon` and `frontend` have **no healthcheck** (Mandra's and ZynqoraLabs' do), so a hung process wouldn't be detected or restarted. Low; add one with the next compose change.

**Not issues (checked):** server time, compression, caching, layout stability, redirect chains (root `/`: 302 to the language; `http`: 301 then 302 = 2 hops, acceptable).

### AG-046 follow-up (owner: "yes, if it doesn't require removing anything", 2026-11-18)

- Validating `WASM_SPLIT=1` removes nothing, but it is **not ready to test**.
- `docs/WASM_CODE_SPLITTING.md` records that this path caused a **production outage** on 2026-07-23/26 and lists five preconditions. In the current `AgonTrade_Frontend` tree (`ee7fd32` + 9 local changes), gaps 1–2 are still open and 3 is unchecked:
  1. the Dockerfile still runs `dx build … --features web,wasm-split` **without** dx's `--wasm-split` flag (`Dockerfile:212–213`). That is the exact cause of the outage;
  2. it still copies only `$DXOUT/assets/` and not `wasm/snippets/` (`Dockerfile:216`);
  3. `render_root_redirect` in `ssg.rs` must emit the `eq-boot-mode` meta (not checked yet);
  4. `scripts/verify_web_asset_graph.*` is not in `AgonTrade_Frontend/scripts/`; it is probably in the root folder, which has no working git;
  5. a browser test on a **staging domain**, which doesn't exist yet.
- **Plan if approved:**
  1. on a branch: fix 1–3 (additions only);
  2. build the image locally with `WASM_SPLIT=1`;
  3. run the asset-graph check;
  4. run the container locally and browser-test `/en-us/`, `/login`, `/dashboard` (lazy chunks, SSR→client swap, no double launch);
  5. report sizes and results.

  `WASM_SPLIT` stays defaulted to `0`; nothing ships. **Effort: several hours, mostly the Rust/WASM Docker build and browser checks.**

### AG-046 validation run (2026-11-18, owner: "yes, but improve the speed"). Nothing deployed.

**Where:** branch `perf/wasm-split-validate` in worktree `~/Code/agon-wt-split` (from `ee7fd32`). Local images `local/agon-frontend:split-test` (v1) and `:split-test2` (v2). `WASM_SPLIT` still defaults to `0`.

**Fixes made (additions only):**
1. `Dockerfile`: pass dx's `--wasm-split` flag, the direct cause of the July outage.
2. `Dockerfile`: copy `wasm/snippets` if present (dx 0.7 put none there), and ship the hashed main wasm also under wasm-bindgen's default name `agontrade_frontend_bg.wasm`. The glue's dead default path otherwise failed the asset-graph gate.
3. `ssg.rs` `render_root_redirect`: emit the `eq-boot-mode` meta in split builds (gap 3).
4. `scripts/verify_web_asset_graph.py` (root folder, no git; backup `.bak-20261118`): the `require_html_contains` marker check now applies to pages that load `/static/bootstrap.js`, not to the self-contained `/static/downloads/*.html` tools, which can't launch the app.
5. v2 only: dx CLI **0.7.3**, with `wasm-splitter`/`wasm-split-macro` pinned to **0.7.3** in `Cargo.lock` to match the dioxus 0.7.3 runtime. v1 used dx 0.7.9, which printed "dx and dioxus versions are incompatible".

**Measured (v1 build vs the production image `kunhah/agontrade-frontend:20261110-001529-nogit`, both served by the same local static stand-in):**

| | Production (monolith) | Split v1 |
|---|---|---|
| Main wasm (Brotli) | **2,463,724 B** | **527,859 B** (−79%), plus a per-route `module_*.wasm` on demand |
| Asset-graph gate | n/a | **pass** (821 roots, 16,382 refs, 0 warnings) |
| Time to interactive, slow 4G + 4× CPU, `/en-us/` | **28.5–30.2 s** | **8.2–8.7 s** |
| Time to interactive, `/en-us/arbitrage-terminal/` | **30.5–32.9 s** | **7.8–7.9 s** |
| Bytes transferred (test harness), `/en-us/` | 5,212 KB | 1,632 KB |

- "Interactive" means the repo's own `window.__eqHydrated` flag. The transfer column is inflated equally for both: the harness counts the preload and the fetch, while the live site downloads the wasm once.
- **Function (v1):** all 6 test pages boot in dx mode (`bootstrap:init-ok … mode=dx wasm_booted=true`), load their own route chunk, have no 404s, and client navigation lazy-loads the next route's chunk.
- **But v1 is not shippable:** `/en-us/tools/position-size/` throws `TypeError: Cannot read properties of null (reading 'replaceWith')` inside the Dioxus DOM interpreter (`launch_virtual_dom`), and `/en-us/trade/ethereum/okx/` threw a wasm `unreachable` once. A JS throw into Rust is a panic, and with `panic=abort` the app on that page stops responding. The production image has no errors on the same 6 pages under the same server.

**Version alignment (2026-11-18, continued):**
- v2 attempt (dx 0.7.3 + split crates 0.7.3): dx 0.7.3 writes the older output layout (glue and main wasm in `wasm/` with unhashed names), which `ssg.rs` doesn't detect as a split build. **Abandoned.**
- v3: everything aligned on **0.7.10**: the dioxus runtime crates via `cargo update -p dioxus --precise 0.7.10`, `wasm-splitter`/`wasm-split-macro`, and dx CLI 0.7.10. `cargo check` passes for the web, web+wasm-split and ssg targets. Image `local/agon-frontend:split-test3`: build and validation pending.
- **Note:** this bumps the runtime for the monolith build too (a patch release within 0.7). It needs the same browser check before any release.

### AG-042 fix ready (2026-11-18). Branch `perf/canonical-slash-links`, commit `c90606e`, worktree `~/Code/agon-wt-slash`, **not pushed or deployed**

- `ssg.rs` `canonicalize_internal_links()`: after pre-rendering, rewrites internal `href="/<lang>/<path>"` to the slash form when `<path>/index.html` was pre-rendered. It keeps `?query` and `#fragment` and skips assets, API, files with extensions and protocol-relative URLs. Canonical and hreflang tags are absolute, so they are untouched.
- `backend/src/spa_status.rs`: a slash-less GET/HEAD for a pre-rendered directory gets **308** (permanent) to the slash form, after the existing redirects and before ServeDir's 307. Path traversal is rejected.
- **Checks run 2026-11-18:**
  - `cargo test -p agontrade_frontend --bin ssg … rewrites_internal_links_to_prerendered_slash_pages`: 1 passed;
  - `cargo test -p agontrade_backend --bins prerendered_directories_get_a_slash`: 1 passed;
  - `cargo check` for the wasm32 web target: ok.
- Expected effect: the 25% of Agon requests that are slash redirects (AG-042 update) mostly disappear, saving a round trip on each internal navigation and crawler follow.
- To ship: merge into the working tree that `publish_images.sh` builds from (AG-001), then publish.
