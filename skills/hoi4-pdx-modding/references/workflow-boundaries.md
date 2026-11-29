# Shared workflow boundaries

This contract applies across all three skills. Follow project guidance and the latest user direction first; task workflows add technical steps without expanding scope or testing limits.

## Choose the cheapest sufficient validation

1. **Inspect-only:** for wording, comments, docs, or obvious one-line fixes where keys, tokens, encoding, and behavior stay intact, just read the diff. Skip scripts and game launches.
2. **Changed-path checks:** for ordinary PDX or localisation edits, validate only the modified files:

   ```powershell
   & <SKILL_ROOT>/scripts/validate-hoi4.ps1 -ModRoot <MOD_ROOT> -Paths <changed files>
   ```

   Add `git diff --check` when used by the repo, and check only directly affected callers.
3. **Broader checks:** for new systems, renames, GUI wiring, map/history, compatibility, version migration, templates, or releases, run only the relevant extra checks—not every script or a full Mod Doctor sweep by default.

Reuse valid earlier checks; after a local fix, rerun only what the fix can affect. Static checks do not prove runtime behavior—when an actual in-game question remains, use [test-mod.md](../../hoi4-content-builder/workflows/test-mod.md).

## Hashes and comparisons

Do not compute SHA-256 or file hashes for routine edits, copies, skill syncing, media conversions, or releases. Use Git diffs, byte sizes, format checks, or decoded pixel comparisons instead. Compute a hash only when explicitly requested or when diagnosing exact duplicates or file corruption.

## Bound the work

- Small tasks default to **0–3 key observations** and at most **one** authorized in-game session (plus at most **one** targeted recheck after a real fix within the same budget). These are ceilings, not targets.
- Keep tests short and direct: stop once the target questions are answered or time runs out. Do not loop endlessly trying to turn everything green.

## Stop immediately when asked

- **Stop now / 现在停:** start no new reads, scripts, reviews, fixes, or delegations. Cancel active sub-work and finish only the minimum safe save of a write already in progress.
- **Finish current step / 做完当前就停 / 我要睡了收尾:** finish only the single running command or local edit, then stop—never add exit checks, log archiving, config scans, or new fixes.
- Keep a stop handoff to at most **5 short items**: done, undone, location, running/stopped state, and next first step.

## Keep docs proportional

Update existing technical docs only when architecture, entry points, state/save compatibility, or test procedures actually change (see [development-documentation.md](development-documentation.md)). Small fixes need no new guide or handoff file.
