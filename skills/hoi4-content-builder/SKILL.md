---
name: hoi4-content-builder
description: Turn plain-language ideas into complete, playable Hearts of Iron IV mods and advanced systems. Use when a user describes a mod without knowing PDX script, or requests events, decisions, focuses, countries, characters, ideas, MIOs, doctrines, raids, special projects, operations, buildings, BOP, achievements, AI, OOBs, factions, diplomacy, GUI, map modes, localisation, models, music, or release packaging. Includes verified templates, multi-file kits, full workflows, and runtime-test handoff.
---

# HOI4 content builder

Follow [shared workflow boundaries](../hoi4-pdx-modding/references/workflow-boundaries.md) and the base PDX rules in `hoi4-pdx-modding` for encoding, localisation, scopes, hashes, and validation limits.

## User guide delivery

Serve-only artifacts: [English](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.en.md) |
[简体中文](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.zh-CN.md) |
[日本語](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.ja.md) |
[Русский](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.ru.md) |
[한국어](../hoi4-pdx-modding/assets/user-guides/hoi4-modding-guide.ko.md).
For capability/use questions, deliver the resolved file/link in the requested language (otherwise match the user's language, falling back to English). Do not preload or summarise guide bodies unless explicitly asked to edit, translate, or discuss them.

## Start from the user's idea

Users do not need to know PDX syntax. Read [natural-language-intake.md](references/natural-language-intake.md) if requirements are open-ended, infer safe defaults, and settle the concrete contract (visible behavior, triggers/costs, AI, lifecycle, assets, save impact).

- Check target project guidance, installed HOI4 build, and active dependencies first; use `hoi4_local` MCP (`detect_hoi4_environment`, `trace_hoi4_identifier`) when available.
- Base syntax on current installed vanilla code and bundled templates/kits (Wiki is background only).
- Before extending an existing feature, read its visible localisation ([semantic-intent-audit.md](../hoi4-pdx-modding/references/semantic-intent-audit.md)). For a whole-mod health or balance pass, route to `hoi4-review-debug`.
- P-language and editor notes live in [pdx-language.md](../hoi4-pdx-modding/references/pdx-language.md) and [ide-extensions.md](../hoi4-pdx-modding/references/ide-extensions.md); do not paste raw CWTools generator output.

## Choose a workflow

- New mod from an idea: [build-complete-mod.md](workflows/build-complete-mod.md)
- One feature in an existing mod: [build-feature.md](workflows/build-feature.md)
- For AI construction targets, sub-unit HP or state combat modifiers, check the [1.20.2 template guidance](references/template-catalog.md) before copying a generic example.
- Advanced or cross-system feature: [build-advanced-system.md](workflows/build-advanced-system.md)
- Animated GUI images from video/GIF/frames: [animated-textures.md](../hoi4-pdx-modding/references/animated-textures.md)
- Country/state/map history: [build-map-history.md](workflows/build-map-history.md)
- Procedural GUI shaders: [gui-shader-effects.md](../hoi4-pdx-modding/references/gui-shader-effects.md)
- Globe views / shader map projection: [shader-map-projection.md](../hoi4-pdx-modding/references/shader-map-projection.md)
- Collections, arrays, event targets, dynamic modifiers/text: [use-advanced-patterns.md](workflows/use-advanced-patterns.md)
- In-game testing: [test-mod.md](workflows/test-mod.md)
- Packaging and release: [release-mod.md](workflows/release-mod.md)

Use [system-coverage.md](references/system-coverage.md) for feature routing and [advanced-engineering.md](references/advanced-engineering.md) for complex architecture and compatibility.

## Reuse verified templates and kits

- Check [template-catalog.md](references/template-catalog.md) and start from `assets/templates/` (single object) or `assets/kits/` (multi-file chain). Replace every `MOD`, placeholder ID, path, asset, and sample text.
- After editing bundled templates or kits, run `scripts/validate-template-manifest.ps1` (rebuild with `scripts/build-template-manifest.ps1 -Force` after updating the catalog).
- Stage scaffold outputs (`scripts/new-country-scaffold.ps1`, `scripts/generate-gfx-manifest.ps1`) into an empty temp directory, review the diff, and merge only what is needed.
- Before promoting a brand-new template into `assets/`, follow [verify-template.md](workflows/verify-template.md).
- Place any helper script according to [tool placement by audience](../hoi4-pdx-modding/SKILL.md#place-generated-tools-by-audience).

## Wire the complete graph

1. Choose stable, collision-free IDs and place definitions in the owning subsystem's existing file (append new leader abilities inside the owning `ability = { ... }` block before its closing brace; see [leader-abilities.md](../hoi4-pdx-modding/references/leader-abilities.md)).
2. Create definitions before consumers and wire every caller, lifecycle update, cleanup path, AI weight, DLC/dependency gate, GFX sprite, asset, and player-facing localisation key.
3. Build the minimal playable path first, then add branches and polish.
4. Search for stale IDs, placeholders, and collisions; preserve unrelated changes and project encoding.
5. Update affected canonical docs/comments only when a documented contract changes.

Do not stop at the central script file: a focus needs effects and text; a GUI needs sprites, callbacks, and localisation; a country needs tag, history, character, and flags.

## Validate and finish

Follow the proportional validation lanes in `hoi4-pdx-modding` (`inspect-only` / `changed-path` / `broader`)—skip full audits for small edits. Separate static validation from in-game testing, and follow [test-mod.md](workflows/test-mod.md) only when an open runtime question warrants launching HOI4 or the user asks to test.
