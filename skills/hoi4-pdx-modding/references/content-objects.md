# HOI4 content objects

## Contents

- Events and on_actions
- Decisions
- National focuses
- Ideas and dynamic modifiers
- Military industrial organizations
- Grand doctrines and subdoctrines
- Buildings, laws, BOP, abilities, operations, and achievements
- Unit-leader traits, agency upgrades, and focus inlays
- Raids and unit modifiers
- Special projects and scientists

## Events and on_actions

- Add and use a unique namespace consistently.
- Prefer `is_triggered_only = yes` and fire the event from a focus, decision,
  on_action, scripted effect, or another event. Avoid global mean-time polling
  unless the design truly requires it.
- Delayed fire uses `hours` / `days` / `months` plus `random_hours` /
  `random_days`. Prefer `random_hours` over the backwards-compatible
  `random = N` delay alias. `random = { chance = ... }` is a different effect.
- `trigger` and `is_triggered_only` can coexist. The trigger is a fire-time
  safety check, not a polling mean-time. Vanilla `germany_mefo_bills.1` uses
  both. Do not treat them as mutually exclusive.
- Confirm the receiving scope and `FROM` at every call site, including delayed
  events. Guard a target that may cease to exist before a delayed event fires.
- Give title, description, and every visible option matching localisation.
- Ensure an option does not recursively fire its own event without an explicit
  bounded design.
- Use country-, state-, or tag-specific on_action hooks when available instead
  of adding a global daily scan.
- Use event-level `after = { ... }` for shared work that must run after the
  selected option. Keep pre-option setup in `immediate`, and test every option
  because moving option-specific work into `after` changes lifecycle semantics.
- In 1.19.3, `on_navy_leader_won_combat` and
  `on_navy_leader_lost_combat` expose `THIS = admiral`, `FROM = owner country`,
  and `FROM.FROM = combatant`. The combatant accepts
  `is_fighting_in_strategic_region = <strategic region ID>`. Keep consumers in
  this immediate scope chain and do not confuse strategic-region IDs with AI
  areas.

Minimal pattern:

```pdx
add_namespace = mod_example

country_event = {
	id = mod_example.1
	title = mod_example.1.t
	desc = mod_example.1.d
	is_triggered_only = yes

	option = {
		name = mod_example.1.a
		add_political_power = 25
	}
}
```

## Decisions

- Separate category visibility from decision visibility and availability.
- For targeted decisions, trace `ROOT`, `FROM`, `THIS`, and target arrays from
  an existing current-game example. Use the narrowest applicable target array.
- Keep expensive or global checks out of frequently evaluated `visible` blocks;
  cache eligibility through on_actions when appropriate.
- Pair missions and timed decisions with correct timeout, removal, and cleanup
  effects. A mission that a caller must start uses `activation = { always = no }`
  plus `days_mission_timeout`, `timeout_effect`, and `complete_effect`. Copy
  current vanilla `common/decisions/INS.txt` rather than inventing a polling
  `activation`.
- `war_with_on_remove`, `war_with_on_timeout`, and `war_with_on_complete` can
  accept scoped variables in current 1.19. Ensure the variable still resolves
  to a live country at every lifecycle boundary.
- Verify category IDs, decision IDs, icons, localisation, state highlighting,
  and activation cost tokens across files.
- At the root of `ai_will_do`, use syntax demonstrated in current vanilla. Do
  not transplant a repository-specific AI convention without verification.
- `allowed` is evaluated when the game starts or a save loads; it is not a
  dynamic visibility check. Use it to discard impossible country instances,
  especially for targeted decisions. `visible` and `available` run when the
  decision UI refreshes and can be evaluated every frame.
- For targeted decisions, use `target_root_trigger` as a narrow root prefilter
  and `target_trigger` for each target. Both are cached daily: the former once
  for the acting country, the latter for every candidate target. Keep the final
  `visible`/`available` correct because the daily prefilters can be stale within
  the current day.
- Current targeted state decisions use `state_target = yes`. Prefer a narrow
  engine-maintained or explicitly maintained `target_array` over a world scan;
  current vanilla `common/decisions/AUS.txt` uses
  `target_array = ROOT.core_states`. Treat older `state_trigger =
  any_owned_state` examples as migration evidence, not current template code.

## National focuses

- Use unique stable IDs and `relative_position_id` when layout depends on
  another focus.
- Avoid empty `available` or `mutually_exclusive` blocks.
- Ensure prerequisite and mutually-exclusive graphs are reachable and do not
  create cycles.
- A permanently unavailable focus plus an unreachable bypass is a hard lock.
- Use `bypass_effect` only for effects that must run when the focus is manually
  or automatically bypassed. It is a separate branch from
  `completion_reward`; test both and avoid accidental double application.
