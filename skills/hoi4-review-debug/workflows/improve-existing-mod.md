# Improve an existing mod end to end

Use this workflow for broad mod health, stabilization, modernization, or optimization work rather than a single localized bug.

## 1. Inspect the project first

1. Read project guidance, canonical docs, descriptors, dependencies, supported build, and `git status` (preserve unrelated work).
2. Clarify priorities only if unclear (stability, performance, balance, compatibility, UX, or cleanup).
3. Run `scripts/audit-hoi4-mod.ps1` (plus focused log, localisation, map, or override scripts only for systems the mod actually uses). Note whether `error.log` is from the current build/playset.

## 2. Separate bugs from design choices

Before editing, group findings and present a concise prioritized list:

- **Objective bugs:** parser/scope/reference breaks, broken lifecycles, missing cleanup, tooltip-vs-code contradictions, unreachable content, or crashes.
- **Engineering risks:** costly daily hot paths, fragile save state, unproven dependency overrides, or outdated docs.
- **Design choices:** balance, pacing, narrative, or visual taste with no bug—ask before changing these.

## 3. Fix in focused batches

1. Fix parser/load blockers first, then repair complete dependency chains (definitions, callers, localisation, assets, AI, cleanup).
2. Keep each batch focused on one theme; preserve stable IDs/flags unless adding an idempotent old-save migration.
3. Read affected localisation before refactoring ([semantic-intent-audit.md](../../hoi4-pdx-modding/references/semantic-intent-audit.md)) and update visible text/docs alongside behavior changes.
4. Rerun only the checks affected by each batch (see [workflow-boundaries.md](../../hoi4-pdx-modding/references/workflow-boundaries.md)); do not re-run a full whole-mod scan after every small edit.

## 4. Validate and summarize

- For approved gameplay/UX changes, consult `references/gameplay-balance-ux-review.md` and check relevant boundary/save-reload paths.
- Only launch HOI4 if needed and authorized under `test-mod.md` (using console shortcuts and restoring playset/settings).
- Summarize fixed bugs, approved design changes, checks run (static vs in-game separately), and deferred items—use `assets/templates/mod-improvement-report.md` if the user wants a formal report.
