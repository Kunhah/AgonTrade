# Chart photo reader (EpochalQuant Vision)

Status: **implemented, undeployed**
Date: 2026-08-08, extended 2026-08-19
Scope: `EpochalQuant_Bot/src/vision/`, `src/api/chart_reader.rs`,
`src/trading/scanner.rs`, and the `EpochalQuant_Vision` mobile client.

---

## 1. What it is

A free mobile app that photographs a price chart and gets back **the series**,
not a label. The image goes to `POST /api/chart-reader/analyze`, the backend
recovers OHLCV bars from the pixels, and those bars are run through the same
`trading::scanner` engine that screens live exchange klines.

The competitor this targets (`com.chartview.app` and the rest of that category)
returns "Head and Shoulders — 87% confidence" and stops. That claim is
unfalsifiable: there is no data behind it, so it cannot be checked, replayed or
backtested. Ours produces bars the user can export as CSV and indicators
computed by the same code path as everything else on the platform. That is the
whole positioning, and it is the same argument the platform already makes about
research (see `POSITIONING.md`).

## 1a. What the reader returns now (2026-08-19)

The original reader returned bars plus the scanner's indicator panel. It now
returns four layers, kept separate in the response so a client can render any
one of them alone and a reader can disagree with the last while trusting the
first three:

| Layer | Contents | Module |
|---|---|---|
| `reading` | The recovered bars, quality, calibration provenance | `vision` |
| `scanner` | The indicator panel, with scale-dependent metrics withheld | `trading::scanner` |
| `patterns` | 22 chart patterns, 27 candlestick formations, support/resistance zones, trendlines, swing structure | `trading::patterns` |
| `plan` | A deterministic bias/entry/stop/target plan, its checks, and the case against it | `trading::playbook` |
| `education` | Glossary entries for every label used above | `trading::education` |

**Pattern detection is affine-invariant.** Every tolerance in `patterns.rs` is
a fraction of the series' own high–low range rather than of price, so the same
shapes are detected with and without a price scale — an uncalibrated photo gets
real pattern detections rather than none. The property is enforced by
`patterns_are_affine_invariant`, which runs the detector on a series and on the
same series pushed through `p → a + b·p` and requires identical structural
output, and by `the_plan_is_the_same_plan_under_an_affine_map` one layer up.

**No pattern carries a confidence percentage.** A detection reports
`fit_error_pct` (worst anchor deviation, as a percentage of the pattern's own
height), `symmetry_pct`, its anchor points, its trigger, its invalidation, its
measured target and `what_would_invalidate`. Those are checkable; a percentage
is not.

**The plan can stand aside, and often does.** `Bias::StandAside` is produced
when the observations do not reach two points of net agreement, when no level
defines an entry or a stop, when the stop would sit inside the chart's noise, or
when the best target is worse than 1:1. Every plan also publishes `against` —
the observations that pointed the other way — because selection is the failure
mode of chart reading and the cheapest defence is keeping the disconfirming
evidence on the same screen.

See `COMPETITIVE_PARITY.md` for the feature-by-feature mapping against the
app-store readers, and `MARKET_ANALYTICS.md` for the live-market surface the
app now also carries.

## 2. Pipeline

```
photo bytes
  → image_ops::decode       size-bound, modal-background estimate, ink mask
  → model (head 1)          chart type: candlestick / line / ohlc_bar / not_a_chart
  → extract::detect_palette two series colours, by direction family
  → extract::detect_panels  price panel + volume panel, by row projection
  → extract::read_candles   per-candle high/low/body/direction, in pixels
  → ocr + model (head 2)    price-axis numerals
  → calibrate               pixel row → price, consensus fit, or refuse
  → ChartReading            bars + quality + warnings + provenance
  → trading::scanner        metrics + setup detections
```

Only two steps are learned — chart-type classification and glyph recognition.
Everything else is deterministic measurement, because "where is the top of this
candle" should be reproducible and inspectable, not inferred.

## 3. The calibration rule

This is the design decision the whole feature rests on.