- Check that completion rewards act on intended scopes and that foreign targets
  still exist.
- Verify icon, localisation, coordinates, search filters if used, AI weights,
  and every referenced event/idea/decision.

## Ideas and dynamic modifiers

- Define the correct category and use a real sprite token; a missing picture
  commonly produces a blank icon rather than an obvious parser failure.
- For a custom idea sprite, keep the registration explicit and complete:
  `name = "GFX_idea_<token>"`. In the idea definition, prefer the shorter
  `picture = <token>` form; for example, register
  `GFX_idea_yuzu_example` and consume it as `picture = yuzu_example`.
  Do not remove `GFX_idea_` from the registered sprite name.
- If the player reports that the preferred short form does not render in the
  exact target playset, change only the consumer to
  `picture = GFX_idea_<token>` and retest. Treat this explicit form as the
  compatibility fallback, not the default authoring style.
- Use `original_tag` in a nation-restricted `allowed` block when civil-war tags
  should retain access.
- Verify add, remove, swap, cancel, and timed-expiry paths. A `swap_ideas` where
  old and new are identical is normally a copy/paste error.
- For variable-backed dynamic modifiers, initialize backing variables before
  the modifier is displayed and refresh only when values change.
- Tooltips must distinguish adding a modifier from changing an existing one;
  use project-defined localisation keys rather than assuming another mod's
  tooltip framework exists.

### Dynamic state modifiers in 1.20.2

Separate the **state holding the modifier** from the **country affected**.
For a state effect restricted to one country, put `scope` in the application.
Use the same state, modifier ID and target when checking or removing it.
These are separate fragments for three different callers in state scope.

```pdx
# Apply in an effect
add_dynamic_modifier = { modifier = MOD_state_penalty scope = ITA days = 14 }

# Check in a trigger
has_dynamic_modifier = { modifier = MOD_state_penalty scope = ITA }

# Remove early in a cleanup effect
remove_dynamic_modifier = { modifier = MOD_state_penalty scope = ITA }
```

Replace the sample ID with a definition in `common/dynamic_modifiers`. If
the target can change, retain the original country for cleanup. See
`ETH_state_local_retreat_modifier` in `common/dynamic_modifiers/bba_dynamic_modifiers.txt`
and its caller in `common/national_focus/ethiopia.txt`. The installed
`documentation/effects_documentation.md` and `documentation/triggers_documentation.md`
show the three matching payloads.

For a combat penalty intended for **all attackers**, vanilla sets
`attacker_modifier = yes` on the definition of `unplanned_offensive` in
`common/dynamic_modifiers/0_dynamic_modifiers.txt` and adds it without a
country target in `events/LAR_Spain.txt`. The definition flag includes
attackers fighting from outside the state. Do not infer that every untargeted
modifier has this behavior or combine both patterns without evidence.
When diagnosing a pre-1.20.2 workaround, compare the intended country's
combat modifiers with those of a second participant in the same battle.

## Military industrial organizations

- Verify the MIO schema against current vanilla files and the enabled DLC.
- Use unique organization and trait tokens. Restrict country-specific MIOs with
  the scope pattern proven in current vanilla, normally `original_tag`.
- Validate every parent, `any_parent`, mutual exclusion, relative position,
  icon, equipment type/category, research category, and modifier key.
- `relative_position_id` accepts one positioning anchor; model multi-parent
  unlocks in the parent block rather than writing multiple anchors.
- Keep `organization_modifier` and equipment bonuses inside the intended trait
  block. Detect duplicate keys inside a bonus block; later tokens may stop
  parsing even when braces balance.
- Do not mix archetype IDs from different dependency versions to simulate
  compatibility. Branch by actual loaded version or target one supported
  version explicitly.
- Current vanilla requires an `allowed` block on an organization. Verify
  equipment and research categories, initial trait, parent/`any_parent`/
  `all_parents`, mutual exclusion, position, visibility, availability, and the
  placement of equipment, production, and organization bonuses.
- MIO `include` does not require the included file to load first, but hot reload
  across two files requires reloading/saving both definitions. Use
  `delete_included_values`, `add_trait`, `remove_trait`, and `override_trait`
  exactly as the current MIO documentation demonstrates.
- A MIO policy's `equipment_bonus` and `production_bonus` wrap stats under an
  equipment group/category/type (or `same_as_mio`); trait bonus blocks use a
  different nesting. Do not copy one schema into the other.
- Every MIO bonus that AI can evaluate needs an archetype-specific or `default`
  entry in `common/military_industrial_organization/ai_bonus_weights` or the
  game logs an error.

## Grand doctrines and subdoctrines

