#!/usr/bin/env bash
#
# Build the two Android APKs and drop them where the download page serves them.
#
#   ./scripts/build_android_apks.sh            # both apps
#   ./scripts/build_android_apks.sh vision     # just the chart reader
#   ./scripts/build_android_apks.sh platform   # just the trading client
#
# Output lands in EpochalQuant_Frontend/static/downloads/, which the frontend
# serves at /static/downloads/ and frontend/src/pages/download.rs links to. The
# filenames there are hard-coded, so if you rename anything here, change that
# file too.
#
# ---------------------------------------------------------------------------
# What you need installed
# ---------------------------------------------------------------------------
#   * Android SDK with platform-tools and build-tools  (ANDROID_HOME)
#   * Android NDK                                      (ANDROID_NDK_HOME)
#   * A JDK with a compiler, version 17 or 21 (JAVA_HOME)
#
#     Not the newest one you have. The Android Gradle Plugin rejects toolchains
#     it does not recognise, and a JRE-only install fails the same way with a
#     confusing message:
#       "Toolchain installation '...' does not provide the required
#        capabilities: [JAVA_COMPILER]"
#     If you hit that, point JAVA_HOME at a real JDK 21 and try again.
#   * rustup target: aarch64-linux-android
#   * dx, the Dioxus CLI, at EXACTLY the dioxus dependency's version:
#         cargo install dioxus-cli --version '=0.7.3' --locked
#
#     Note the `=`. Without it cargo reads "0.7.3" as the range ^0.7.3 and
#     installs the newest 0.7.x, and dx then refuses to build:
#       "dx and dioxus versions are incompatible! dx 0.7.9, dioxus 0.7.3".
#     dx also re-invokes itself by name, so ~/.cargo/bin must be on PATH —
#     otherwise it panics with "can't find dx" partway through the build.
#
# ---------------------------------------------------------------------------
# Signing
# ---------------------------------------------------------------------------
# dx signs with the Android debug keystore (~/.android/debug.keystore). That is
# fine for sideloading and is what the download page tells users.
#
# It is NOT fine for the Play Store, and it has one consequence worth knowing:
# Android refuses to upgrade an installed app when the signing key changes, so
# the first release-signed build will not install over a debug-signed one —
# users will have to uninstall first. Decide on a real upload key before this
# gets popular, not after.
#
# ---------------------------------------------------------------------------
# ABI coverage
# ---------------------------------------------------------------------------
# arm64-v8a only, on purpose. It covers every 64-bit ARM phone, which is
# essentially all of them since ~2016. Adding armeabi-v7a (32-bit) and x86_64
# (emulators) would roughly triple build time and APK count for a slice of
# devices that cannot comfortably run a webview app anyway. If you do need them,
# add the rustup targets and the matching NDK wrapper scripts, then extend
# ANDROID_TARGETS below.

set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${ROOT_DIR}/EpochalQuant_Frontend/static/downloads"
RUST_TARGET="aarch64-linux-android"

# dx shells out to itself during an Android build, so it has to be resolvable
# by name — pointing at it with an absolute path is not enough.
export PATH="${HOME}/.cargo/bin:${PATH}"
DX="${DX:-dx}"
if ! command -v "${DX}" >/dev/null 2>&1; then
  echo "dx (Dioxus CLI) not found on PATH." >&2
  echo "  cargo install dioxus-cli --version '=0.7.3' --locked" >&2
  exit 1
fi

# Version skew here fails late and confusingly, so check it up front.
DX_VERSION="$("${DX}" --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -n 1)"
DIOXUS_VERSION="0.7.3"
if [[ "${DX_VERSION}" != "${DIOXUS_VERSION}" ]]; then
  echo "dx ${DX_VERSION} does not match the dioxus dependency ${DIOXUS_VERSION}." >&2
  echo "  cargo install dioxus-cli --version '=${DIOXUS_VERSION}' --locked --force" >&2
  exit 1
fi

for var in ANDROID_HOME ANDROID_NDK_HOME; do
  if [[ -z "${!var:-}" ]]; then
    echo "${var} is not set. Point it at your Android SDK / NDK." >&2
    exit 1
  fi
done

# Pick a JDK that can actually compile. The system default is often a JRE, or a
# Java too new for the Android Gradle Plugin, and Gradle's error for both is
# opaque enough to be worth pre-empting.
if [[ -z "${JAVA_HOME:-}" || ! -x "${JAVA_HOME}/bin/javac" ]]; then
  for candidate in /usr/lib/jvm/java-21-openjdk /usr/lib/jvm/java-17-openjdk \
                   /usr/lib/jvm/temurin-21-jdk /usr/lib/jvm/temurin-17-jdk; do
    if [[ -x "${candidate}/bin/javac" ]]; then
      export JAVA_HOME="${candidate}"
      break
    fi
  done
