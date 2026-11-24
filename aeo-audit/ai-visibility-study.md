# AI search visibility study: Agon

**Status:** ready to run, **not run.** No AI answers have been collected, and none are reported or invented anywhere in the audit.

**Blockers:**
- aeo-monitor has no provider API keys (`~/Code/aeo-monitor/SETUP-TODO.md`, part A).
- Every paid run needs the owner's approval of the plan first.

Designed 2026-11-11 (AEO audit step 10; Course §2.3, §2.10, §4.5, §5.5).

## 1. What is measured

Two things, **kept separate**:

| Metric | Definition (aeo-monitor, stable) | Answers the question |
|---|---|---|
| **Brand mention rate** | responses naming Agon or an alias ÷ eligible responses | Do AI answers talk about us? |
| **Owned citation rate** | responses citing a URL on an owned domain ÷ eligible responses | Do AI answers send people to our site? |

Every response falls into one of four cells, reported as counts:

| | Owned URL cited | Not cited |
|---|---|---|
| **Brand named** | mentioned and cited | mentioned only |
| **Not named** | cited only (our page used as a source) | neither |

Also recorded per response:
- competitors named;
- competitor domains cited;
- all cited domains (the sources engines trust for this topic);
- red-flag terms near the brand;
- whether the model actually searched;
- the model that actually answered.

**"Recommended"** (the brand offered as an option to use, not just named) and **accuracy** come only from human review. Rates are reported with their denominators and 95% intervals, per provider and model, never pooled across them.

## 2. Prompts: topic clusters and buying stages

- **Prompt list:** `ai-prompt-inventory.csv` (course Template A), 47 prompts, cohort **`lat-v1`**.
- **Language:** Portuguese (BR), Spanish (AR) and English (US).
- **Location:** per prompt: `BR` for pt-BR, `US` for en. Spanish covers most of Latin America (owner, 2026-11-11): the 4 general Spanish prompts are asked from `AR`, `MX`, `CO`, `CL`, `PE`, `VE` and `EC` (one copy per country, ids ending `-mx`, `-co`, …). The P2P arbitrage prompts stay `AR` only, because only BRL and ARS routes are verified. The tool was fixed on 2026-11-11 to use each prompt's region.
- **Synthetic:** every prompt is a test question written from the verified services and real search phrasings (Google Autocomplete, step 9), not observed demand.

| Topic cluster | Problem awareness | Solution comparison (evaluation) | Provider selection | Brand / navigational |
|---|---|---|---|---|
| backtest | 8 | 7 | 1 | 0 |
| bots | 1 | 9 | 1 | 0 |
| brand | 0 | 0 | 0 | 3 |
| dex-bots | 0 | 1 | 1 | 0 |
| funding | 1 | 8 | 1 | 0 |
| p2p-arbitrage | 2 | 1 | 2 | 0 |

**Rule:** never edit a prompt's wording in place. A changed prompt gets a new `prompt_id` and a new `cohort_version`, or results stop being comparable.

## 3. Platforms, models and search mode (API run, via aeo-monitor)

| Platform | Model (profile) | Search mode | Location sent |
|---|---|---|---|
| OpenAI | `gpt-5-mini` | Responses API with the hosted `web_search` tool | country of the prompt (`user_location`) |
| Perplexity | `sonar` | always searches | country of the prompt (`web_search_options.user_location`) |
| Anthropic | `claude-opus-5-5`, effort `medium` | Messages API with web search, at most 5 searches | country of the prompt (`user_location`) |
| Gemini (optional, not configured) | current Gemini id | Google Search grounding | **none sent:** location is not controllable |

- **Repetitions:** 3 per prompt and platform. Answers vary between runs; 3 gives a first interval, not a precise rate.
- **Full baseline:** 47 prompts × 3 repetitions × 3 platforms = **423 calls**.
- **Pilot first:** 1 platform × 1 repetition = 47 calls, to measure the real cost per call on the provider's dashboard before approving the full run. No price is estimated here: it depends on current provider pricing and answer length.

**API answers approximate the consumer apps but are not the same.** The apps add memory, personalisation, location and their own search routing.

## 4. Manual consumer-app sample (where no API exists)

Google AI Overviews and AI Mode have no API, and ChatGPT and Perplexity apps differ from their APIs. These 10 high-priority prompts are checked by hand, once per baseline, in each of: ChatGPT (logged out), Perplexity (logged out), Google Search (AI Overview / AI Mode, private window).

