# Supply Chain Risk Report — `typescript`

**Scanned:** `/home/kunhah/Code/EpochalQuant/EpochalQuant_Bot/sdks/typescript`  
**Manifests read:** `package.json`, `package-lock.json`  
**Scanned at:** 2026-08-21T23:48:26+00:00  
**Direct dependencies:** 3 (npm 3)

## Summary

- **No known advisory affects any of the 3 direct dependencies**, checked at the versions this project resolves.
- No known advisory affects any of the 101 registry-verified transitive packages at their locked versions.
- 1 of 3 dependencies carry at least one finding, 0 of which reach production.
- Weakest coverage: **Publisher concentration**, established for 2 of 3; the Coverage section lists every criterion.

## Production dependencies

Every direct dependency is declared as a development dependency, so none
of them ships in the built artifact.

## Findings

### Build-time only

Declared as development dependencies. A compromise here reaches build and CI hosts rather than users of the shipped artifact.

| Dependency | Version | Weekly downloads | Findings |
|---|---|---|---|
| `@types/node` | 20.19.41 | 348,951,646/wk | single human publisher (types) of 1 listed |

## Upstream repository and CI hygiene — OpenSSF Scorecard

These criteria describe each dependency's own repository, not the audited
project. Remediation, where any exists, is upstream.

No dependency was flagged on these criteria.

## Transitive advisories

No known advisory affects any of the 101 registry-verified packages beyond the direct set (resolved by `package-lock.json`), at the locked versions. Only advisories were checked at this depth; every other criterion in this report describes direct dependencies only.

## Informational

Measured, not flagged.

- **CI token permissions**: median 10/10 across 2 scored dependencies; 1 score below 6. Not flagged — this measures whether CI workflows declare least-privilege tokens, which tracks project maturity rather than the likelihood of malicious code being published.
- **Changes reviewed by a second person**: median 10/10 across 2 scored dependencies; 0 score below 6. Not flagged — this measures the share of recent commits reviewed by a second person, which is low for most small single-maintainer projects and largely restates publisher concentration.
- **Publish provenance**: 1 of 3 publish with build provenance.
  Without: `@types/node`, `typescript`
- **Security policy published**: 3 of 3 publish a security policy.
- **Download volume**: established for 3 of 3; median 225,722,105/week. Lowest: `vitest` (77,728,812/wk), `typescript` (225,722,105/wk), `@types/node` (348,951,646/wk).

## Coverage

What was and was not measured, per criterion.

| Criterion | Tier | Assessed | Flagged | Not assessable |
|---|---|---|---|---|
| Known advisories | A | 3/3 | 0 | 0 |
| Deprecated or yanked | A | 3/3 | 0 | 0 |
| Repository archived | A | 3/3 | 0 | 0 |
| Maintenance activity | A | 3/3 | 0 | 0 |
| Publisher concentration | B | 2/3 | 1 | 1 |
| Install-time script execution | B | 3/3 | 0 | 0 |
| Dangerous CI workflow | scorecard | 2/3 | 0 | 1 |
| CI token permissions | scorecard | 2/3 | 0 | 1 |
| Checked-in binaries | scorecard | 2/3 | 0 | 1 |
| Changes reviewed by a second person | scorecard | 2/3 | 0 | 1 |
| Publish provenance | info | 3/3 | 0 | 0 |
| Security policy published | info | 3/3 | 0 | 0 |
| Download volume | info | 3/3 | 0 | 0 |

## Not assessable

**Checked-in binaries**

- 1 dependency — OpenSSF Scorecard has no report for this repository: `vitest`

**Changes reviewed by a second person**

- 1 dependency — OpenSSF Scorecard has no report for this repository: `vitest`

**Dangerous CI workflow**

- 1 dependency — OpenSSF Scorecard has no report for this repository: `vitest`

**Publisher concentration**

- 1 dependency — publishes from CI with provenance, so the effective publisher set is whoever can merge to the release branch — not externally observable: `vitest`

**CI token permissions**

- 1 dependency — OpenSSF Scorecard has no report for this repository: `vitest`

## Method and caveats

- Optional tooling detected: npm. Not installed, so not used: bundler-audit, cargo-audit, osv-scanner, pip-audit.
- Every criterion except advisories applies to direct dependencies only. The 101 registry-verified packages resolved by package-lock.json were checked for known advisories at their locked versions, and for nothing else.
- HTTP sources: 2 fetched, 18 served from cache (oldest 0.4h old), 0 refetched as stale, 0 unavailable offline, 0 errors.
