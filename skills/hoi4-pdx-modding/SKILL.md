---
name: hoi4-pdx-modding
description: Implement, explain, refactor, and validate portable Hearts of Iron IV mods written in Paradox/PDX script. Use for descriptors, scopes, variables, arrays, events, decisions, focuses, ideas, characters, history, on_actions, GUI/GFX, shaders and map rendering, localisation, AI, performance, compatibility, version migration, logs, encoding, or cross-file identifiers. Works from natural-language requests and verifies version-sensitive syntax against the target installation.
---

# HOI4 PDX modding

Follow [shared workflow boundaries](references/workflow-boundaries.md) for proportional validation, hashes, testing limits, and stopping rules.

## User guide delivery

Serve-only artifacts: [English](assets/user-guides/hoi4-modding-guide.en.md) |
[简体中文](assets/user-guides/hoi4-modding-guide.zh-CN.md) |
[日本語](assets/user-guides/hoi4-modding-guide.ja.md) |
[Русский](assets/user-guides/hoi4-modding-guide.ru.md) |
[한국어](assets/user-guides/hoi4-modding-guide.ko.md).
For capability/use questions, deliver the resolved file/link in the requested language (otherwise match the user's language, falling back to English). Do not preload or summarise guide bodies unless explicitly asked to edit, translate, or discuss them.

## Establish the target

1. Locate the mod root, launcher `.mod`, `descriptor.mod`, and project guidance (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or technical guide). Project guidance overrides generic examples.
2. Note the installed HOI4 build, DLCs, active dependencies/load order, and any `replace_path` entries before assuming vanilla supplies a database.
3. Search definitions and callers before editing. Treat IDs, paths, GFX names, equipment archetypes, and localisation keys as case-sensitive.
4. Before changing an existing feature, read its visible localisation and tooltips (see [semantic-intent-audit.md](references/semantic-intent-audit.md)); never guess character names or intent from ASCII IDs.
5. Verify unfamiliar syntax against installed vanilla code, generated docs, and exact dependencies first. The Wiki is optional background only and never overrides installed vanilla code. Mark missing local confirmation as unverified (see [source order](references/pdx-script.md#source-order)).

Never require the user to know PDX syntax—translate plain-language goals into concrete scripts and safe defaults, asking only truly blocking questions.

When `hoi4_local` MCP tools are available, use `detect_hoi4_environment`, `trace_hoi4_identifier`, `validate_hoi4_changes`, and `lookup_hoi4_console_commands` as fast local helpers; fall back cleanly to `rg`, Git, PowerShell, and bundled scripts when unavailable.

## Localisation and player-facing writing

- Write localisation for players in the mod's voice—never paste prompts, dev notes, or internal conventions into visible text.
- Format: `l_<language>:` flush left; every key line has **exact one leading ASCII space** and uses `key: "Text"` (never `key:0 "Text"` or tabs/mixed indent).
- Country-leader trait tooltips do not display `<trait>_desc`; put character prose in the leader's referenced `desc` instead (see [localisation-deep-dive.md](references/localisation-deep-dive.md#player-facing-copy-and-visible-consumers)).
- Any `has_country_flag` exposed in a visible requirement (`available`, `allow`, `bypass`, etc.) needs localisation in every supported language, or belongs inside `hidden_trigger` with an explicit tooltip.

## Select references

- [pdx-script.md](references/pdx-script.md): scopes, variables, arrays, loops, effects, triggers, and source order.
- [pdx-language.md](references/pdx-language.md): Clausewitz grammar, links (`var:`, `token:`, `mio:`, `sp:`), and editor limits.
- [ide-extensions.md](references/ide-extensions.md): CWTools, HOI4 Mod Utilities, and HOI4 Modding Tools boundaries.
- [project-structure-history.md](references/project-structure-history.md): descriptors, `replace_path`, tags, characters, states, and map/history risk.
- [content-objects.md](references/content-objects.md): events, decisions, focuses, ideas, MIOs, on_actions, buildings, BOP, operations, and dynamic modifiers.
- [leader-abilities.md](references/leader-abilities.md): ability parser cascades, safe appending, activation effects, and unlock checks.
- Use [ai-and-military-content.md](references/ai-and-military-content.md) for AI strategies, construction targets, air AI, sub-unit HP, equipment designs, OOBs, modules, tactics and names.
- [aces-operatives.md](references/aces-operatives.md): named ace types, `add_ace`, operative traits, portraits, and icons.
- [diplomacy-factions-assets.md](references/diplomacy-factions-assets.md): diplomacy, factions, peace conferences, entities, landmarks, music, and sound.
- [gui-localisation.md](references/gui-localisation.md): GUI, GFX, scripted GUI/localisation, sprites, encodings, and tooltips.
- [animated-textures.md](references/animated-textures.md): `frameAnimatedSpriteType` sheets and synchronized strips from video/GIF/frames.
- [localisation-deep-dive.md](references/localisation-deep-dive.md): colours, icons, variables, scope functions, bound text, and diagnostics.
- [semantic-intent-audit.md](references/semantic-intent-audit.md): reading visible localisation before editing existing features.
- [performance-debugging.md](references/performance-debugging.md): hot paths, caching, log triage, and debug mode.
- [algorithm-engineering.md](references/algorithm-engineering.md): state machines, bounded execution, and fault isolation for complex PDX systems.
- [version-migration.md](references/version-migration.md): game updates and full-file vanilla overrides.
- Check [official modding changes](references/recent-official-modding-changes.md) for version-specific syntax through 1.20.2.1 and separate 1.20.3 beta notes.
- [media-models-shaders.md](references/media-models-shaders.md): textures, entities, models, audio, and shaders.
- [gui-shader-effects.md](references/gui-shader-effects.md): procedural GUI shaders, masks, clocks, and hit regions.
- [shader-map-projection.md](references/shader-map-projection.md): GPU map deformation, globe views, and render layers.
- [media-optimization.md](references/media-optimization.md): consumer-aware format conversion, deduplication, and size verification.
- [vanilla-documentation-map.md](references/vanilla-documentation-map.md): installed schema docs and debug commands.
- See [console-commands.md](references/console-commands.md) for console commands, `eval_effect` vs `effect`, tweakables, air region diagnostics and scheduled pauses.
- [review-checklist.md](references/review-checklist.md): refactor, wiring, rename, and edge-case checklist.
- [development-documentation.md](references/development-documentation.md): proportional technical docs and contract comments.
- [source-attribution.md](references/source-attribution.md): provenance and licensing when maintaining these skills.

Use sibling `hoi4-content-builder` for end-to-end features/templates and `hoi4-review-debug` for reviews, bug diagnosis, migration, and runtime testing.

## Implement safely

1. Trace caller scope through nested effects, triggers, events, decisions, on_actions, and GUI callbacks. Guard only scopes a real caller can actually lack; do not add speculative defensive guards or silent fallbacks that hide broken contracts.
2. Verify tokens and modifiers on a working current consumer—engine recognition alone does not mean every database accepts a field.
3. Define objects before consumers and wire the full chain (localisation, GFX/GUI, assets, AI, cleanup).
4. Add related objects to the owning subsystem's existing file instead of spawning one tiny file per object. Split only for real load-order, compatibility, or maintainability boundaries.
5. For leader abilities, append new definitions at the end of the existing `ability = { ... }` block before its closing brace so a parse issue cannot break earlier abilities (see [leader-abilities.md](references/leader-abilities.md)).
6. Preserve unrelated changes and save-compatible flags/variables unless a migration is part of the task. Prefer event-driven or weekly updates over global daily polling.
7. Replace every placeholder when adapting templates, and update affected docs/comments per [development-documentation.md](references/development-documentation.md).

## Place generated tools by audience

- **Reusable team tools:** place in the repo's shared version-controlled tool folder (`tools/` or `scripts/`) with parameterized paths.
- **Personal tools:** place in a `.gitignore`-covered folder (such as `.ai-private/`); verify with `git check-ignore -v -- <path>`.
- **One-off helpers:** keep in a temporary or ignored directory, out of Git history.

## Validate proportionally

Use the `inspect-only`, `changed-path`, or `broader` lane in [shared workflow boundaries](references/workflow-boundaries.md#choose-the-cheapest-sufficient-validation). Report static checks and in-game runs separately. For runtime tests, follow [test-mod.md](../hoi4-content-builder/workflows/test-mod.md).

After a game update, rebuild the installed documentation index with:

```powershell
& <SKILL_ROOT>/scripts/index-vanilla-docs.ps1 -GameRoot <HOI4_GAME_ROOT>
```