- For flat or percentage HP changes, choose the [sub-unit stat and placement](ai-and-military-content.md#sub-unit-hp-in-1202)
  before adding a reward. An equipment bonus uses a different schema.
- A subdoctrine can list multiple `track` tokens. Set
  `allow_in_multiple_tracks = yes` only when simultaneous assignment is
  intended.
- Cross-track exclusion uses `xor = { other_subdoctrine ... }`; it does not
  prohibit replacement on the same track.
- Grand doctrines can cap layout with `max_track_rows` and
  `max_track_columns`; tracks can gate selection and mastery with `active`.
- Validate folder, grand doctrine, track, subdoctrine, mastery, GFX, and
  localisation as one dependency chain.

## Buildings, laws, BOP, abilities, operations, and achievements

- Joint focuses live as `joint_focus = { }` in a shared tree. Continuous
  focuses live under `common/continuous_focus/` as a
  `continuous_focus_palette`. The vanilla reset field is `reset_on_civilwar`.
- Economy, trade, and mobilisation laws are ideas with `law = yes` whose
  slots are declared in `common/idea_tags/00_idea.txt`. That path is
  `idea_tags`, not `ideas_tag`.
- Building definitions live in `common/buildings/`. Preserve the vanilla
  spelling `only_costal`. Match `specialization` on a facility building to a
  special-project specialization token.
- Balance of power lives in `common/bop/`. `left_side`/`right_side` must match
  nested `side.id`. Range `on_activate` can call `set_power_balance_gfx`.
- Leader abilities live in `common/abilities/` and use `unit_modifiers`. Do not
  emit removed `add_temporary_buff_to_units`. Append new definitions at the end
  of the existing `ability` root block, before its closing brace; validate
  effect nesting and downstream loading with [leader-abilities.md](leader-abilities.md).
- Intelligence operations live in `common/operations/` and require at least one
  `phases = { }` block. ROOT is the origin country and FROM is the target.
- Custom achievements belong in `common/achievements/*.txt` with a
  file-level `unique_id`. Do not append them to vanilla
  `common/achievements.txt`. Icons are unregistered DDS files under
  `gfx/achievements/`. Verify with `has_completed_custom_achievement`.

## Unit-leader traits, agency upgrades, and focus inlays

- Unit-leader traits live in `common/unit_leader/`. Trait icons are
  `GFX_trait_<trait ID>`. Assignable traits that appear in the unlock tree need
  `gui_row` and parent links. Skill ladders in `00_*_skills.txt` are full-table
  files; do not patch one rank in isolation.
- Intelligence-agency upgrades live in `common/intelligence_agency_upgrades/`.
  There is no `description` field; localise `<upgrade>_desc`. Upgrade names
  must be unique across every branch.
- Focus inlays live in `common/focus_inlay_windows/` plus a GUI container and an
  `inlay_window` block in the focus tree. They do not require
  `common/scripted_guis`.

## Raids and unit modifiers

- Current raid types can define staged `unit_animations`, an
  `ai_min_success_chance` ratio from `0.0` to `1.0`, and a `max_distance` path
  cap. Copy the full nesting from `common/raids/_documentation.md`.
- `captured_army_leader` is a current raid target type, but requires the
  correct leader lifecycle and scope.
- Do not use removed `add_temporary_buff_to_units`. Use the current
  `unit_modifiers` schema belonging to the relevant medal, ability, or HQ
  object, rather than transplanting one object's nesting into another.
- Keep raid `visible` and `show_target` cheap. `essential_equipment` gates raid
  creation while additional equipment is collected after creation; when the
  same item appears in both, the engine takes the maximum rather than adding
  the amounts.
- Actor and victim outcome effect blocks both begin in raid-instance scope.
  Access runtime objects through the documented variables
  `actor_country`, `victim_country`, `target_state`, and `target_province`.

## Special projects and scientists

- Prefer `common/special_projects/projects/documentation.md`,
  `prototype_rewards/documentation.md`, and
  `specialization/documentation.md`. The root
  `special_projects_documentation.md` contains early design comments and
  syntax explicitly marked TBD or “for reference”.
- Project `allowed` is evaluated at startup in country scope and should contain
  only the documented tag/original-tag/DLC gates. Runtime `visible` and
  `available` use project scope with `FROM = country`.
- A project needs at least one non-zero `prototype_time`. A zero `complexity`
  logs an error and falls back to the defined default.
- Put mandatory completion work in `country_effects`. If a project is completed
  by script without a facility or scientist, `facility_state_effects` or
  `scientist_effects` is skipped.
- Match every project specialization to a facility building whose
  `specialization` field uses the same token. Validate project, reward,
  scientist trait, building, GFX, localisation, and DLC gates together.
