# EpochalQuant Vision

A free mobile app that reads a **price series** out of a photo of a chart, then
runs the platform's own market scanner over it.

The app-store chart readers this competes with return a label — "Head and
Shoulders, 87% confidence" — and stop. That number cannot be checked, replayed
or backtested, because there is no data behind it. This one recovers the bars
(open, high, low, close, relative volume) and hands them to the same
`trading::scanner` engine that runs against live exchange klines, so every
figure a user sees was computed by the same code as everything else on the
platform, and the data it came from can be exported as CSV.

## What it does

1. Take a photo or pick a screenshot.
2. The image is uploaded once to `POST /api/chart-reader/analyze`.
3. The backend classifies the chart, measures the candles, reads the price axis,
   and runs four layers over the recovered series: the indicator panel, the
   pattern layer, a rules-based trade plan, and the glossary for every label it
   used.
4. The app shows a quality score and specific warnings first, then the plan and
   where it would be wrong, then the structure behind it, then the raw bars.

### The screens

| Screen | What it holds |
|---|---|
| **Read** | Camera and gallery capture, plus the optional price bounds |
| **Result** | Quality, the trade plan and its checks, market structure, 22 chart patterns, 27 candlestick formations, support and resistance, trendlines, indicators, the measured bars |
| **Markets** | Forty-plus live analytics tools — heatmaps, funding, open interest, order flow, liquidation maps, positioning, cross-venue comparison, briefings |
| **News** | Headlines from public feeds, matched to an asset by the words in them, each scored for the tone of its wording |
| **Learn** | The glossary: every term, how it is measured here, what it is not, and how it usually fails |
| **Account** | Language, watchlist, plan, model accuracy, privacy, server |

### Patterns without a confidence percentage

The app-store readers return "Head and Shoulders, 87%". This one returns the
shape's **fit error** — the worst anchor's deviation from the ideal, as a
percentage of the pattern's own height — its symmetry, its anchor points, its
trigger, its invalidation, its measured move, and a sentence saying what would
falsify it. Those can be checked. A confidence number cannot.

The detection tolerances are fractions of the chart's own high–low range rather
than of price, which is what makes them work on an uncalibrated photo: the same
shapes are found with and without a price scale, and the backend has a property
test that pushes a series through an arbitrary `p → a + b·p` and requires
identical output.

### A plan that can say no

The result screen shows a bias, an entry, a stop, targets and a reward-to-risk
ratio — and **"stand aside"** whenever the observations disagree, no level
defines a stop, the stop would sit inside the chart's ordinary noise, or the
best target is worse than 1:1. Every plan lists the checks it passed or failed
and the evidence that pointed the other way, on the same card. Selection is the
failure mode of chart reading, and the cheapest defence is keeping the
disconfirming case on screen.

### Four languages, resolved on the device

English, Spanish, French and Portuguese. Labels, pattern names, statuses and
verdicts are translated on the phone from the stable keys the API sends, so the
choice never leaves the device and the app works offline for anything already
fetched. The computed sentences the backend writes about a chart arrive in
English, because machine-translating a statement about somebody's money is not
something this app will do — the app rebuilds the ones it can from typed
fields, and shows the rest verbatim.

## Four things it refuses to do

**It never stores a photo.** The image is read into memory, uploaded, and
dropped. The server decodes it, measures it, and discards it — nothing is
written to a database, a disk, or a log line. On-device history keeps results
only. The models are never fitted on user uploads; the training corpus is
generated (see `EpochalQuant_Bot/src/vision/render.rs`).

**It never invents a price.** Pixel rows are not prices. When the backend cannot
establish a price scale — it could not read the axis, and the user did not type
the chart's high and low — the reading is published in *panel units* and only
the indicators that are provably invariant to that choice are computed: RSI,
ADX, Bollinger position, range position, volume ratio. The rest are shown as
unavailable **with the reason**, rather than quoted off arbitrary units. The
derivation is in `ScanMetric::is_affine_invariant`.

**It never reports a conclusion without its uncertainty.** Quality score,
calibration provenance (how many axis labels agreed, worst fit error), clipped
bars, irregular candle spacing and unresolved candle colours are all on the
result screen, above the numbers rather than below them.

