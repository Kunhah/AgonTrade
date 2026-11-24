# Action plan: AgonTrade

Two parts. **A** is the audit sequence: one topic per instruction, following Course §2.11 and §3.12. **B** is the remediation backlog. Nothing in B gets implemented without explicit owner approval. Code changes should be committed in the `AgonTrade_Frontend` submodule repo (which has working git; see the revised AG-001). Topics run in the order the owner asks for; the `#` column is a reference number.

## A. Audit topic sequence

| # | Topic | Course ref | What is assessed | Access needed | Status |
|---|---|---|---|---|---|
| 1 | Architecture, purpose, audience, environments | §5.1 A | Stack, brand, hosts, measurement access | repo, public HTTP | **done (2026-11-05)** |
| 2 | Crawler access and HTTP health | §3.8, §3.10 | robots per bot, locale 302 behaviour for crawlers without `Accept-Language`, www/http, private-route `noindex`, response time | public HTTP | **done 2026-11-05** (run as "step 3"; AG-016; AG-007 updated; also covered 404 handling from #8) |
| 3 | Indexability: sitemap, canonicals, hreflang | §3.10 | Composition of the 739 sitemap URLs, `lastmod`, en-us/pt-br/es hreflang reciprocity, `x-default` = `/` (a 302) | repo, public HTTP | **done 2026-11-05** ("step 4"; AG-017; `x-default` is `/en-us/`, not the 302 root) |
| 4 | Raw-HTML rendering of key pages | §3.9 | SSG coverage: which routes have prerendered content vs. an empty WASM shell (terminal, tools, blog posts) | repo (`ssg.rs`), public HTTP | pending |
| 5 | Entity map and narrative consistency | §2.2, §2.4 #2, §4.7 | Brand spelling, self-descriptions, contact channels (AG-003), banned-language scan against `PRODUCT.md` | repo, public HTTP | **done 2026-11-05** (run as "step 2"; AG-008…AG-015, AG-001/003 revised) |
| 6 | Structured data accuracy | §3.10 | JSON-LD types vs. visible content (Organization, WebSite, SoftwareApplication, Article, FAQPage) | repo, public HTTP | pending |
| 7 | Content and research assets per buyer question | §3.1–3.3, Template F | BLUF and atomic structure of research posts, past/hypothetical labelling, freshness of exchange and fee data | repo | pending |
| 8 | llms.txt and 404 handling | §3.11 | llms.txt accuracy vs. verified facts; how the SPA handles unknown paths (soft 404?) | public HTTP | pending |
| 9 | Measurement readiness | §4.1–4.4 | GTM/GA4 AI-referrer channel (config not visible to us), signup "how did you hear" capture | repo; owner for GA4 | pending |
| 10 | AI visibility baseline | §2.3, §2.10, §4.5 | Draft trilingual prompt cohort; costed run plan | owner review + approved spend | **designed 2026-11-11** (`ai-visibility-study.md`; not run: keys and approval) |
| 11 | Six-gap assessment and BID/AI-satisfaction | §2.4–2.8 | Synthesis | — | **six-gap done 2026-11-11** (\"TASK 4\") |
| 12 | Fix/Build/Influence roadmap and monthly plan | §2.5, §4.8–4.9 | Final prioritised backlog | — | pending |
| 13 | Competitor research | §5.1 B6, §5.4, §2.9 | Bot-platform and arbitrage competitor sets; positioning, languages, evidence; accuracy of `/compare/*` | public web, repo | **done 2026-11-09** ("TASK 3"; AG-022…AG-025) |

## B. Remediation backlog (proposed, not approved)

Priority = (Impact × Confidence) / Effort, each scored 1–5 (Course §2.5). This is a management heuristic only.

| ID | Finding | Type | Action | Owner | I | C | E | Priority | Approval |
|---|---|---|---|---|---|---|---|---|---|
| R-01 | AG-001 | PREREQ | Commit or branch the 51 uncommitted frontend files; confirm which commit production runs | owner | 3 | 5 | 1 | 15.0 | owner action |
| R-02 | AG-003 | FIX (urgent) | **Done on branch, 2026-11-05 (approved):** `fix/contact-channels` `6938955` removes Telegram/Discord and switches the support email to `contato@agontrade.io`; the builds check clean. **Remaining: the owner pushes, merges and deploys,** then I re-check live. Defensive registration of the names is the owner's decision | owner | 5 | 5 | 1 | 25.0 | **approved**; deploy pending |
| R-03 | AG-005 | MEASURE | Draft a trilingual prompt cohort for review; then a costed run plan | auditor → owner | 4 | 5 | 2 | 10.0 | needed (spend) |
| R-04 | AG-002 | FIX | Review the backed-up blog/tools meta patch, then build and deploy | owner | 3 | 4 | 2 | 6.0 | needed; blocked by R-01 |
| R-05 | AG-004 | FIX | Single brand-spelling rule plus JSON-LD `alternateName` | dev | 2 | 3 | 1 | 6.0 | needed |
| R-06 | AG-007 | FIX (ops) | 301 from www to the apex in Traefik | ops | 1 | 4 | 1 | 4.0 | needed |
| R-07 | AG-006 | OPS note | Update or remove the `api.agontrade.cloud` SAML config | owner | — | — | — | — | outside AEO scope |
| R-08 | AG-008 | VERIFY | Owner test-sends to `contato@agontrade.io`; add an MX record if mail doesn't arrive | owner | 4 | 3 | 1 | 12.0 | owner action |
| R-09 | AG-009 | FIX | SDKs confirmed **planned**: remove the SDK sentence (`i18n.rs:699`) or mark it planned; owner decides on reserving the names | dev | 4 | 5 | 1 | 20.0 | needed |
| R-10 | AG-011 | FIX | Presets are live and gated: rewrite the `/compare/` "stopped us from shipping a catalog of presets" sentence (`seo_landing.rs:1749`); reconcile "Beginner mode" with `PRODUCT.md`; subject-matter review | dev + owner | 3 | 5 | 1 | 15.0 | needed |
| R-11 | AG-010 | FIX | Category per the owner: automated trading bots (CEX and DEX) plus arbitrage. Draft one sentence for approval; align Org JSON-LD (currently arbitrage-only), footer, `llms.txt` and the home title | auditor drafts → owner | 4 | 4 | 2 | 8.0 | needed (wording) |
| R-12 | AG-012 | FIX | The count is unknown to the owner. Reconcile the 7 / 12 / "15+" / "about 45" figures with the code's actual adapter list before any page states a number | dev → owner | 3 | 4 | 2 | 6.0 | needed |
| R-13 | AG-013 | FIX | Copy Trading not live; Business and Android planned. Label `/copy-trading/` and `/business/` (3 locales) "coming soon", or `noindex` them and drop them from the sitemap until launch; owner chooses | owner → dev | 4 | 5 | 1 | 20.0 | owner decision |
| R-14 | AG-014 | FIX | Target = all of South America: switch Spanish to `es-419` (html lang, hreflang, `og:locale`) and name the region on the home pages | dev | 3 | 4 | 2 | 6.0 | needed |
| R-15 | AG-015 | DECIDE | Operator/legal disclosure (with legal), then Organization JSON-LD | owner + legal | 3 | 4 | 2 | 6.0 | owner decision |
| R-16 | AG-010, AG-012 | MEASURE | aeo-monitor profile: replace the competitors with the owner's set (Cryptohopper, 3Commas, …) and demote "about 45 exchanges" from `verified_facts` | auditor | 3 | 5 | 1 | 15.0 | needed (profile edit) |
| R-17 | AG-016 | FIX (ops, urgent) | Stop publishing host ports 5000/8080 (`docker-compose.dokploy.yml:150,204`): remove the mappings, bind to 127.0.0.1, or firewall; retire the legacy EpochalQuant frontend. Check the Dokploy domain targets first | owner/ops | 5 | 5 | 2 | 12.5 | needed |

### Status after the owner's approval (2026-11-05)
- **Pushed branches (`Kunhah/AgonTrade_Frontend`), not merged or deployed:**
  - `fix/contact-channels` `6938955`: R-02;
  - `aeo/hide-unlaunched-and-copy` `c4733fa`: R-09, R-10, R-13, R-14.
- **Local compose edit (root folder, no git):** R-17 (ports). The owner pastes it into Dokploy **and** removes the leftover port-5000 container.
- **Done:** R-16 (aeo-monitor profile).
- **Open:** R-08 (`contato@` test), R-11 (category sentence draft), R-12 (exchange counts), R-15 (legal entity), R-01 (commit the working tree).

| ID | Finding | Type | Action | Owner | I | C | E | Priority | Approval |
|---|---|---|---|---|---|---|---|---|---|
| R-18 | AG-017 | DECIDE (data) | Share GSC; then `noindex` or canonicalise `/trade/{asset}/{venue}/` pages without impressions | owner → dev | 3 | 3 | 2 | 4.5 | owner + GSC |

### Step 5 additions (2026-11-05): positioning and narrative. Proposed, not approved; copy is drafted in `findings.md`
| ID | Finding | Type | Action | Owner | I | C | E | Priority | Approval |
|---|---|---|---|---|---|---|---|---|---|
| R-19 | AG-001 | PREREQ (urgent) | Production is built from the uncommitted working tree: commit it, and make image tags carry the `AgonTrade_Frontend` SHA | owner | 4 | 5 | 1 | 20.0 | owner action |
| R-20 | AG-018 | FIX | Title, meta, Org JSON-LD, H1, footer and `llms.txt` lines per the before/after table (en, pt-br, es); subject-matter review | owner approves → dev | 4 | 4 | 1 | 16.0 | needed |
| R-21 | AG-019 | FIX | One audience sentence under the H1 per locale, after the owner settles the beginner question | owner → dev | 3 | 4 | 1 | 12.0 | needed |
| R-22 | AG-020 | FIX | Replace "every venue we connect" / "dozens of venues", "the part most bot platforms skip", the preset sentence, and the mobile-app card text | dev | 3 | 4 | 1 | 12.0 | needed |
| R-23 | AG-021 | DECIDE | Name the validation method and use it consistently | owner | 2 | 3 | 1 | 6.0 | owner decision |
| R-24 | AG-022 | FIX (accuracy) | `/compare/3commas/`: rewrite around the v1 shutdown (2026-09-11) citing 3Commas' help article, or retire it; add a visible check date to every comparison page; note the 3Commas v2 partnership on the WunderTrading page | owner decides → dev | 4 | 5 | 2 | 10.0 | **implemented `b499768` (2026-11-11)**; deploy pending |
| R-25 | AG-023, AG-012 | FIX | Replace `OUR_VENUES` ("12 exchange adapters") with an uncounted description until R-12 confirms; source URL + check date on each rival row | dev | 3 | 5 | 1 | 15.0 | **implemented `b499768` (2026-11-11)**; deploy pending |
| R-26 | AG-024 | MEASURE → BUILD | Owner confirms the arbitrage set (p2p.army, Sharpe, WunderTrading spreads); add it to aeo-monitor as a second group; pt-BR/es page on how the terminal nets spreads | owner → auditor | 3 | 3 | 2 | 4.5 | set confirmed + **profile done 2026-11-11**; pt-BR/es page still to draft |
| R-27 | AG-025 | DECIDE | pt-BR/es comparison pages: decide with GSC data | owner | 2 | 2 | 1 | 4.0 | owner (needs GSC) |

### Owner answers 2026-11-09: step-5 items now decided (ready to implement on approval)
- **R-20 (AG-018):** approved category line across title, meta, Org JSON-LD, H1, footer, `llms.txt`, pt-br/es.
- **R-21 (AG-019):** audience sentence, not for beginners. The "Beginner mode" rename is a product decision.
- **R-22 (AG-020):** preset sentence ("available only after they clear walk-forward validation"), vague venue claims, competitor claim, mobile-app card.
- **R-23 (AG-021):** "testing pipeline" naming.
- **R-19 (AG-001):** the owner commits the working tree; it must land there, because production builds from the working tree.

### Step 17 additions (indexing, metadata, architecture; 2026-11-18)
| ID | Finding | Type | Action | Owner | I | C | E | P | Approval |
|---|---|---|---|---|---|---|---|---|---|
| R-28 | AG-042 | FIX | Internal hrefs in canonical slash form (nav helper or `ssg.rs` rewrite) + 308 middleware before `ServeDir`; re-crawl to 0 redirecting links | dev | 3 | 5 | 2 | 7.5 | needed |
| R-29 | AG-043 | FIX | Fix home links: `/business-request` → `/business/request/`, `/copyright` prerender or remove, `/es/compare` hidden or → `/en-us/compare/` | dev | 3 | 5 | 1 | 15.0 | needed |
| R-30 | AG-044 | DECIDE | Unlaunched `business` and `beginner-guide` in the main nav: remove until launch, or launch | owner | 2 | 4 | 1 | 8.0 | owner |
| R-31 | AG-045 | FIX | Translate news metadata (or drop `/news`, AG-030); H1 on `/download/`; trim long metas; `Disallow: /api/`; real `lastmod` only | dev | 2 | 5 | 1 | 10.0 | needed |
| R-32 | (outside AEO) | FIX (ops) | Discord/X OAuth client IDs empty in production: configure or hide the buttons | owner/ops | 3 | 5 | 1 | 15.0 | owner |

### Step 18 additions (performance and crawl reliability; 2026-11-18)
| ID | Finding | Type | Action | Owner | I | C | E | P | Approval |
|---|---|---|---|---|---|---|---|---|---|
| R-33 | AG-046 | FIX (dev) | Browser-validate `WASM_SPLIT=1` and make it the default; content-only routes without the app WASM | dev | 4 | 3 | 3 | 4.0 | needed |
| R-34 | AG-042 | PRIORITY | R-28 raised: 25% of all requests are slash redirects | dev | — | — | — | — | needed |
| R-35 | ops | FIX | Healthcheck for `frontend-agon` / `frontend` in compose | ops | 2 | 5 | 1 | 10.0 | needed |
