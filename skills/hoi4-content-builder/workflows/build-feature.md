# Build one feature in an existing mod

1. Read project guidance and inspect existing definitions and callers around the requested feature. Preserve unrelated work.
2. Read the affected feature's visible localisation and tooltips ([semantic-intent-audit.md](../../hoi4-pdx-modding/references/semantic-intent-audit.md)) so you never guess names or behavior from IDs alone.
3. Infer safe PDX details from the user's goal; start from the nearest verified template or working vanilla consumer and check for ID/localisation/asset collisions.
4. Implement the complete dependency chain in the owning subsystem files: definitions, callers, scope guards (only where callers can lack a scope), cleanup, AI, GFX/assets, localisation, and concise contract comments. Preserve save compatibility or add idempotent initialization.
5. Reconcile any changed dates, costs, cooldowns, units, or outcomes across affected localisation and canonical project docs.
6. Run changed-path validation (`validate-hoi4.ps1 -Paths <changed files>` and `git diff --check`) plus targeted searches for stale placeholders/IDs.
7. Follow [test-mod.md](test-mod.md) only if an open runtime question requires launching HOI4 or the user asks to test. Report static and runtime results separately.
