# Test a mod in HOI4

Apply [shared workflow boundaries](../../hoi4-pdx-modding/references/workflow-boundaries.md) first. Only test in-game when static checks cannot answer an open question about this change (scope, timing, GUI rendering, AI behavior, history/asset loading, or a runtime bug)—or when the user asks to test.

- **Don't launch just for reassurance:** skip game launches for prose/comment edits or changes already covered by static validation.
- **Don't pad skipped tests with defensive code:** never add speculative `exists`/fallback guards or clamps just because you skipped a run; those hide broken contracts and waste runtime cost. Guard only scopes a real caller can actually lack.

## Check capability and consent

1. **Verify real native desktop control:** browser tools alone cannot operate Steam, Paradox Launcher, or `hoi4.exe`. Use an actual native desktop control tool exposed in this session (e.g. Codex native computer-use, or an enabled local `hoi4_desktop` MCP server in Antigravity / Cursor / Claude Code / Gemini CLI).
   - If unavailable, **do not open Steam**—simply mark runtime behavior unverified and give brief manual steps only if useful.
2. **Get authorization once:** editing or validating files does not authorize launching Steam or altering playsets. If the user has not already authorized testing in this task, ask once in a single concise message (mentioning meaningful cost only for multi-launch or heavy runs). Respect a decline immediately without nagging.

## Run a short, console-first test

1. **Pick the shortest starting state:** use an already-open matching session, a test save (without overwriting user saves), or a fresh game. Require a cold start only when testing startup parsing, textures, shaders, or load-order changes.
2. **Snapshot and isolate the playset:** before touching launch options, playset selection, or display settings, back up what changes. Reuse an existing playset with only the target mod (and exact required dependencies) enabled; include `-debug` if fresh debug diagnostics are needed. Prefer Borderless or Windowed mode when using `hoi4_desktop`.
3. **Use console shortcuts early:** skip unrelated gameplay using verified commands from [console-commands.md](../../hoi4-pdx-modding/references/console-commands.md) (or `lookup_hoi4_console_commands` via MCP)—remember `eval_effect` for inline PDX effects (not `effect`), explicit `1`/`0` for boolean tweakables (e.g. `Decision.NoChecks 1`), and avoid dev-only commands (`spawn`, `exit`, `endraids`). Prepare prerequisites via console, then trigger the real button/event under test.
4. **Verify only the target observations (1–3 points):** inspect the rendered UI/behavior and only the relevant fresh lines in `logs/error.log`. Do not expand a short test into a full playthrough, unrelated log audit, or automatic relaunch loop.
5. **Clean up and restore:** close only the game/launcher window you opened (unless the user wants it left open) and restore any launch options, playset mods, or settings you changed. If the user says they will restore it themselves, stop touching it and note that.

## Concise report

State: target build/playset, what was console-prepared vs actually exercised, visible result + relevant fresh `error.log` lines, any fix made (at most one targeted recheck within budget), restoration status, and anything still needing human eyes.
