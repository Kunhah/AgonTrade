# WASM Code-Splitting Migration (dx + wasm-split)

Status: **SHIPPED BY ACCIDENT, CAUSED A PRODUCTION OUTAGE, NOW REVERTED.**
`WASM_SPLIT` is back to `0` (wasm-pack monolith) and must stay there until the work below
is finished and validated in a real browser.

## 2026-07-26 — the outage this caused, and what it actually proves

On 2026-07-23 `scripts/publish_images.sh` was changed to default `WASM_SPLIT=1`, so a plain
`./scripts/publish_images.sh` shipped this path. Production then rendered its SSR shell but
was completely inert: chart never drew, every button dead — while the console cheerfully
logged `[bootstrap:init-ok]`.

**Root cause — the build enabled the cargo feature but never the dx CLI flag.**
`Dockerfile` ran `dx build ... --features web,wasm-split`. That is a *cargo feature list*.
dx's splitter is driven by a *clap flag*, `--wasm-split`, which was never passed
(`dioxus-cli-0.7.3`: `cli/target.rs` defines the flag, `build/request.rs` gates
`should_bundle_split` on it). Consequences:

1. `wasm-split-macro` emitted `#[link(wasm_import_module = "./__wasm_split.js")]` imports
   into the wasm because the *feature* was on — but dx never ran the splitter, so
   `__wasm_split.js` was never generated. 404.
2. With splitting off, `should_bundle_to_asset()` became true, so dx emitted content-hashed
   `assets/epochalquant_frontend-<hash>.js` — enough to make the SSG's filename-glob
   "is this a split build?" check return true and emit `<meta name="eq-boot-mode" content="dx">`,
   which told `bootstrap.js` to skip its own glue import. The fallback launcher was removed.
3. wasm-bindgen's `snippets/` go to `$DXOUT/wasm/`, not `$DXOUT/assets/`. The Dockerfile
   copied only `assets/`, so four snippet modules the glue statically imports were never in
   the image. Served from `/assets/<hash>.js`, `./snippets/...` resolves to
   `/assets/snippets/...`, which nothing serves.

A failed *static* ESM import aborts evaluation of the entire module, so the wasm never
instantiated and `#eq-client-root` stayed empty.

**And no perf was gained.** The bundle that shipped was an unsplit monolith that was also
broken. The −72% table below is a local POC that has still never run in Docker or a browser.

**Three failures let it ship silently — all now fixed:**

- The JS/WASM bindgen check in `publish_images.sh` was wrapped in
  `if [[ "$WASM_SPLIT" != "1" ]]` — gated on the very variable selecting the risky path, so
  it was disabled exactly when needed. **Rule: a build mode must never select which
  correctness checks apply.** Replaced by `scripts/verify_web_asset_graph.py`, which walks
  the shipped bundle's real reference graph and runs unconditionally in both modes.
- `bootstrap.js` discarded `showClientRootWhenReady()`'s return value and set
  `__eqHydrated = true` unconditionally. `elapsed_ms=1801` was the 1800 ms give-up timeout
  reported as success, which also disarmed both watchdogs. Now `markHydrated()` is the sole
  writer and requires positive proof of a rendered tree.
- The frontend smoke test only checked the backend Rust binary, never the web bundle.

### Before turning this on again

1. Pass **both**: `dx build --wasm-split ... --features web,wasm-split`.
2. Copy the whole dx output, not just `assets/` — at minimum `assets/` **and** `wasm/`
   including `wasm/snippets/` — then fix the serving layout so the glue's relative
   `./snippets/...` specifiers resolve. Don't guess: the asset-graph gate resolves the
   glue's real specifiers against its real URL and will name exactly what is missing.
3. Fix `render_root_redirect` in `ssg.rs`, which emits the dx glue `<script type="module">`
   but **not** the `eq-boot-mode` meta. That writes `web-dist/index.html`, the SPA fallback
   for every non-prerendered route, so bootstrap.js would default to `wasmpack`, import the
   nonexistent monolith glue, *and* let the dx glue launch — a double launch plus a
   guaranteed 404. Extract shared head/body emitters so the two can't diverge again.
4. Get `scripts/verify_web_asset_graph.sh <image> dx` green.
5. Validate in a browser on a staging domain before prod. `WASM_SPLIT` stays defaulted `0`
   regardless — validation buys the right to opt in, not a new default.

---

## Original notes (pre-outage)

