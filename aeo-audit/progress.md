# Progress log: AgonTrade

## Status at a glance
- **Steps complete:** 1 architecture · 2 entity audit (#5) · 3 crawler/HTTP (#2) · 4 indexability (#3) · 5 positioning and narrative (owner "TASK 2") · 6 competitor research (owner "TASK 3", 2026-11-09; AG-022…AG-025)
- **Implemented (owner-approved 2026-11-05), nothing deployed:**
  - `AgonTrade_Frontend` branches **pushed**: `fix/contact-channels` (AG-003) and `aeo/hide-unlaunched-and-copy` (AG-009/011/013/014), stacked.
  - The same edits are mirrored in the uncommitted working tree, which was not compiled.
  - `docker-compose.dokploy.yml` ports fixed locally (AG-016).
  - aeo-monitor profile updated (AG-010/012).
- **⚠️ Production is built from the uncommitted working tree, not from GitHub** (AG-001 correction, step 5). Pushing `main` does not ship anything; the next `publish_images.sh` ships the working tree, including the mirrored AEO edits. The working tree was compile-checked on 2026-11-05: WASM ✓, SSG ✓, `seo::` tests 4/4.
- **Open findings:** AG-001 … AG-021. New in step 5:
  - High: AG-018 (title/meta/Org/H1 omit "trading bots" and "arbitrage"), AG-001 (raised: release provenance);
  - Medium: AG-019 (no audience), AG-020 (vague scope and claims);
  - Low: AG-021 (name the validation method; the differentiator itself is strong).
- **Other high open items:**
  - AG-016 until deployed **and** the leftover container is removed;
  - AG-008 (`contato@` deliverability);
  - AG-017 (trade matrix, needs GSC);
  - AG-015 (legal entity).
- **Production code modified:** none deployed.

## Next step
**2026-11-18 (late):** Speed work (owner: "yes, but improve the speed"; "go faster, use subagents").
- **AG-042 fix:** branch `perf/canonical-slash-links` (`c90606e`), tested, not pushed.
- **AG-046 split build:**
  - v1 (dx 0.7.9 / dioxus 0.7.3) cuts the main wasm 2.46 MB → 528 KB and time to interactive ~30 s → ~8 s on slow 4G, but crashes on `/en-us/tools/position-size/` (`replaceWith` on null);
  - v3, with every dioxus crate aligned on 0.7.10, is being validated.
- Branch `perf/wasm-split-validate` (`154df76` + the 0.7.10 changes). Nothing deployed.

**2026-11-18:** Step 18 (performance and crawl reliability; owner TASK 14) done, report only. Server fast (p50 3 ms, no 5xx in 21 h of Traefik logs), Brotli and immutable caching correct. AG-046 (Medium: 11.5 MB / 2.46 MB-Brotli WASM; home TBT 3.6–4.1 s lab, about 12 s download on slow 4G (estimate); validate `WASM_SPLIT=1`). AG-042 update: 307s = 25% of all requests (GPTBot 247). No healthcheck on Agon containers. Lab = Playwright (no PSI key). No production change.

**2026-11-18:** Step 17 (indexing, metadata, architecture; owner TASK 13) done, report only. Live: sitemap 730, 137 sampled + 380 fetched + 400 link targets. Clean: canonicals, hreflang (en-US/pt-BR/es-419/x-default), 404s, sitemap validity. New: AG-042 (Medium: every internal link is slash-less → 307 temporary redirect; 629 URLs), AG-043 (Medium: home pages link to 404s: `/copyright`, `/business-request`, `/es/compare`), AG-044 (Low: nav links to noindex unlaunched pages), AG-045 (Low: English news metadata on pt/es, no H1 on /download, long metas, no `Disallow: /api/`). AG-007 still open. Outside AEO: Discord/X sign-in have an empty client_id. No production change.

**2026-11-15:** Step 16 (rendering) done. SSG is sound (82–99% of the text server-rendered on most pages). AG-038 (High): the trading-presets catalogue is client-only (7% in the raw HTML). AG-039: the blog index lists about 100 posts in the browser that the server 404s. AG-040: `/copy-trading` redirects in the browser only; `/copyright` is a server 404. AG-041: app screens are `noindex` shells (decide on `/scanner`).

**2026-11-15: step 15 implemented.** AG-034 closed (accepted). AG-036: Traefik access log on (JSON, user agent only, 14 days). AG-037: panel at `https://dokploy-72-62-107-127.sslip.io/`; new `vps-harden` firewall (IPv4+IPv6) closes 3000, 5000, 28527, 28528 and the swarm ports. Leftover container still running (port closed).

**2026-11-15: step 15 follow-up.** Owner: keep training crawlers allowed (AG-033 closed). AG-034 explained in plain terms (the login is the lock; the address isn't secret). **AG-036: Traefik keeps no access log**, so crawler visits can't be measured; config draft ready, needs approval. **AG-037 (security): firewall off, Dokploy panel on HTTP `:3000`, AG-016 leftover still on `:5000`.**

**2026-11-15:** Step 15 (robots and AI crawlers) done. Allow-all policy verified live; 15 user agents get identical pages; no WAF or CDN; rate limits only on API routes. AG-033 (training trade-off for the research), AG-034 (the admin path is in the public WASM: a security note), AG-035 (the blog API exposes 102 posts whose pages 404). No access control changed.

**2026-11-15:** Step 14 done: `content-briefs.md`. Top: the 3Commas migration tutorial, the P2P tutorial (pt/es) and "robô funciona?". All open questions for the owner: `~/Code/aeo-monitor/OPEN-QUESTIONS.md`.

**2026-11-15:** Step 13 (freshness) done: no sleeper data. The comparisons are the stale content (August 2026 review, rival prices). Most problems are indexing (404s), not content age.

**2026-11-15:** Step 12 (BLUF and atomic) done: `bluf-atomic-review.md`. AG-032: the home and tool pages don't say what they are first. The Arbitrage Terminal page is the model.

**2026-11-15:** Step 11 (content inventory) done: `content-inventory.csv` (104 pages). AG-030: empty `/news` and thin tool pages in the sitemap. AG-031: thin live research, with the fix undeployed and the SQL not run.

**2026-11-15: structure pass.** The 4 restructured articles have a Key takeaways box and 2-4 sentence FAQ answers, and "risk-free" is gone. The SSG publishes each post's FAQ as FAQPage (`ee7fd32` on `main`). `marketing/blog-posts-restructure-2026-11-11.sql` is regenerated with the final text. The owner still runs it.

**2026-11-11: step-10 answers.** Pilot approved (Perplexity, 47 calls) once keys exist; Spanish now covers AR, MX, CO, CL, PE, VE, EC (47 prompts, full baseline 423 calls); manual checks optional.

**2026-11-11: step 10 (AI visibility study) designed, not run.** `ai-visibility-study.md`, `ai-prompt-inventory.csv` (23 prompts) and `ai-observation-log-manual.csv`. Full baseline = 207 calls, after a 23-call pilot. Blocked on provider keys (SETUP-TODO A) and the owner's approval. aeo-monitor fixed so each prompt is asked from its own region.

**2026-11-11: steps 7 and 9 implemented.** 4 articles restructured in `marketing/blog-posts/` (not in git; production builds from this folder). Frontend `main`: walk-forward and Monte Carlo posts published, titles updated, brand token fixed, `alternateName`. **Owner to-do:** run `marketing/blog-posts-restructure-2026-11-11.sql` against the database, then `publish_images.sh` and Dokploy. AG-026 corrected: the pt/es translations are templated filler; don't publish them.

**2026-11-11: step-9 answers:** free Google Ads account for Keyword Planner (SETUP-TODO part E); Spanish content targets all of LatAm, with the P2P routes stated as BRL and ARS only.

**2026-11-11: step 9 (keyword and intent research) done.**
- `aeo-audit/keyword-matrix.csv` has 16 clusters, from Google Autocomplete for BR, AR and US (no volumes).
- Strongest fit is P2P arbitrage in pt and es; validation topics, whose posts return 404; and "3commas alternative".
- AG-028: "Agon" collides with dictionary words and other companies.
- Questions U and V are open.

**2026-11-11: step-8 answers.** Prompt cohort imported; cost plan is blocked because aeo-monitor has **no AI provider keys** (no `.env`). Search Console is blocked (the owner needs the setup steps given in the session). See findings → "Owner answers to the step-8 questions".

**2026-11-11: step 8 (six-gap analysis) done.**
- **Actual gaps:** narrative (the 3Commas fix isn't deployed; the H1 is arbitrage-only; three brand spellings), topic (no P2P BRL/ARS, DEX or pt/es articles live), format (thin posts).
- **Likely gap:** web mentions. The name collides with the AGON token.
- **Hypotheses:** visibility and demand (0 prompts, no GSC).
- **Top priorities:** deploy `b499768`, one brand spelling, GSC plus the cohort. Questions M, N and O are open.

**2026-11-11: step 7 (content formats) researched.**
- AG-026: only 12 of 102 posts are published, and no pt-BR/es post, although ~100 translations of about 1,100 words exist.
- AG-027: the 12 live posts are 174–281 words, with no how-to, numbered or "best" formats.
- Drafted the article rules and a 12-article restructure plan, with slugs unchanged.

Waiting for Questions E/F/G.

**2026-11-11: implemented** AG-022/AG-023 (`b499768` on `main`, pushed; local folder fast-forwarded; owner's uncommitted work untouched; working tree compiles). To ship: `scripts/publish_images.sh`, update the image tags, deploy in Dokploy (and remove the leftover port-5000 container, AG-016). Then I verify `/en-us/compare/3commas/` live.

**2026-11-11: owner answered the step-6 questions.** Done in aeo-monitor: QuantPilot, p2p.army and Sharpe added; 3Commas and WunderTrading rationale updated; "12 exchange adapters" is now a red flag. Drafted (not built): the `/compare/3commas/` rewrite around the v1 shutdown, the WunderTrading note, a new `OUR_VENUES`, and a per-page "checked on" date. Waiting for "implement" (edits go to `main` **and** the working tree, AG-001).

**2026-11-09: step 6 (competitor research) done.** Most urgent: **AG-022**, the live `/compare/3commas/` page describes 3Commas v1, which 3Commas deactivated on 2026-09-11. Also AG-023 ("12 exchange adapters" on every comparison page), AG-024 (no arbitrage competitor set), AG-025 (English-only comparisons). R-24…R-27 proposed; nothing changed in code or in aeo-monitor. Waiting for the owner's answers to the 4 step-6 questions in `findings.md`.

**2026-11-09: step-5 copy implemented** (`a85c451` on `main`, pushed; local folder fast-forwarded). To ship: `scripts/publish_images.sh`, update the image tags, paste the compose into Dokploy, and remove the leftover port-5000 container (AG-016). Then I verify live. Open: "Beginner mode" naming; the pre-existing failing branding test.

**2026-11-09: the owner answered the step-5 questions** (category line approved, not for beginners, no unvalidated presets, "testing pipeline", will commit the working tree). Copy is decided; waiting for "implement". Because production builds from the local working tree, the edits must land there (after the owner commits) and in git.

**Step 5 is done; waiting for the owner.** The most urgent item is R-19: commit the working tree so GitHub matches production. Copy for AG-018/019/020 is drafted (before/after in `findings.md`), not implemented; it needs owner approval and subject-matter review.

**`main` was fast-forwarded to `c4733fa` on 2026-11-05 (owner: "just push it"); it contains both fix commits.** Nothing is deployed.
1. **Deploy:** `scripts/publish_images.sh`, update the image tags, and paste `docker-compose.dokploy.yml` into Dokploy.
2. **On the VPS:** remove the leftover port-5000 container. Confirm the Dokploy domain targets `frontend-agon:5000`.
3. **After deploy, I verify:**
   - the home and support contacts;
   - `noindex` on copy-trading and business;
   - the sitemap no longer lists them;
   - `es-419`;
   - ports 5000 and 8080 closed.
4. **Owner:** test email to `contato@agontrade.io`; GSC access; the legal entity.

Default next audit topic: **structured data** (A-6).

## Session log

### 2026-11-15: Step 16, server-side rendering (owner instruction "TASK 12")
- 41 URLs, raw vs rendered; diffs; traced `strategy_presets.rs`, `bot_form.rs:6382`, `app.rs:1265`, `ssg.rs`.
- Produced: AG-038 to AG-041. No code changes.

### 2026-11-15: Step 15 follow-up, server check
- SSH (read-only) to `72.62.107.127`: Traefik config (no `accessLog`), container ports, `ufw`, app bootstrap log counts (bot categories only).
- External probes of ports 3000, 5000, 8080, 28527 and 28528.
- Produced: AG-036 and AG-037; AG-034 clarified.

### 2026-11-15: Step 15, robots.txt and AI crawler policy (owner instruction "TASK 11")
- **Live (read-only, paced):** robots.txt on the apex and `www`; a 15-user-agent matrix on `/en-us/` and a blog post; headers and meta robots on 15 URLs; `/api/blog/posts` (102 posts); the WASM bundle (string search only).
- **Source:** `ssg.rs:1790`, `frontend/robots.txt`, `seo.rs:141`, `backend/src/main.rs` (governor), `admin_trap.rs`.
- **Produced:** findings AG-033 to AG-035.
- **Not done:** no access-control or code changes; no logs.

### 2026-11-15: Step 14, comparisons, FAQ and research (owner "TASK 10")
- Existing content listed (guides, FAQs, database posts); briefs written. No site changes.

### 2026-11-15: Step 13, freshness (owner "TASK 9")
- Dates and claims scanned; all external links checked (paced); 2 web searches (EU–Brazil adequacy, OAB provimento). No site changes.

### 2026-11-15: Step 12, BLUF and atomic (owner "TASK 8")
- Passages extracted from the step-11 crawl (`scratchpad/passages.py`); review written. No site changes.

### 2026-11-15: Step 11, content inventory (owner "TASK 7")
- Live sitemaps; paced read-only crawl; `scratchpad/inventory.py`; CSV in `aeo-audit/`. No site changes.

### 2026-11-11: Step 10, AI visibility study (owner "TASK 6")
- aeo-monitor read (adapters, run, detection); mention-collision test; region fix with test (27/27); prompts imported (free); dry-run plans. No paid calls, no AI answers collected.

### 2026-11-11: Implementation of steps 7 and 9
- Worktree `.worktrees/aeo-step7` from `15e5222`; WASM and SSG check OK; lib tests 215/216 (the 1 failure is the known branding test). See findings → Implementation.

### 2026-11-11: Step 9, keyword research (owner "TASK 5")
- 36 Autocomplete requests (BR, AR, US); 2 web searches. Matrix and evidence saved under `aeo-audit/`. No code changes.

### 2026-11-11: Step 8, six-gap analysis (owner "TASK 4")
- aeo-monitor visibility (0 responses, 0 prompts); live home and compare pages re-read; 1 web search for the brand (AGON token collision); sitemap topic check. No changes.

### 2026-11-11: Step 7, content formats (owner instruction)
- 3 web searches; 10 ranking pages fetched (7 readable) and measured; the blog API (102 posts), repo post files (en 102, pt-br 100, es 98) and live URLs sampled (9 GETs).
- No code changes.

### 2026-11-11: Step-6 answers
- aeo-monitor `agontrade`: 9 competitors (QuantPilot, p2p.army, Sharpe added); red flag "12 exchange adapters".
- WebFetch: the 3Commas help article read; `quantpilot.com` 403. No code changes.

### 2026-11-09: Step 6, competitor research (owner "TASK 3")
- 5 web searches; paced read-only GETs of the home page, `robots.txt`, `llms.txt` and sitemap for AgonTrade, Cryptohopper, 3Commas, Bitsgap, Coinrule, Pionex, WunderTrading and Sharpe; Cryptohopper feature and pt-br pages; WunderTrading spread and pt pages; the 3Commas help article; AgonTrade's live `/en-us/compare/3commas/`; source `seo_landing.rs`.
- QuantPilot, Sharpe and WunderTrading's arbitrage page returned 403/429: claims about them come from search results and are marked.
- Not done: no competitor sign-ups; no aeo-monitor edits; no prompt runs; no code changes.
- Evidence (temporary): `scratchpad/comp/ag/`.

### 2026-11-09: Step-5 implementation
- Branch `aeo/step5-copy` in worktree `~/Code/AgonTrade/.worktrees/fix-contact-channels` → commit `a85c451`. Local `main` fast-forwarded (it was clean at `d052d3c`); pushed.
- Builds OK; tests 215/216 (pre-existing failure).

### 2026-11-09: Step-5 answers recorded
- No code changes.

### 2026-11-05: Step 5, brand positioning and narrative (owner instruction "TASK 2")
- **Read:** live en-us/pt-br/es home pages (title, meta, H1, H2/H3 + paragraphs, Org JSON-LD, footer, term counts) and the live `llms.txt`. Source traced in the working tree (`i18n.rs:548,549,1036,1075,1126,1301,1316,1431,3253`; `bin/ssg.rs:1917`).
- **Discovery:** the live `llms.txt` text exists only in the uncommitted working tree. `publish_images.sh:81` produces `-nogit` tags. **Production is built from the working tree.** AG-001 corrected and raised to High.
- **Because of that,** I compile-checked the working tree, which holds the mirrored AEO edits:
  - WASM ✓; SSG ✓ (the first attempt hit the `/tmp` disk quota; re-run after deleting the old scratch target dir);
  - `seo::` tests 4/4;
  - `Cargo.lock` unchanged.
- **Produced:** a retrieval test table; AG-018 to AG-021 with before/after copy; R-19 to R-23.
- **Not done:** no copy implemented; no commits to the working tree.

### 2026-11-05: Push (owner: "on agontrade just push it")
- `origin/main` fast-forwarded `1f8bf15..c4733fa` from `aeo/hide-unlaunched-and-copy`. No PR, no merge commit, no deploy.
- The local `AgonTrade_Frontend` checkout is still on `1f8bf15`, with uncommitted changes that include the same edits; it was not touched.

### 2026-11-05: Owner-approved fixes + step 4 (indexability)
- **Owner answers:** allow everything (no change needed); owns `epochalquant.cloud`; port 5000 unneeded; unlaunched pages hidden; "you can do the proposed actions".
- **Branch `aeo/hide-unlaunched-and-copy` (`c4733fa`):** `seo.rs`, `bin/ssg.rs`, `i18n.rs`, `pages/seo_landing.rs`, `index.html`.
  - `cargo test … seo::` 4/4; WASM and SSG `cargo check` OK.
  - Both branches pushed to origin; no PR (the `gh` account cannot see this repo).
- **Working-tree mirror:** `git apply` for 3 files; manual adaptation for `seo.rs` and `ssg.rs`.
- **Compose:** backup in the scratchpad; legacy `frontend` ports removed; `frontend-agon` → `127.0.0.1:8080:5000`. YAML parses; `docker compose config` stops only on unset secrets.
  - Finding: the legacy service is profile-disabled, so the live port 5000 is an orphan container.
- **aeo-monitor:** `agontrade` upserted (6 bot-platform competitors; facts revised; 3 red flags added).
- **Step 4 (read-only):** sitemap classified (651 of 739 URLs are `/trade*`); 3 trade-page pairs compared. Produced AG-017.
- **Not done:** no merge, deploy, server access or prompt runs. `PRODUCT.md` "Beginner mode" conflict left for the owner.

### 2026-11-05: Urgent fix R-02 (owner approved: "do the urgent actions")
- Created the worktree `~/Code/AgonTrade/.worktrees/fix-contact-channels` on the new branch `fix/contact-channels`, from `origin/main` `1f8bf15`.
  - The build reads `../marketing/` relative to the repo, so I added the symlink `.worktrees/marketing → ../marketing`.
  - The user's 51-file uncommitted working tree was not touched, except for the identical two-file edit, which I applied there too so it isn't lost.
- Edit: `frontend/src/pages/home.rs` (Telegram and Discord anchors removed, comment updated); `frontend/src/pages/support.rs` (`SUPPORT_EMAIL` → `contato@agontrade.io`).
- Checks:
  - `cargo check -p agontrade_frontend` for wasm32 `--features web`: OK.
  - `--bin ssg --features ssg`: OK.
  - Separate `CARGO_TARGET_DIR` in the scratchpad.
- Commit `6938955`. **Not pushed** (outward-facing; the owner decides). `web-dist/` build output not edited.

### 2026-11-05: Step 3, crawler access and HTTP health
- **Collected (read-only, ~200 GETs, paced):**
  - robots (apex, www);
  - a 16-UA matrix on `/`, `/en-us/` and `/en-us/trade/xrp/`;
  - redirect, locale and host variants;
  - 6 non-existent URLs and 5 private routes;
  - TLS on the apex and www;
  - the sitemap (739), plus an 80-URL random sample (seed 20261105);
  - the origin IP on ports 80, 5000 and 8080;
  - DNS for `agontrade.io` and `epochalquant.cloud`.
- **Source traced:** `docker-compose.dokploy.yml:148-150,199-204` (host port mappings).
- **Produced:**
  - AG-016 (exposed origin ports, legacy brand).
  - AG-007 updated.
  - Owner answers applied: AG-009, AG-010, AG-011 (lowered), AG-012, AG-013 (raised), AG-014.
  - Backlog revised; R-16 and R-17 added.
- **Not done:** no forms submitted, no ops/DNS changes, no `site:` searches, no prompt runs, no profile edits.


### 2026-11-05: Step 2, brand entity audit (owner instruction "TASK 1")
- **Inputs:** owner answers (Telegram handle not owned; repo URL). Methodology §2.2, §2.4, §4.7, §5.6.
- **Repo check:** shallow clone of `Kunhah/AgonTrade` into the session scratchpad (read-only). `AgonTrade_Frontend` is a submodule with its own working git: `main` = `origin/main` `1f8bf15`, 51 modified and 7 untracked files. AG-001 corrected.
- **Collected (read-only, ~35 GETs at one per second):** 29 live pages (en-us core, tools, blog, compare, trade-on, trade, business, presets, copy-trading, download, freebies, support, legal; pt-br and es home and terminal), `llms.txt`, the sitemap (739 URLs: 618 `/trade/`, 36 `/trade-on/`, 21 compare pages across 3 locales, and so on).
- **External lookups (no accounts, no contact):** npm, PyPI and crates.io for the advertised SDK names (all 404); `dns.google` for `agontrade.com` (NXDOMAIN) and `agontrade.io` MX (none).
- **Source traced (working tree):** `frontend/src/pages/home.rs:2072-2086`, `pages/support.rs:9`, `i18n.rs:699,1420`, `pages/trading_presets.rs:21`, `pages/seo_landing.rs:1749`; `PRODUCT.md:23`; `docs/ROADMAP.md:49`.
- **Produced:** the entity map and findings AG-008 to AG-015; AG-001 and AG-003 revised; AG-004 updated; backlog items R-08 to R-15.
- **Not done:** no code changes, no prompt runs, no emails sent, no names registered.

### 2026-11-05: Step 1, architecture and environments
- Read the methodology file in full (1,340 lines; md5 `1cfcb810…`, same as the other copies).
- Inspected: `PRODUCT.md`, `AgonTrade_Frontend/` layout, `frontend/index.html`, `frontend/robots.txt`, `seo.rs` function list, `src/bin/ssg.rs` (exists), `scripts/apply_brand.sh`, the `Dockerfile` brand steps, `docker-compose.dokploy.yml` host rules, and the headers of `.backup-aeo-2026-11-05/aeo-changes.patch`.
- Live read-only probes: `/`, `/en-us/`, `/en-us/blog/`, robots.txt, sitemap.xml (739 `<loc>`), llms.txt, www, http, `api.agontrade.cloud` (no DNS), JSON-LD parse of the home page, locale redirect with and without `Accept-Language: pt-BR`.
- aeo-monitor: profile `agontrade` (9 verified facts, 10 red flags, 3 competitors with sources, 0 prompts).
- Not done: no prompt runs, no GA4/GSC access, no logs, no code changes.