fi
if [[ -z "${JAVA_HOME:-}" || ! -x "${JAVA_HOME}/bin/javac" ]]; then
  echo "No JDK with a compiler found. Install JDK 21 and set JAVA_HOME." >&2
  exit 1
fi
export PATH="${JAVA_HOME}/bin:${PATH}"
echo "Using JDK: ${JAVA_HOME}"

if ! rustup target list --installed | grep -qx "${RUST_TARGET}"; then
  echo "Missing rust target ${RUST_TARGET}. Install it with:" >&2
  echo "  rustup target add ${RUST_TARGET}" >&2
  exit 1
fi

mkdir -p "${OUT_DIR}"

# Locate the gradle project dx generated for the RELEASE build.
#
# Being specific matters: dx keeps a parallel `debug/` tree, and a loose search
# happily returns that one. Doing so silently packages the debug build — six
# times the size, wrong label — while reporting success.
find_gradle_dir() {
  local crate_dir="$1"
  find "${crate_dir}/target/dx" -type d -path "*/release/android/app" \
    -not -path "*/debug/*" 2>/dev/null | head -n 1
}

# The APK belonging to that specific gradle project — not the newest APK
# anywhere under target/.
find_apk() {
  local gradle_dir="$1"
  find "${gradle_dir}/app/build/outputs/apk" -name "*.apk" 2>/dev/null \
    | sort | head -n 1
}

