# Version migration workflow

1. Note the target HOI4 build, active playset, DLCs, dependencies, descriptors, and any existing `error.log`.
2. Inventory full vanilla file replacements:

```powershell
& .agents/skills/hoi4-review-debug/scripts/audit-vanilla-overrides.ps1 `
  -ModRoot . `
  -VanillaRoot '<HOI4_GAME_ROOT>'
```

3. Review `replace_path` entries and high-risk overrides against the new vanilla files so mod deltas merge cleanly with updated defaults.
4. Check the relevant patch notes and installed vanilla consumers in [version-migration.md](../../hoi4-pdx-modding/references/version-migration.md):
   - Check [1.20.1 through 1.20.2.1](../../hoi4-pdx-modding/references/version-migration.md#operation-postern-1201-through-12021) for AI construction, air AI, HP, state modifiers, Romanian overrides and crash or multiplayer symptoms. Separate [1.20.3 beta rendering](../../hoi4-pdx-modding/references/version-migration.md#1203-open-beta).
   - For upgrades crossing 1.20.0, also check [trigger and override changes](../../hoi4-pdx-modding/references/version-migration.md#operation-postern-1200).
   - When upgrading from before 1.19.4: [1.19.4 GUI and equipment changes](../../hoi4-pdx-modding/references/version-migration.md#operation-postern-1194).
5. Run `validate-hoi4.ps1`, stale-ID/conflict checks, `git diff --check`, and only the relevant read-only audit scripts.
6. Follow [test-mod.md](../../hoi4-content-builder/workflows/test-mod.md) if runtime behavior needs in-game confirmation; source-only refreshes do not require launching HOI4. Report static and runtime checks separately.