Status at the time: **POC proven + code staged. Production pipeline cutover not yet done**
(needs a browser + Docker environment to validate — can't be done in the sandbox).

## Pre-flight 2026-07-23 — two blocking gaps found + fixed (still needs browser validation)

A code audit of the staged paths found two issues that a browser test would have hit; both are
now fixed in source (the wasm-pack build still compiles — protected):

1. **Web entry-point conflict (was a double-launch / i18n flash).** dx `--wasm-split` builds the
   *binary* `main()` (main.rs), not the cdylib, while the cdylib's `#[wasm_bindgen(start)]`
   (`__eq_web_start`) would *also* be linked in — two launches into `#eq-client-root`. And the
   binary `main()` launched *without* loading the active language JSON, so pt-br/es pages would
   flash English. Fix: a shared `boot_web_app()` (lib.rs) that loads language then launches;
   `main()` calls it; `__eq_web_start` is now gated `not(feature = "wasm-split")` so exactly one
   entry fires per build. (frontend/src/lib.rs, frontend/src/main.rs)
2. **Split assets weren't cached `immutable`.** dx's `/assets/` main wasm + route chunks fell
   through to the `frontend_dir` fallback, which sets no `Cache-Control` → chunks re-validated on
   every repeat visit. Fix: a dedicated `/assets` nest with `immutable` cache + precompression,
   merged before the fallback. Content-hashed names make this safe. (backend/src/main.rs)

Everything else audited clean: SSG already auto-detects hashed assets + emits `eq-boot-mode=dx`
+ the modulepreload/preload; bootstrap.js already reads `eq-boot-mode` and skips its own wasm
import in dx mode (the `TODO(bootstrap.js)` note in ssg.rs is stale — it's done); the Dockerfile
brotli pass recurses into `assets/`; `publish_images.sh` now takes `WASM_SPLIT=1` (frontend-only
build-arg). **Still requires a real `WASM_SPLIT=1` Docker build + browser test** of the gates
below before deploy — the dx/wasm-split binary path could not be compiled in the sandbox.

## Why (the measured win)

twiggy showed the wasm's bytes are the app's own page components, not any removable dep — so
incremental trimming was exhausted (~20% this session). Code-splitting attacks the real problem:
a first-time visitor on `/login` currently downloads **all** pages (Dashboard, Vault, every
dashboard) just to see the login screen.

A local `dx build --wasm-split` proved it (brotli):

| Land on | Monolith today | Split | Cut |
|---|---|---|---|
| `/login` | 1,743 KB | **487 KB** | **−72%** |
| `/pricing` | 1,743 KB | **432 KB** | **−75%** |
| `/register` | 1,743 KB | **469 KB** | **−73%** |
| `/home` | 1,743 KB | **590 KB** | **−66%** |

Main bundle = **420 KB br** (every page). Heavy pages become lazy chunks, downloaded only on
visit: Dashboard 836 KB, Vault 319 KB, Analytics 224 KB, Arbitrage 208 KB, Options 104 KB.

**Trade-offs:** total bytes across *all* routes is larger (~13.9 MB raw vs 9.2 MB — chunks
duplicate some shared code), so a user who visits every page downloads more overall; and the
first navigation to each new route pauses on a suspense fallback while its chunk loads. Both are
the right trade for "fast first load."

## What's already staged (compiles in all states, safe to commit)

1. **`frontend/Cargo.toml`** — added an **off-by-default** `wasm-split` feature
   (`wasm-split = ["dioxus/wasm-split"]`). MUST stay off for the wasm-pack build (it makes the
   router emit `wasm_split::lazy_loader!` calls that only resolve when `dx` splits the binary).
2. **`frontend/src/app.rs`** — wrapped the router `Outlet` in a `SuspenseBoundary` with a loading
   fallback. Inert when wasm-split is off (nothing suspends); provides the per-route loading UI
   when on. Verified no other `.suspend()` exists in the app, so this changes nothing today.

Versions auto-resolved: `wasm-splitter`/`wasm-split-macro` → 0.7.9 (matches the installed `dx`),
so the dx 0.7.9 / dioxus 0.7.3 gap is a non-issue for the splitter codegen.

## dx output structure (what the build produces)

`dx build --platform web --release --no-default-features --features web,wasm-split`
→ `target/dx/epochalquant_frontend/release/web/public/`:
- `index.html` — built from the project's `frontend/index.html` template; dx **keeps** the custom
  SEO + bootstrap scripts and **injects** `<script type="module" async src="/assets/epochalquant_frontend-<hash>.js">` + a modulepreload for it.
- `assets/epochalquant_frontend_bg-<hash>.wasm` — **main bundle** (1.81 MB raw / 420 KB br).
- `assets/epochalquant_frontend-<hash>.js` — dx glue/loader (~96 KB) that boots the app and
  lazy-loads chunks (`MODULE.load()` → fetch + instantiate the route wasm).
- `assets/wasm/module_<NN>_route<RouteName><hash>.wasm` — one chunk **per route** + a tiny
  `chunk_0_split.wasm` (shared). Names are content-hashed (immutable-cacheable, no `?v=` needed).

## Production migration — remaining work (needs your browser + Docker)

### 1. Build (`Dockerfile`, `scripts/build_web.sh`)
- Install `dx` (dioxus-cli, pinned) in the builder stage.
- Replace the `wasm-pack build` step with `dx build --platform web --release
  --no-default-features --features web,wasm-split`.
- Copy `target/dx/.../web/public/{assets,index.html}` into `web-dist/`.
- Reconcile `wasm-opt`: run it on the main wasm **and each chunk** (or confirm dx already
  optimizes). Keep the brotli/gzip precompress step — extend it to cover `assets/` + the chunks
  (the `find` already matches `*.wasm`/`*.js`, just ensure the new dirs are included).

### 2. SSG (`frontend/src/bin/ssg.rs`)
- The SSG hardcodes `/epochalquant_frontend.js` + `/epochalquant_frontend_bg.wasm`. With dx these
  are **hashed**. The SSG must read dx's output (the emitted `index.html` or an asset manifest)
  to get the hashed main-glue + main-wasm names, and emit those in `render_document`'s
  modulepreload/preload + the boot `<script>`.
- Chunks are loaded on demand by the glue — no per-chunk preload needed (optionally preload the
  landing route's chunk for an even faster first paint).
- Content-hashed names make the `?v=<asset-version>` scheme redundant for the wasm/js (keep it
  for css/static).

### 3. Boot (`static/bootstrap.js`) — DONE (approach (a))
- bootstrap.js now reads the `eq-boot-mode` head marker. In `dx` mode it **skips** importing the
  fixed-name glue and skips `init()` (dx's own `<script type=module>` boots the app + owns lazy
  chunk loading); it still runs the auth guard and the `showClientRootWhenReady` SSR→client-root
  swap. Default ("wasmpack") path is byte-identical to before.
- Minor: `logFrontendAssetTiming` still references the fixed wasm/js names for perf telemetry — in
  dx mode it just finds no matching entries (harmless). Make it read the hashed preload hrefs if
  accurate split-build timing telemetry is wanted.

### 4. Serving (`backend/src/main.rs`)
- Serve `assets/` (main wasm + glue) and `assets/wasm/` (chunks) with `immutable` cache +
  precompressed `.br`/`.gz`. Content-hashed → safe to cache forever.
- The route chunks are fetched same-origin by the glue; confirm CORS/credentials match so they
  aren't double-fetched.

## Risks / validation gates (must test in a real browser)
- **SSR interaction**: app renders SSR into `#main` then a fresh client app into `#eq-client-root`
  (not true Dioxus hydration), so the known wasm-split+SSR "renders twice" bug (#5287) *probably*
  doesn't apply — **verify in browser**. Confirm the landing route's chunk loads before the
  client-root swap so there's no flash.
- **Suspense fallback UX**: each first nav to a route shows the loading fallback while its chunk
  downloads (Dashboard chunk is 836 KB br — noticeable). Consider prefetching likely-next chunks.
- **Experimental**: `--wasm-split` is experimental in dx 0.7; pin dx + dioxus versions and
  re-validate on any bump.
- **Total-bytes regression** for power users who visit every route (chunk duplication) — log/accept.

## Suggested sequence
1. Land the staged changes (feature flag + suspense boundary) — safe, no behavior change.
2. Get `dx build --wasm-split` green in Docker; serve the dx output locally; **browser-test**
   lazy loading + SSR swap on `/login`, `/home`, `/dashboard`.
3. Wire the SSG to dx's hashed names; reconcile bootstrap.js; deploy to a staging domain.
4. Pair with the **CDN** (see `DOMAIN_SETUP_CHECKLIST.md`) — splitting cuts *what* you download,
   the CDN cuts *how fast*; together they're the real fix.