Pixel rows are not prices. Without a readable axis, the recovered series is the
true series under an unknown **affine transform** `p → a + b·p`. Rather than
invent a scale, an uncalibrated reading is published in *panel units* and only
the metrics provably invariant under that transform are computed:

| Computed without a price scale | Withheld |
|---|---|
| RSI, ADX, Bollinger position, range position, volume ratio | price, change %, ATR %, SMA/EMA distance %, MACD histogram % |

The derivation is in `ScanMetric::is_affine_invariant`, and both directions are
under test (`metrics_declared_invariant_really_are` and its converse) — if the
claim ever stops holding, uncalibrated readings become wrong rather than coarse,
so it is verified rather than asserted.

A user can supply the chart's highest and lowest price instead, either up front
or afterwards via `POST /api/chart-reader/scan`, which rescales bars the device
already holds without re-uploading the photo.

## 4. The model

Two small MLPs in one JSON file (~245 KB), `models/chart_reader_model.json`,
baked into the Docker image and pointed at by `CHART_READER_MODEL_PATH`. Without
it the endpoints return 503 — they never guess.

Trained entirely on **generated** charts (`vision::render`): randomised themes,
candle counts, hollow/filled bodies, volume panels, gridlines, legends,
watermarks, blur and sensor noise. User uploads are never used for training and
are never stored. That is a product constraint, not an implementation detail —
photographs of someone's positions are the most sensitive thing this touches.

Current holdout accuracy, measured on generated data the optimiser never saw:

| Head | Accuracy |
|---|---|
| Chart type | 91.9% (candlestick 89.8 / line 98.6 / ohlc_bar 76.5 / not_a_chart 100) |
| Axis OCR | 99.8% |

Those numbers are embedded in the model file, served by
`GET /api/chart-reader/capabilities`, and shown in the app — alongside the
caveat that generated charts are a narrower world than real screenshots, so they
are an upper bound.

Measured extraction accuracy against the renderer's ground truth: median error
**0.14%** of the visible price range, 99th percentile 2.1%.

Retrain with:

```bash
cargo run --release --bin train_chart_reader -- models/chart_reader_model.json
```

The trainer **refuses to write** a model below its accuracy gate (80% chart
type, 85% OCR). A weak model does not fail loudly in production — it produces
confident, wrong prices — so the gate belongs before the file exists.
`tests/chart_reader_model.rs` re-checks the shipped artifact against the same
floor, so a file that arrived by some other route is caught too.

## 5. Endpoints

| Route | Auth | Meter | Purpose |
|---|---|---|---|
| `POST /api/chart-reader/analyze` | JWT | `chart_reader` | Raw image bytes + hints as query params |
| `POST /api/chart-reader/scan` | JWT | `get_market_data` | Re-run every layer on bars the client holds |
| `GET /api/chart-reader/capabilities` | JWT | none | Model status, accuracy, what calibration unlocks |
| `GET /api/chart-reader/education` | **public** | none | The glossary. Static reference text with no market data in it; the app caches it so the education screen works offline |

`analyze` and `scan` also accept `account_equity` and `risk_fraction`, used
only to work the plan's sizing example. Neither is stored.

`education` is registered on the **public** router deliberately. The protected
group applies `jwt_auth_middleware` to everything in it — the same trap that
once put `/api/auth/login` behind a token — and gating a glossary would only
stop someone looking up what a shape is while they are looking at one.

Per-tier daily readings: Starter 20, Basic 60, Pro 250, Advanced 1 000,
VIP 4 000, Fund 20 000, Enterprise unlimited. The Starter allowance is
deliberately generous — this is the acquisition product, and a reader that runs
out after two photos is an advert, not a tool.

## 6. Bugs found and fixed on the way

Both were pre-existing and both were load-bearing:

* **`chart_reader` had no entry in `TierLimits`.** `get_limit` returns 0 for an
  unknown action and `check_rate_limit` treats 0 as *deny*, so the endpoint was
  rejecting every request from every tier. Any new metered action must be added
  to the struct, all seven tier literals, and `get_limit`, or its endpoint is
  dead on arrival.
