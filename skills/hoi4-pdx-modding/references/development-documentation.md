# Development documentation and comments

Keep documentation proportional to the change (see [workflow-boundaries.md](workflow-boundaries.md)). Update existing canonical project docs when architecture, entry points, state/lifecycle, save compatibility, dependencies, or test procedures change. Small wording or localized bug fixes need no new guide or handoff file—a concise reply or existing changelog entry is enough.

## Project docs

- Reuse the project's existing technical guide and changelog instead of creating parallel files.
- Record only project-specific contracts (entry points, stable IDs/flags/variables, dependency/load-order rules, save constraints, known workarounds). Never copy generic PDX tutorials or vanilla docs into a mod's guide.
- Update or remove stale claims when behavior changes; outdated docs are bugs.
- For substantial or unfinished work, briefly record what changed, checks run (separating static from in-game results), remaining risks, and the next step.

## Code comments

Add concise comments immediately above non-obvious logic to explain **why** and **contracts**:

- file/subsystem purpose and real entry point;
- scripted effect/trigger caller scope, inputs/outputs, and side effects;
- persistent state ownership, units, cleanup, and save lifetime;
- hot-path cadence, compatibility gates, or verified engine workarounds.

Do not comment obvious assignments, leave large dead commented-out blocks, or keep comments contradicted by the code.
