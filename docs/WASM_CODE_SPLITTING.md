# WASM Code-Splitting Migration (dx + wasm-split)

Status: **POC proven + code staged. Production pipeline cutover not yet done** (needs a
browser + Docker environment to validate — can't be done in the sandbox).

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
