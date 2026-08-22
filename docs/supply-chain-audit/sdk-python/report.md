# Supply Chain Risk Report — `python`

**Scanned:** `/home/kunhah/Code/EpochalQuant/EpochalQuant_Bot/sdks/python`  
**Manifests read:** `pyproject.toml`, `uv.lock`  
**Scanned at:** 2026-08-21T23:48:27+00:00  
**Direct dependencies:** 3 (PyPI 3)

## Summary

- **No known advisory affects any of the 3 direct dependencies**, checked at the versions this project resolves.
- No known advisory affects any of the 13 registry-verified transitive packages at their locked versions.
- 0 of 3 dependencies carry at least one finding, 0 of which reach production.
- Weakest coverage: **Install-time script execution**, established for 0 of 3; the Coverage section lists every criterion.

## Production dependencies

1 dependency is declared as runtime dependencies and ship in the built artifact. Advisory status is given for every one, clean or not.

| Dependency | Version | Advisories | Other findings |
|---|---|---|---|
| `httpx` | 0.28.1 | none known | — |

## Findings

No dependency was flagged on these criteria.

## Upstream repository and CI hygiene — OpenSSF Scorecard

These criteria describe each dependency's own repository, not the audited
project. Remediation, where any exists, is upstream.

No dependency was flagged on these criteria.

## Transitive advisories

No known advisory affects any of the 13 registry-verified packages beyond the direct set (resolved by `uv.lock`), at the locked versions. Only advisories were checked at this depth; every other criterion in this report describes direct dependencies only.

## Informational

Measured, not flagged.

- **CI token permissions**: median 0/10 across 3 scored dependencies; 2 score below 6. Not flagged — this measures whether CI workflows declare least-privilege tokens, which tracks project maturity rather than the likelihood of malicious code being published.
- **Changes reviewed by a second person**: median 9/10 across 3 scored dependencies; 1 score below 6. Not flagged — this measures the share of recent commits reviewed by a second person, which is low for most small single-maintainer projects and largely restates publisher concentration.
- **Publish provenance**: not determinable for any dependency in this project.
- **Security policy published**: 1 of 3 publish a security policy.
  Without: `httpx`, `respx`
- **Download volume**: not determinable for any dependency in this project.

## Coverage

What was and was not measured, per criterion.

| Criterion | Tier | Assessed | Flagged | Not assessable |
|---|---|---|---|---|
| Known advisories | A | 3/3 | 0 | 0 |
| Deprecated or yanked | A | 3/3 | 0 | 0 |
| Repository archived | A | 3/3 | 0 | 0 |
| Maintenance activity | A | 3/3 | 0 | 0 |
| Publisher concentration | B | 0/3 | 0 | 3 |
| Install-time script execution | B | 0/3 | 0 | 3 |
| Dangerous CI workflow | scorecard | 3/3 | 0 | 0 |
| CI token permissions | scorecard | 3/3 | 0 | 0 |
| Checked-in binaries | scorecard | 3/3 | 0 | 0 |
| Changes reviewed by a second person | scorecard | 3/3 | 0 | 0 |
| Publish provenance | info | 0/3 | 0 | 3 |
| Security policy published | info | 3/3 | 0 | 0 |
| Download volume | info | 0/3 | 0 | 3 |

## Not assessable

**Download volume**

- 3 dependencies — PyPI's download counters are disabled and return -1: `httpx`, `pytest`, `respx`

**Install-time script execution**

- 3 dependencies — install-time execution depends on whether a wheel or an sdist is installed, which this collector does not determine: `httpx`, `pytest`, `respx`

**Publish provenance**

- 3 dependencies — PyPI publish attestations are not read by this collector: `httpx`, `pytest`, `respx`

**Publisher concentration**

- 3 dependencies — PyPI publishes no upload ACL, so who can publish this package is not observable: `httpx`, `pytest`, `respx`

## Method and caveats

- Optional tooling detected: npm. Not installed, so not used: bundler-audit, cargo-audit, osv-scanner, pip-audit.
- Every criterion except advisories applies to direct dependencies only. The 13 registry-verified packages resolved by uv.lock were checked for known advisories at their locked versions, and for nothing else.
- HTTP sources: 1 fetched, 24 served from cache (oldest 0.4h old), 0 refetched as stale, 0 unavailable offline, 0 errors.
