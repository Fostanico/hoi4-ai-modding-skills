# Build an advanced system

Use for cross-system mechanics, scripted GUI, map modes, AI pipelines, raids, special projects, factions, compatibility layers, or save migrations.

1. Read `references/advanced-engineering.md`, the relevant system references, and any existing visible localisation ([semantic-intent-audit.md](../../hoi4-pdx-modding/references/semantic-intent-audit.md)).
2. Design the state machine, scope contracts, data owners, update cadence, compatibility boundaries, and save-migration path; record durable contracts in the project's technical guide.
3. Verify unfamiliar database fields against installed docs and a current vanilla/dependency consumer.
4. Build a minimal playable vertical slice first, then layer in AI, cancel/failure paths, GUI/assets, localisation, and compatibility adapters. Stage any generated outputs into a temp directory before merging.
5. Check hot paths, scope fan-out, daily polling, GUI `dirty` refresh, cleanup, and save/reload behavior. Keep visible tooltips aligned with final behavior.
6. Run targeted static checks and follow [test-mod.md](test-mod.md) within the [shared work limits](../../hoi4-pdx-modding/references/workflow-boundaries.md#bound-the-work) if in-game verification is needed and authorized.
