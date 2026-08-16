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
   and runs the scanner over the recovered series.
4. The app shows a quality score and specific warnings first, then the
   indicators, then the setup detections, then the bars themselves.

## Three things it refuses to do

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
| `settings.json` | API base URL. |
| `readings.json` | Last 50 results — numbers only, no images. Removed by "Delete all readings". |
| `last_reading.csv` | Written only when the user taps Export. |
