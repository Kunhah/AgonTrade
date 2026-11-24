# AEO / SEO audit: AgonTrade (public brand "Agon Trade")

Evidence-based audit of how AgonTrade is found and described by search engines and AI answer engines.

- **Methodology:** `AEO_Complete_Course_Claude_Code.txt` (folder root; same file in `~/Code/aeo-monitor`), Modules 1–5.
- **Started:** 2026-11-05
- **Auditor:** Claude Code, working under the owner's instructions
- **Sister audit:** `~/Code/connect-cleaner/aeo-audit/`, which uses the same structure

## Files

| File | Purpose |
|---|---|
| `README.md` | Scope, rules, evidence conventions, and how to resume |
| `findings.md` | Every finding, with its severity, impact, evidence, verification status and recommended action |
| `action-plan.md` | Audit topic sequence, plus a Fix/Build/Influence backlog proposed from the findings |
| `progress.md` | Session log: what was done, what is pending, and the next step |

## Ground rules (from the owner, 2026-11-05)

1. Cover one audit topic per instruction, then stop and wait.
2. Inspect the code and configuration before recommending anything.
3. Never invent traffic, rankings, citations, search volume, competitors or business metrics.
4. Label every claim **Verified**, **Hypothesis** or **Unverified**.
5. Every finding records its severity, business impact, evidence and recommended action.
6. Recommendations must be specific to this project. No generic SEO advice.
7. **Do not modify production code without explicit approval.** This directory is documentation only.
8. Do not purchase services, contact third parties, or publish anything.
9. Preserve existing functionality and security.
10. Keep these files current so the next session can resume.

## Evidence conventions

- **Verified:** observed directly in code, config, or a live HTTP response. The command or file path is recorded.
- **Hypothesis:** a reasonable inference from verified facts that has not been confirmed. The finding states what would confirm it.
- **Unverified:** a claim or question that needs the owner or access we do not have (GSC, GA4/GTM, server logs, Dokploy).
- Live checks are low-volume read-only GETs.
- Any AI prompt testing goes through `aeo-monitor`. `run_prompts` costs money, so it is planned with `confirm=false` and needs approval before it runs.
- Business claims come only from `aeo-monitor` `verified_facts` or from `PRODUCT.md`, `docs/` and the research files.

Severity scale: **Critical** · **High** · **Medium** · **Low** · **Info**.

## Repo-specific cautions

- **Version control is split** (see AG-001). The root folder's gitfile is broken; its repo is `git@github.com:Kunhah/AgonTrade.git`. **`AgonTrade_Frontend/` is its own working git repo** (`Kunhah/AgonTrade_Frontend`, `main`), where all SEO-relevant code lives. It has a large **uncommitted** working tree (51 files as of 2026-11-05), so source line numbers in the findings refer to that working tree. Earlier AEO edits are also backed up in `.backup-aeo-2026-11-05/`.
- Copy is written as `AgonTrade` in source and rewritten to "Agon Trade" at Docker build time by `AgonTrade_Frontend/scripts/apply_brand.sh`, called from `AgonTrade_Frontend/Dockerfile:172,188`. Write the brand as `AgonTrade` in source, or the rewrite misses it.
- **Regulated subject matter (crypto trading).** Course §5.6 requires subject-matter review before publishing performance, risk or compliance claims. Banned language and required framing are listed in `PRODUCT.md` → "Brand Commitments".
- `agontrade.cloud` is dead (no DNS). The live domain is `agontrade.io`.

## How to resume

Read `progress.md` first: its "Next step" section says where to pick up. Then read `findings.md` for open items.