build_one() {
  # app_name is what shows under the icon on the phone, so it is passed
  # separately rather than reusing the console heading.
  local app_name="$1" crate_dir="$2" out_name="$3"
  shift 3
  local extra_args=("$@")

  echo
  echo "=== ${app_name} ==============================================="
  pushd "${crate_dir}" >/dev/null

  # --target is not optional. Without it dx picks the host-matching ABI
  # (x86_64 on a PC), and the APK installs on an emulator but not on any real
  # phone. Verified below rather than trusted.
  "${DX}" build --release --platform android --target "${RUST_TARGET}" "${extra_args[@]}"

  # dx derives the Android app label from the CRATE name, so the home-screen
  # icon reads "EpochalquantVision" / "EpochalquantFrontend" unless we fix it.
  # Patch the generated string resource and re-assemble through the gradle
  # project dx just produced — cheap, since the native library is already built.
  local gradle_dir
  gradle_dir="$(find_gradle_dir "${crate_dir}")"
  if [[ -z "${gradle_dir}" ]]; then
    echo "No release android gradle project found under ${crate_dir}/target/dx." >&2
    popd >/dev/null
    return 1
  fi
  if [[ -f "${gradle_dir}/app/src/main/res/values/strings.xml" ]]; then
    sed -i "s|<string name=\"app_name\">.*</string>|<string name=\"app_name\">${app_name}</string>|" \
      "${gradle_dir}/app/src/main/res/values/strings.xml"

    # Drop native libraries for any ABI we did not just build. dx leaves the
    # previous run's .so behind, so switching target silently produces a fatter
    # APK carrying a stale library — which still installs, so nothing complains.
    local keep_abi="arm64-v8a"
    if [[ -d "${gradle_dir}/app/src/main/jniLibs" ]]; then
      find "${gradle_dir}/app/src/main/jniLibs" -mindepth 1 -maxdepth 1 -type d \
        ! -name "${keep_abi}" -exec rm -rf {} + 2>/dev/null || true
    fi

    # Declare a FileProvider so "take a photo" actually opens the camera.
    #
    # wry's WebChromeClient handles <input type="file" capture accept="image/*">
    # by launching ACTION_IMAGE_CAPTURE and handing the camera app a destination
    # URI built with FileProvider.getUriForFile(..., "<package>.fileprovider").
    # dx's generated manifest declares no such provider, so that call throws,
    # wry catches it, and the user silently gets the gallery picker instead of a
    # camera. Nothing logs an error the user can see.
    #
    # Injected here because dx regenerates the manifest on every build. No
    # CAMERA permission is added on purpose: handing off to the system camera
    # app does not need one, and declaring it would make wry demand a runtime
    # grant for nothing (see its `isMediaCaptureSupported`).
    local manifest="${gradle_dir}/app/src/main/AndroidManifest.xml"
    if [[ -f "${manifest}" ]] && ! grep -q "androidx.core.content.FileProvider" "${manifest}"; then
      mkdir -p "${gradle_dir}/app/src/main/res/xml"
      cat > "${gradle_dir}/app/src/main/res/xml/file_paths.xml" <<'XML'
<?xml version="1.0" encoding="utf-8"?>
<paths>
    <!-- Matches getExternalFilesDir(DIRECTORY_PICTURES), where wry writes the
         temporary capture file. App-private, so nothing else can read it. -->
    <external-files-path name="captures" path="Pictures" />
</paths>
XML
      python3 - "${manifest}" <<'PYEOF'
import re, sys
path = sys.argv[1]
xml = open(path).read()
provider = """        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="${applicationId}.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data
                android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/file_paths" />
        </provider>
"""
xml = xml.replace("    </application>", provider + "    </application>", 1)
open(path, "w").write(xml)
PYEOF
      echo "-> injected FileProvider for camera capture"
    fi

    # Strip the native library.
    #
    # dx builds under its own `android-release` cargo profile, which does not
    # inherit the workspace profile's `strip`, so libmain.so ships with full
    # debug symbols — 248 MB uncompressed for the platform client, a 66 MB APK
    # instead of a 9 MB one. Nothing warns about this; the APK just quietly
    # becomes something nobody wants to download over mobile data.
    local strip_tool
    strip_tool="$(ls -1 "${ANDROID_NDK_HOME}"/toolchains/llvm/prebuilt/*/bin/llvm-strip 2>/dev/null | head -n 1 || true)"
    # The library name varies between dx versions and profiles
    # (libmain.so / libdioxusmain.so), so strip whatever is there.
    if [[ -n "${strip_tool}" ]]; then
      local so_path
      for so_path in "${gradle_dir}/app/src/main/jniLibs/${keep_abi}"/*.so; do
        [[ -f "${so_path}" ]] || continue
        local before after
        before="$(du -h "${so_path}" | cut -f1)"
        "${strip_tool}" --strip-all "${so_path}" 2>/dev/null || true
        after="$(du -h "${so_path}" | cut -f1)"
        echo "-> stripped $(basename "${so_path}"): ${before} -> ${after}"
      done
    fi

    (cd "${gradle_dir}" && ./gradlew assembleDebug -q)
  fi

  local apk
  apk="$(find_apk "${gradle_dir}")"
  if [[ -z "${apk}" ]]; then
    echo "dx reported success but no .apk was found under ${crate_dir}/target." >&2
    popd >/dev/null
    return 1
  fi

  cp "${apk}" "${OUT_DIR}/${out_name}"
  popd >/dev/null

  echo "-> ${OUT_DIR}/${out_name} ($(du -h "${OUT_DIR}/${out_name}" | cut -f1))"

  # Verify the ABI. This is the failure that costs a user the most time: an
  # x86_64 APK downloads, installs on nothing, and gives no useful error.
  local aapt2
  aapt2="$(ls -1 "${ANDROID_HOME}"/build-tools/*/aapt2 2>/dev/null | sort | tail -n 1 || true)"
  if [[ -n "${aapt2}" ]]; then
    local badging
    badging="$("${aapt2}" dump badging "${OUT_DIR}/${out_name}" 2>/dev/null || true)"
    local native
    native="$(grep -oE "native-code: .*" <<<"${badging}" || echo "native-code: (none)")"
    echo "-> ${native}"
    if ! grep -q "arm64-v8a" <<<"${native}"; then
      echo "-> ERROR: ${out_name} does not contain an arm64-v8a library; it will not run on a phone." >&2
      return 1
    fi
    echo "-> $(grep -oE "application-label:.*" <<<"${badging}" | head -n 1)"
  fi

  # Verify rather than assume: a corrupt or unsigned APK installs nowhere, and
  # finding that out from a user is the expensive way.
  local apksigner
  apksigner="$(ls -1 "${ANDROID_HOME}"/build-tools/*/apksigner 2>/dev/null | sort | tail -n 1 || true)"
  if [[ -n "${apksigner}" ]]; then
    if "${apksigner}" verify --print-certs "${OUT_DIR}/${out_name}" 2>/dev/null | grep -q "certificate DN"; then
      echo "-> signature OK"
    else
      echo "-> WARNING: ${out_name} failed signature verification" >&2
    fi
  fi
}

targets=("${@:-both}")
want_vision=false
want_platform=false
case "${targets[0]}" in
  both) want_vision=true; want_platform=true ;;
  vision) want_vision=true ;;
  platform) want_platform=true ;;
  *) echo "usage: $0 [both|vision|platform]" >&2; exit 2 ;;
esac

if [[ "${want_vision}" == true ]]; then
  build_one "EpochalQuant Vision" \
    "${ROOT_DIR}/EpochalQuant_Vision" \
    "epochalquant-vision-android-arm64.apk"
fi

if [[ "${want_platform}" == true ]]; then
  # The frontend is a workspace; the app crate has to be named explicitly, and
  # the mobile feature selects the phone entry point over the desktop one.
  build_one "EpochalQuant" \
    "${ROOT_DIR}/EpochalQuant_Frontend" \
    "epochalquant-android-arm64.apk" \
    --package epochalquant_frontend --features mobile
fi

echo
echo "Done. Files in ${OUT_DIR}:"
ls -lh "${OUT_DIR}"/*.apk
echo
echo "These are served at /static/downloads/ and linked from"
echo "frontend/src/pages/download.rs. Rebuild and redeploy the frontend image"
echo "to publish them — a git push alone does not update production."
