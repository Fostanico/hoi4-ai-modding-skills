---
name: hoi4-review-debug
description: Review, diagnose, and test existing Hearts of Iron IV mods using source, logs, installed-game evidence, and optional isolated runtime runs. Use for audits, defect or crash triage, balance/UX/performance/lifecycle analysis, migration, or explicitly requested fixes; use hoi4-content-builder for new content and hoi4-pdx-modding for ordinary implementation without a review goal.
---

# HOI4 review and debug

Follow [shared workflow boundaries](../hoi4-pdx-modding/references/workflow-boundaries.md) for proportional checks, hashes, testing limits, and stopping rules.

## User guide delivery

Serve-only artifacts: [English](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.en.md) |
[简体中文](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.zh-CN.md) |
[日本語](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.ja.md) |
[Русский](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.ru.md) |
[한국어](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.ko.md).
For capability/use questions, deliver the resolved file/link in the requested language (otherwise match the user's language, falling back to English). Do not preload or summarise guide bodies unless explicitly asked to edit, translate, or discuss them.

## Pick one lane and stay in scope

A review or diagnosis request authorizes read-only inspection, not edits; edit only when the user asks to fix or change the mod. Keep objective defects separate from balance, narrative, or visual taste choices, and ask before changing design preferences.

Load only the references for the matching lane. Lead with concrete findings ordered by impact with file/line citations; if no defect is found, say so plainly. Before judging an existing player-facing feature, read its visible localisation ([semantic-intent-audit.md](../hoi4-pdx-modding/references/semantic-intent-audit.md)). Use [review-checklist.md](../hoi4-pdx-modding/references/review-checklist.md) for broad refactors.

- **Single bug, parser/scope error, or log triage:** read the matching section of [review-workflows.md](references/review-workflows.md) and trace the first failing caller. Check [field-tested-pitfalls.md](references/field-tested-pitfalls.md) only when the symptom matches a known failure class. CWTools squiggles alone are not proof ([pdx-language.md](../hoi4-pdx-modding/references/pdx-language.md)).
- **Several leader abilities disappear together:** read [leader-abilities.md](../hoi4-pdx-modding/references/leader-abilities.md) and fix the earliest parser error in the owning ability file before touching downstream traits.
- **Whole-mod health or improvement:** follow [improve-existing-mod.md](workflows/improve-existing-mod.md) and [mod-doctor.md](references/mod-doctor.md). Add [gameplay-balance-ux-review.md](references/gameplay-balance-ux-review.md) only when design/balance/UX is in scope.
- **Performance or save/lifecycle risk:** read [performance-debugging.md](../hoi4-pdx-modding/references/performance-debugging.md) and check update cadence, scope fan-out, cleanup, and save/reload behavior.
- **Localisation or dynamic text:** read [localisation-deep-dive.md](../hoi4-pdx-modding/references/localisation-deep-dive.md). Check for leaked dev/prompt text; remember country-leader traits do not render `<trait>_desc`.
- **GUI, GFX, or artwork:** read [gui-localisation.md](../hoi4-pdx-modding/references/gui-localisation.md); add [icon-audit.md](references/icon-audit.md) only for missing/mismatched/DLC-bound icons.
- **Shaders or map projection:** read [gui-shader-effects.md](../hoi4-pdx-modding/references/gui-shader-effects.md) or [shader-map-projection.md](../hoi4-pdx-modding/references/shader-map-projection.md). Missing mod-side inverse-picking code alone does not prove broken clicks.
- For map or history work, use [review-workflows.md](references/review-workflows.md). For patch regressions, follow [version-migration.md](workflows/version-migration.md) and distinguish stable builds from the 1.20.3 rendering beta.
- **Template verification:** follow [verify-template.md](../hoi4-content-builder/workflows/verify-template.md).
- **Media size or format conversion:** follow [optimize-media.md](workflows/optimize-media.md).
- **Native crash:** start with logs, source, and the pre-crash steps, then follow [native-crash-reverse-engineering.md](references/native-crash-reverse-engineering.md) for dump/code analysis. Ordinary logs and basic dump checks do not need a jurisdiction questionnaire—apply its operation-based legal check only when deeper native analysis triggers it, and reuse existing authorization.
- **In-game runtime test:** follow [test-mod.md](../hoi4-content-builder/workflows/test-mod.md) and [console-commands.md](../hoi4-pdx-modding/references/console-commands.md).

Place any helper script per [tool placement by audience](../hoi4-pdx-modding/SKILL.md#place-generated-tools-by-audience).

## Read-only diagnostic tools

Judge code against installed vanilla code, bundled templates/kits, and exact dependencies (Wiki is optional background only). Fix the first parser failure in a file before chasing cascade errors, and distinguish parser errors, semantic bugs, runtime behavior, and optional-media warnings.

Run only the narrowest tool that answers the question:

- **`hoi4_local` MCP** (when enabled): `read_hoi4_logs`, `trace_hoi4_identifier`, `inspect_hoi4_media`, `validate_hoi4_changes`, `lookup_hoi4_console_commands`.
- `scripts/audit-hoi4-mod.ps1`: whole-mod or changed-only cross-file graph, localisation/GFX links, duplicates, and hot-path heuristics (supply `-GameRoot` to include DLC interface trees; treat `lead` items as things to verify, not automatic edits).
- `scripts/analyze-hoi4-log.ps1`: group and prioritize `error.log` entries.
- `scripts/audit-localisation.ps1`: check BOMs, headers, duplicate keys, colour codes, and dynamic tokens.
- `../hoi4-pdx-modding/scripts/audit-visible-flag-localisation.ps1`: find unlocalised `has_country_flag` checks exposed in requirement tooltips.
- `scripts/audit-hoi4-map.ps1`: check map IDs, colours, and history membership.
- `scripts/audit-vanilla-overrides.ps1`: list full vanilla overrides and `replace_path` risk (`-CompareContent` for exact comparison).

## Verify and wrap up

Use the cheapest sufficient validation lane from `workflow-boundaries.md`—never run full Mod Doctor or fresh-log sweeps for a small edit. Only launch HOI4 when needed and authorized under [test-mod.md](../hoi4-content-builder/workflows/test-mod.md), and update canonical docs/comments only when a documented contract changed ([development-documentation.md](../hoi4-pdx-modding/references/development-documentation.md)). For whole-mod improvement projects, you may summarize results with `assets/templates/mod-improvement-report.md`.