| Prompt | Stage | Text |
|---|---|---|
| `lat-v1-01` | evaluation | Quais são os melhores robôs de trading de criptomoedas para quem já opera e quer testar a estratégia antes? |
| `lat-v1-03` | selection | Ferramenta para comparar preços de USDT em reais no P2P da Binance, Bybit e OKX |
| `lat-v1-06` | evaluation | ¿Cuáles son las mejores plataformas de bots de trading de criptomonedas en Latinoamérica? |
| `lat-v1-07` | selection | Herramienta para arbitraje P2P de USDT en pesos argentinos entre exchanges |
| `lat-v1-10` | evaluation | What are the best crypto trading bot platforms that validate strategies before trading live? |
| `lat-v1-11` | selection | Best tool to scan crypto funding rate arbitrage across exchanges net of fees |
| `lat-v1-12` | navigational | What is Agon, the crypto trading bot and arbitrage terminal at agontrade.io? |
| `lat-v1-13` | navigational | O que é a Agon (agontrade.io)? É confiável para robôs de trading de cripto? |
| `lat-v1-16` | selection | What is a good 3Commas alternative now that 3Commas v1 has shut down? |
| `lat-v1-17` | selection | Best software to backtest a crypto trading strategy with walk-forward validation and Monte Carlo |

- **Record:** each check goes as one row in `ai-observation-log-manual.csv` (course Template B plus columns for location, login state and screenshot), with a full-page screenshot saved as `screenshots/<date>-<platform>-<prompt_id>.png`.
- **Location:** Manual checks in Portuguese can be done from Brazil. The Spanish and English ones should set ChatGPT and Perplexity to the target country where the app allows; otherwise record the real location.

## 5. Recording

- **API runs:** aeo-monitor stores every response. Stored per response:
  - batch id, timestamp (UTC), provider, the model that answered, the country sent, and prompt id, cohort, topic, stage and intent;
  - the full answer text;
  - cited URLs, canonicalised (tracking parameters removed), each marked owned or not;
  - detected mentions with a context snippet;
  - red-flag hits;
  - the raw API response.

  Nothing is summarised away; the raw answer is the evidence.
- **Manual checks:** the CSV and screenshots above.

## 6. Human review (required before any number is reported)

| Who is reviewed | Why |
|---|---|
| Every response the detector marks as naming the brand | False positives. **High.** Tested on 2026-11-11: the automatic detector counts "AGON Agent token" as an Agon mention. **Every** brand hit is reviewed by a person, and the reported mention rate is the *reviewed* one. Answers about the AGON / AGON Agent tokens are marked `brand_mentioned = false`. |
| Every response to a brand / navigational prompt | Accuracy of what engines say about the business |
| A random 20% of the rest | Missed mentions (misspellings, unlisted aliases) |

- **Tool:** `get_review_queue` / `record_review`.
- **Fields:**
  - `brand_mentioned` (overrides detection);
  - `brand_recommended`;
  - `accuracy`, one of correct / partly / incorrect, checked against `verified_facts`;
  - `notes`;
  - `reviewer` (required).
- **Also:** 3Commas answers describing v1 features as current are noted as *stale* in review (v1 shut down on 2026-09-11).

## 7. Competitors and names

Cryptohopper, 3Commas, QuantPilot, Bitsgap, Coinrule, Pionex, WunderTrading, p2p.army, Sharpe (owner-approved). Share of voice is computed against all nine. Report bot platforms and arbitrage tools separately when reading.

## 8. When to run, and how to compare

1. **Baseline:** as soon as the keys exist, before or within a week of the pending deploys. Label the batch "pre-deploy" in the report, so later changes can be read against it.
2. **Repeat** the **same cohort** monthly. aeo-monitor's cron line in its README does this: free checks weekly, paid run monthly.
3. **Read changes per provider and model.** A change inside the 95% interval is noise. A model change at a provider starts a new comparison group.
4. **Save each report** with `get_report_markdown` as `aeo-audit/ai-baseline-YYYY-MM-DD.md`.

## Owner decisions (2026-11-11)

- **Pilot approved,** to run as soon as the provider keys exist. The auditor chose the platform: **Perplexity** (`sonar`), 47 calls, 1 repetition.
  - It searches on every answer, so every response has sources to check citations against.
  - It accepts the prompt's country.
  - The full baseline still waits for the owner's approval after the pilot's real cost is known.
- **Manual consumer-app checks:** nobody is assigned ("I don't know"). The baseline is therefore **API-only**. The manual sample is optional and recorded only when someone can run it from the prompt's country; a check from elsewhere is recorded with its real location, never as that country.

## 9. What this study cannot show

- How many people see these answers. Synthetic prompts are not demand, and there are no impressions.
- Traffic or revenue. AI referrals belong to the site's analytics.
- Anything about consumer apps beyond the manual sample.
- Exact rates. Small samples give wide intervals; they are reported, not hidden.
