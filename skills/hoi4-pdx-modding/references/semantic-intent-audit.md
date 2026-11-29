# Read visible text before editing existing features

Before fixing, refactoring, migrating, or reviewing an existing feature, read its actual player-facing localisation alongside the script. Code shows what runs; localisation shows what players expect.

## Quick rules

1. **Never guess meaning from internal IDs:** ASCII tokens, filenames, or variable names (e.g. `sana`, `flag_a`) are not reliable names, characters, or mechanics. Check the feature's names, descriptions, options, tooltips, scripted-localisation branches, and GUI labels in the project's primary language.
2. **Flag disagreements instead of guessing:** tooltips often encode intended costs, dates, cooldowns, or failure behavior. If code, localisation, and docs conflict, call it out explicitly instead of silently picking one.
3. **Keep visible text in sync:** whenever a change alters dates, costs, cooldowns, units, scopes, or outcomes, update every affected localisation key and tooltip in the same change.
4. **Don't over-ceremonialize small edits:** for a small localized fix, simply reading the relevant keys is enough—you only need a written ID-to-meaning table during a large refactor or multi-file audit.