* **`/api/auth/login` was on the protected router**, which applies
  `jwt_auth_middleware` to the whole group — signing in required already being
  signed in. Moved to `public_routes`; it keeps its own attempt limiter and does
  its own credential check, so nothing was loosened.

## 7. The Android apps

Both apps are built by `scripts/build_android_apks.sh` and land in
`EpochalQuant_Frontend/static/downloads/`, which the frontend serves at
`/static/downloads/` and links from `frontend/src/pages/download.rs`.

| App | Package | Size | Label |
|---|---|---|---|
| EpochalQuant Vision | `io.epochalquant.vision` | 8.2 MB | EpochalQuant Vision |
| EpochalQuant (platform) | `io.epochalquant.app` | 11 MB | EpochalQuant |

arm64-v8a, minSdk 24 (Android 7.0), debug-signed. Distinct package IDs, so the
two install side by side.

**iOS is not possible from Linux.** Apple only allows iOS apps to be built and
signed on macOS and distributed via the App Store or TestFlight, so there is no
sideloadable equivalent. The download page says this rather than leaving an
empty section.

Four things in that script are load-bearing, each because the failure is silent:

* **`--target aarch64-linux-android` is mandatory.** Without it dx picks the
  host ABI (x86_64), producing an APK that installs on an emulator and no phone.
* **The app label comes from the crate name**, so the home screen would read
  "EpochalquantVision" / "EpochalquantFrontend". The script patches
  `strings.xml` and re-assembles.
* **A FileProvider must be injected** or the camera never opens — see below.
* **`dx` must match the dioxus version exactly** (`--version '=0.7.3'`, note the
  `=`), and `~/.cargo/bin` must be on PATH because dx re-invokes itself.

### Why the camera needs a FileProvider

wry's `RustWebChromeClient.onShowFileChooser` only treats an upload as a camera
capture when the `accept` list literally contains `image/*` — a narrower
`image/jpeg,image/png,image/webp` silently falls through to the gallery picker
and `capture="environment"` is ignored. Vision therefore uses `accept="image/*"`
and validates the real format in the upload handler.

Having taken the capture path, wry builds the destination URI with
`FileProvider.getUriForFile(..., "<package>.fileprovider")`. dx's generated
manifest declares no such provider, so that throws, wry catches it, and the user
gets the gallery picker anyway. The build script injects the provider and a
`file_paths.xml`.

No CAMERA permission is declared, deliberately: handing off to the system camera
app does not require one, and declaring it would make wry demand a runtime grant
for nothing (see its `isMediaCaptureSupported`).

### Pre-existing breakages fixed to get the platform APK building

The platform Android build had been broken since someone excluded the marketing
routes from mobile without gating three references to them. All three are the
same mistake the codebase already documents in `components/mod.rs`: *a component
that names a gated route must carry the gate too.*

* `seo.rs` imported `pages::seo_landing` unconditionally — now gated, along with
  the four SEO builders that use its types (only the SSG binary calls them).
* `pricing.rs` and `support.rs` linked to `Route::BusinessRequestRoute`. Both now
  use `components::business_contact::BusinessContactLink`, which on mobile opens
  the same page on the web instead of dropping the CTA.

## 8. Deployment checklist

1. `models/chart_reader_model.json` is committed and copied by the Dockerfile.
2. `CHART_READER_MODEL_PATH` defaults to `/app/models/chart_reader_model.json`
   in the image; override only to disable (the endpoints then 503).
3. Publish images — **`git push` alone does not update production**, see
   `scripts/publish_images.sh`.
4. Verify `GET /api/chart-reader/capabilities` reports `model_available: true`
   after the deploy; if it reports false, the copy or the env var is wrong.
5. Rebuild the APKs with `./scripts/build_android_apks.sh` whenever either app
   changes, then redeploy the frontend image so `/static/downloads/` serves the
   new files.
6. Before any Play Store submission, replace the debug signing key with a real
   upload key. Android will not upgrade an installed app across a key change, so
   users who sideloaded will have to uninstall first — worth deciding early.
