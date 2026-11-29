# Build a complete mod from a plain-language idea

1. Use `references/natural-language-intake.md` if requirements are open-ended; ask only blocking questions.
2. Check the installed HOI4 build and create/locate the launcher `.mod`, mod root, and `descriptor.mod`. Avoid `replace_path` unless replacement is genuinely required.
3. Outline the core IDs, files, lifecycle, compatibility assumptions, and save behavior; create a short technical guide if the project does not have one yet.
4. Build the smallest playable vertical slice from verified templates (definitions before consumers), then complete the full dependency graph: triggers/effects, UI/GFX, assets, AI, cleanup, dependency gates, and every requested player language.
5. Check boundary cases statically (missing DLC/dependency, invalid scope, cancel/expiry, reload, AI) and run validation + `git diff --check` + stale-placeholder checks.
6. Follow [test-mod.md](test-mod.md) before any in-game run; if runtime testing is skipped or unavailable, clearly mark runtime unverified and give brief manual steps if helpful.
7. Update project docs/comments to match the final implementation, then use [release-mod.md](release-mod.md) when packaging.
