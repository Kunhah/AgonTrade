# Supply Chain Risk Audit

**Audited and remediated:** 2026-08-21 · **Scope:** all eight lockfiles in this workspace plus
the two published SDKs.

## Method

Two toolchains were run, because no single one covers this workspace.

- **Trail of Bits `supply-chain-risk-auditor`** (`github.com/trailofbits/skills`) measured the
  npm and PyPI SDKs: version-matched advisories, abandonment, publisher concentration,
  install-time script execution, and OpenSSF Scorecard hygiene. The skill parses npm, PyPI and
  Go only, and declines Cargo by design, so it does not reach the product itself.
- **`cargo audit` (RustSec) and the OSV batch API** measured the Rust side, which is where the
  product lives. Running both was not redundant: RustSec does not carry the GitHub advisories
  for `openssl` or `jsonwebtoken`, and OSV does. Five high-severity `openssl` findings and one
  authentication-bypass finding reached this report only because the second tool ran.

Nothing from the dependency set was installed, built or executed during the measuring phase —
only registry, advisory and repository metadata was read. The workspace's own code was
compiled afterwards to verify the remediation.

Raw artifacts are committed under `docs/supply-chain-audit/`: `cargo/*.json` per lockfile, and
`findings.json` plus `report.md` per SDK. Every figure here is traceable to one of them and
regenerable with the commands in [Reproducing](#reproducing).

## Result

| Measure | Before | After |
|---|---|---|
| Rust: distinct (advisory, crate) vulnerabilities | 27 | **12** |
| Rust: crate-versions flagged across all lockfiles | 151 | **89** |
| Rust: crates yanked from crates.io | 2 | **0** |
| Rust: unmaintained crates | 25 | **23** |
| npm SDK: advisories (direct + transitive) | 9 | **0** |
| PyPI SDK: advisories | 0, unlockable | **0, lockfile-verified** |

Every remaining item is either blocked upstream or a deliberate no-change with the reason
recorded below. Nothing was left undone silently.

### Verification

All eight Rust targets compile clean after the changes (`cargo check --all-targets`; the
frontend additionally checked for `wasm32-unknown-unknown` with `--no-default-features
--features web`):

`EpochalQuant_Agent`, `EpochalQuant_Arbitrage`, `EpochalQuant_Bot`, `EpochalQuant_Discord`,
`EpochalQuant_Frontend` (backend and wasm), `EpochalQuant_Telegram`, `EpochalQuant_Vision`.

The TypeScript SDK passes 26 of 26 tests and typechecks clean on the upgraded toolchain. The
Python SDK passes 36 of 36 tests against the newly committed lockfile.

## What was changed

### Lockfile updates, no manifest edit

Semver-compatible resolution moves across six repositories. These cannot change a public API
by definition, and the compile check confirms it. Cleared, among others: `rustls-webpki` to
0.103.15 on every pin that could cross, `quinn-proto` to 0.11.17, `h2` 0.4.x to 0.4.18,
`postgres-protocol` to 0.6.12, `crossbeam-epoch` to 0.9.20, `bytes` to 1.12.1, `rkyv` 0.7.45
to 0.7.46, `event-listener` to 5.4.2, `memmap2` 0.9.x to 0.9.11, `time` to 0.3.55, `anyhow`
to 1.0.104, and `aws-lc-sys` to 0.44.0.

Both yanked pins are gone: `spin` 0.9.8 to 0.9.9, and `lz4_flex` 0.11.5 to 0.11.6 — the
latter also clearing RUSTSEC-2026-0041. A yanked version installs from an existing lockfile
but will not survive a clean re-resolve, so this removes a latent build failure as well as an
advisory.

### `openssl` 0.10.73 / 0.10.76 → 0.10.81 — Bot, Discord, Frontend, Telegram

Five advisories rated high: an incorrect bounds assertion in AES key handling, an
out-of-bounds write in `MdCtxRef::digest_final`, an unchecked callback length in PSK and
cookie paths, a `Deriver::derive` defect, and undefined behavior in `X509Ref::ocsp_resp`.
`native-tls` resolves to OpenSSL on Linux, which places this crate on the venue WebSocket path
in the Bot. `cargo audit` reported none of these; the OSV scan did.

### `jsonwebtoken` 9 → 10.4.0 — Arbitrage

GHSA-h395-gr6q-cpjc is a type confusion leading to potential authentication bypass, fixed in
10.3.0. `EpochalQuant_Arbitrage/security/auth.rs` — compiled into the crate through a `#[path]`
module in `src/lib.rs` — verifies EdDSA access tokens on the fund-moving endpoints, so this sat
on the service's own authentication path rather than in a transitive corner.

The Bot and Frontend already declared 10.3.0 and use an identical call shape
(`DecodingKey::from_ed_pem`, `Validation::new(Algorithm::EdDSA)`, `decode::<T>`), so the
manifest was aligned to theirs, including the `rust_crypto` feature. The remaining
`jsonwebtoken` 8.3.0 in those two lockfiles belongs to `ethers-providers` and is not reachable
from the platform's own token verification.

### `dotenv` → `dotenvy` — Bot, Discord, Telegram

`dotenv` is unmaintained (RUSTSEC-2021-0141). `dotenvy` is its maintained fork with an
identical `dotenv()` signature, and the Frontend and Agent already used it, so this converged
the workspace on one crate rather than introducing a new one. Three manifests and six call
sites changed.

### `async-std` removed — Frontend

`async-std` is discontinued (RUSTSEC-2025-0052). It was declared in
`EpochalQuant_Frontend/frontend/Cargo.toml` and referenced nowhere in the source, so it was
deleted outright. Resolution dropped thirteen crates with it, including `async-io`, `polling`
and `blocking`.

### TypeScript SDK: `vitest` ^1.4.0 → ^3.2.6 (resolved 3.2.7)

GHSA-5xrq-8626-4rwp, rated critical, permits arbitrary file read and execution while the
Vitest UI server is listening. The upgrade also carried `vite` to 7.3.6, `esbuild` to 0.28.2,
`postcss` to 8.5.26 and `nanoid` to 3.3.18, clearing all eight transitive advisories in one
move. Version 3.2.6 was chosen over 4.x because the package declares `engines.node >= 18` and
vitest 4 requires Node 20.19 or newer.

### Python SDK: `uv.lock` committed

The SDK previously had no lockfile, so its clean verdict was measured against each package's
latest release rather than against what installs, and its transitive tree was not examined at
all. The lockfile resolves 17 packages; the re-run checked 13 transitive packages and found no
advisory. This closed a coverage gap rather than a vulnerability.

## What was deliberately not changed

### `bincode` 1.3 stays — Bot

Unmaintained (RUSTSEC-2025-0141), and bincode 2.x is an API break. Two call sites use it, both
`bincode::serialize` on a Solana transaction, where the encoding is dictated by the Solana wire
format. Twenty-six `solana-*` crates pull bincode 1.x transitively regardless, so migrating the
direct dependency would not remove the crate from the tree and would risk a format mismatch on
the on-chain signing path. It is the only unmaintained crate still declared directly; the other
twenty-two are transitive.

### `rsa` RUSTSEC-2023-0071 has no fixed version

The Marvin timing sidechannel affects rsa 0.9.10 in Arbitrage, Bot and Frontend, and upstream
has published no patched release. The crate arrives through `sqlx-mysql`, compiled but unused
since all three services configure Postgres only, and through `jsonwebtoken`, which uses RSA
for signature verification rather than the PKCS#1 v1.5 decryption the attack targets. No action
is available; the finding will persist until upstream ships a fix.

### `lettre` RUSTSEC-2026-0141 did not apply to this configuration

Rated critical — TLS hostname verification disabled — but only under the Boring TLS backend.
`EpochalQuant_Frontend/backend/Cargo.toml:49` declares `default-features = false` with
`tokio1-rustls-tls`, so Boring is not compiled in. The crate was still moved to 0.11.23 to keep
the lockfile clean; this closed a report line, not an exposure.

### `ammonia` RUSTSEC-2026-0213 did not apply to this configuration

The XSS requires the SVG `animate` or `set` tags, which ammonia does not allow by default. Both
call sites — `blog.rs:323` and `announcements.rs:591` — use `Builder::default()`, and no
`add_tags` call widening the allowlist exists in the frontend. Moved to 4.1.4 on the same
reasoning as `lettre`.

## What remains, and why

Twelve distinct crate vulnerabilities survive. Each is blocked by a dependency this workspace
does not control.

| Crate | Blocked by | Cost to clear |
|---|---|---|
| `rustls-webpki` 0.101.7, 0.102.8 (4 advisories) | `rustls` 0.22.x, pinned by `serenity` 0.12.5 via `tokio-tungstenite` 0.21 | Upstream `serenity` release built on `rustls` 0.23; 0.12.5 is the latest published |
| `h2` 0.3.27 | `hyper` 0.14 in a transitive parent | A `hyper` 0.14 → 1.x migration upstream |
| `rkyv` 0.7.46 (RUSTSEC-2026-0235) | fix is 0.8.17, a major bump | Upstream parents must move to rkyv 0.8 |
| `ed25519-dalek` 1.0.1, `curve25519-dalek` 3.2.x | the Solana crate versions | A Solana SDK bump governs both |
| `ring` 0.16.20 | older `rustls` majors | Clears with the `rustls-webpki` chain above |
| `quick-xml` 0.37.5 (2 advisories) | fix is 0.41.0, a major bump | Upstream parent must move |
| `rsa` 0.9.10 | no fixed release exists | Nothing available |

Twenty-three unmaintained crates remain, twenty-two of them transitive. The largest block is
the nine retired gtk-rs GTK3 bindings in Frontend and Vision, which reach the desktop shell
rather than the trading path. Unmaintained is a forward-looking signal — no future advisory
will be fixed upstream — not a present defect.

The `Frontend/solana_program` lockfile was not improved: all fifteen of its flagged
crate-versions are governed by Solana and Anchor pins.

## Coverage

| Target | Ecosystem | Packages resolved | Tool |
|---|---|---|---|
| EpochalQuant_Bot | crates.io | 1023 | cargo audit + OSV |
| EpochalQuant_Frontend | crates.io | 883 | cargo audit + OSV |
| EpochalQuant_Vision | crates.io | 511 | cargo audit + OSV |
| EpochalQuant_Telegram | crates.io | 442 | cargo audit + OSV |
| EpochalQuant_Frontend/solana_program | crates.io | 412 | cargo audit + OSV |
| EpochalQuant_Discord | crates.io | 411 | cargo audit + OSV |
| EpochalQuant_Arbitrage | crates.io | 398 | cargo audit + OSV |
| EpochalQuant_Agent | crates.io | 208 | cargo audit + OSV |
| sdks/typescript | npm | 3 direct + 101 transitive | ToB collector |
| sdks/python | PyPI | 3 direct + 13 transitive | ToB collector |

Limits that bound every claim above:

- PyPI publishes no upload ACL and disables download counters, so publisher concentration,
  publish provenance and download volume are structurally unassessable for the Python SDK.
  Those rows state what cannot be known, not what is wrong.
- On the npm side, `vitest` publishes from CI with provenance, which makes its effective
  publisher set whoever can merge to its release branch — not externally observable, and
  recorded as unassessable rather than clean.
- Every criterion except advisories applies to direct dependencies. Transitive packages were
  checked for known advisories only.
- Absence from this report means a dependency was measured against these criteria and not
  flagged. It is not an endorsement.

## Unrelated change made to complete verification

`EpochalQuant_Bot/src/bin/cross_sectional_reversal.rs` did not compile before this audit: at
line 41 `equity` and `peak` were inferred as an ambiguous `{float}`, so `peak.max(equity)`
failed with E0689. The file is untracked and the defect is local type inference, independent of
any dependency, but the failure aborted the Bot build and blocked verification of the remaining
targets. Both bindings were annotated `f64`, matching the enclosing `fn stats(xs: &[f64]) ->
(f64, f64, f64)` and the already-annotated `dd`. This is outside the audit's scope and is
recorded here so it is not mistaken for a remediation.

## Reproducing

```sh
# Rust — per lockfile
cargo install cargo-audit --locked
for lock in $(find . -maxdepth 3 -name Cargo.lock -not -path '*/target/*'); do
  cargo audit --file "$lock" --json > "audit-$(echo "$lock" | tr / _).json"
done

# SDKs — Trail of Bits collector
git clone --depth 1 https://github.com/trailofbits/skills.git
S=skills/plugins/supply-chain-risk-auditor/skills/supply-chain-risk-auditor/scripts
uv run $S/collect.py EpochalQuant_Bot/sdks/typescript --json ts-findings.json
uv run $S/render.py ts-findings.json --out ts-report.md
uv run $S/collect.py EpochalQuant_Bot/sdks/python --json py-findings.json
uv run $S/render.py py-findings.json --out py-report.md
```

`gh auth login` is required before the collector runs; unauthenticated GitHub allows 60
requests per hour against 5,000, and repository criteria come back unassessable without it.

`cargo audit` alone is not sufficient for this workspace. The OSV batch API
(`https://api.osv.dev/v1/querybatch`, ecosystem `crates.io`) must be queried over the same
lockfiles to surface GitHub-sourced advisories that RustSec does not carry.