**It never shows a tone score without its error rate.** The news screen scores
each headline's wording and puts the measured accuracy on the same screen:
88% right when it commits, on a corpus written before the lexicon was tuned,
with three wrong-direction calls in forty. `unclear` is a badge too — the
classifier declines about two headlines in five rather than guessing — and the
terms behind every score are listed under it. A tone label without its error
rate is what makes this feature category misleading.

**It never renders a model as a measurement.** The Markets screen tags every
tool `observed`, `derived` or `modelled`, and a modelled result — the
liquidation map, the cascade simulator — opens behind a banner saying so, with
its assumptions listed. No venue publishes where positions liquidate.

## Calibrating after the fact

The most common way to get a half-useful reading is to skip the price boxes.
The result screen offers them again, and applying them calls
`POST /api/chart-reader/scan` with the bars the device already holds — the photo
is not uploaded a second time and it does not cost another daily reading.

That works because the missing information is exactly an affine transform of
price, which is why the invariant metrics do not change when it is applied and
the scale-dependent ones become computable.

## Building

```bash
cargo test                       # library logic — no GUI toolchain needed
cargo run                        # desktop, for development

# Android APK, from the repository root. Also rebuilds the platform client and
# drops both where the download page serves them.
../scripts/build_android_apks.sh vision
```

Use the script rather than calling `dx` directly. A bare
`dx build --platform android` produces an APK that looks fine and does not work:
it targets the host ABI (x86_64, so it installs on no phone), labels itself
"EpochalquantVision" on the home screen, and ships without the FileProvider that
the camera capture path needs. The script fixes all three and then verifies the
result with `aapt2` and `apksigner` instead of trusting it.

**iOS is not available.** Apple only allows iOS apps to be built and signed on
macOS and shipped through the App Store or TestFlight, so there is no
sideloadable build. The web app works on iOS Safari in the meantime.

The crate is split into a **library** (API client, formatting, history,
settings) and a **binary** (the Dioxus UI). All the logic and all the tests live
in the library, so `cargo test` links none of the webview stack and runs on a
headless machine.

The desktop binary links GTK, WebKit and `libxdo` (via `dioxus-desktop`). On a
Linux box without them, `cargo check` and `cargo test` still pass but
`cargo run` will fail at link time — install `libxdo-dev`, `libwebkit2gtk-4.1-dev`
and `libgtk-3-dev`, or build for Android, which does not use them.

Android needs the SDK + NDK (`ANDROID_HOME`, `ANDROID_NDK_HOME`), a JDK **17 or
21** (not the newest — the Android Gradle Plugin rejects unknown toolchains), the
`aarch64-linux-android` rust target, and `dx` at exactly the dioxus version:
`cargo install dioxus-cli --version '=0.7.3' --locked`.

## Configuration

| Variable | Purpose |
| --- | --- |
| `EPOCHALQUANT_VISION_API_URL` | API root at first run. Defaults to `https://epochalquant.trading`. Users can also change it under Account → Server. |

The Markets screen builds its menu from `GET /api/market/capabilities`, so the
tools it offers are whatever the deployment actually serves — an installed app
cannot be updated in step with a backend, and a hard-coded list of forty tool
names is wrong within a release or two. The app still checks every path it is
handed: a path that arrived over the network is not a path the app chose.

The server side needs `CHART_READER_MODEL_PATH` pointing at a trained model, or
every reading returns 503 rather than a guess. See
`EpochalQuant_Bot/src/vision/` for the reader, and
`cargo run --release --bin train_chart_reader` to produce a model.

## On-device storage

Everything the app keeps is under one directory in the app sandbox, written by
`src/storage.rs`:

| File | Contents |
| --- | --- |
| `session.json` | Sign-in token. Removed by "Sign out". |
| `settings.json` | API base URL, language, watchlist, preferred venue and interval. |
| `readings.json` | Last 50 results — numbers, patterns and plans only, no images. Removed by "Delete all readings". |
| `last_reading.csv` | Written only when the user taps Export. |
