# Review and refactor checklist

Use the sections that match the change; skip unrelated sections.

## Before editing

- Check `git status` and preserve unrelated work.
- Locate project guidance, target HOI4 build, dependencies, and callers of affected IDs.
- Read the affected feature's visible localisation before judging or altering it (see [semantic-intent-audit.md](semantic-intent-audit.md)).
- Verify unfamiliar tokens or post-patch changes against installed vanilla docs and a working vanilla consumer.

## PDX script correctness

- Braces balance and blocks sit under valid parents; IDs are unique and case-correct.
- Scopes match at every caller boundary; guard optional scopes and denominators only where callers can lack them.
- Variable-backed scope guards test the stored object (`scope_exists` alone always passes on variable scopes).
- Variables initialize before use; exclusive branches use coherent `if`/`else_if`/`else`; loops use the narrowest practical scope.
- Collection size/count checks account for duplicates and inclusive `<`/`>` operators.
- Modifiers are verified on the actual consumer (engine recognition alone does not guarantee every block accepts it).
- Leader abilities: append new definitions inside the owning `ability = { ... }` block before its closing brace and verify unlocks/effects/icons per [leader-abilities.md](leader-abilities.md).

## Cross-file wiring

- Events, decisions, focuses, ideas, MIOs, on_actions, GUI windows/elements, GFX sprites, texture paths, and localisation keys all match in exact case.
- Scripted GUIs use a meaningful `dirty` variable unless tick-refresh is intentionally required.
- Event `immediate`/options/`after` and focus completion/bypass paths are checked as separate lifecycle branches.
- Localisation `.yml` files keep `l_<lang>:` flush left, exactly one leading ASCII space per key, and `key: "Text"` (never `:0`).
- Artwork checks follow [icon-audit.md](../../hoi4-review-debug/references/icon-audit.md) (include DLC/dependency roots; distinguish broken paths from `none`/defaults).

## Renames and save safety

When renaming or migrating, search the whole repo (not just edited files) for flags, variables, IDs, scripted tokens, GUI/GFX names, textures, equipment, and tech IDs. Preserve save compatibility or add idempotent initialization for old saves.

## High-value edge cases to check

- Missing/annexed target country, empty array, zero/max value, or expired timer.
- Delayed/periodic effect firing twice or never firing; infinite event/callback recursion.
- Tooltip disagreeing with actual cost, cooldown, or effect.
- Dependency override, patch rename/deprecation, or duplicate localisation load-order collision.
- Save/reload and old-save behavior.

## Wrap-up

Report the validation lane used (`inspect-only`, changed-path scripts, or broader checks), concrete results (separating static checks from in-game runs), any doc updates, and remaining manual test items if relevant.
