# AI and military content

## AI strategy

Use `common/ai_strategy/_documentation.md` from the installed game as the token
authority. A strategy block normally separates lifecycle from the strategy
payload: `allowed` controls loading eligibility, `enable` activation, `abort`
permanent removal, and `abort_when_not_enabled` temporary removal behavior.

- Copy strategy type names only from the current vanilla documentation.
- `reversed = yes` is used by current vanilla (`common/ai_strategy/USA.txt`,
  `INS.txt`) even though `common/ai_strategy/_documentation.md` omits it.
  `allowed` stays on the actor. `enable` selects many targets.
  `enable_reverse` usually scopes the actor and runs once. Do not flip
  `allowed` onto the target list.
- `common/ai_areas` groups strategic-region IDs. Consume them with `area =` in
  strategies such as `invasion_unit_request`, `front_control`, and
  `front_unit_request`. Do not set those strategy types to `front_control`.
- Check the strategy's units. A weight, a construction level and the
  percentage thresholds of `stockpile_fuel` have different meanings.
- Check interaction between broad strategies and specific strategies. Avoiding
  wars can coexist with a strong target-specific conquest weight.
- Keep expensive values cached if recalculated frequently.
- Never copy Millennium Dawn role names, equipment groups, caps, or country
  coverage into a vanilla-derived project.
- Current `naval_invasion_support_priority` examples use strategic-region IDs.
  Current `naval_dominance` accepts either an AI-area key or a strategic-region
  ID. Do not interchange those ID spaces without a matching current example.
- AI objectives now respect blocked naval regions; test whether a strategy is
  ineffective because the region is blocked before increasing its weight.

### Construction targets in 1.20.2

Choose the strategy by what the AI should achieve. The installed
`common/ai_strategy/_documentation.md` distinguishes three cases.

| Goal | Strategy | Meaning of `value` |
| --- | --- | --- |
| Favour a construction choice | `build_building` | Selection weight. Check the conversion rules if omitting `target`. |
| Reach a national total of a building type | `building_target` | Minimum count across the country. |
| Reach a level at one location | `building_level_target` | Minimum final level at `target`. |

In a plan whose `allowed`, `enable` and exit conditions cover the intended
builder and time window, use a payload like this for a level 4 air base in
state 452 on the vanilla map.

```pdx
ai_strategy = {
	type = building_level_target
	id = air_base
	target = 452
	value = 4
}
```

- `id` names the building. Use a state ID for a state building and a province
  ID for a provincial one. In `common/ai_strategy/ENG.txt`,
  `ENG_supply_for_tobruk_push_sidi_barrani` uses state 452 for `air_base` and
  `infrastructure`, but province 9989 for `naval_base`. Check the loaded map,
  level cap and construction eligibility, including access for foreign builds.
- Active values for the same building and location **sum**. Targets 2 and 3
  produce a goal of 5. Starting at level 2 with no current construction, the
  AI queues the three missing levels together in one line ahead of other
  construction. Check concurrent plans before raising the target.
- Stagger targets to leave capacity for other construction. See
  `SOV_infrastructure_targets_phase_1` and its successors in
  `common/ai_strategy/SOV.txt` for dated windows with `abort_when_not_enabled`.
  Do not assume deactivation cancels work already queued.

### Air AI redistribution in 1.20.2

`common/defines/00_defines.lua` sets
`NDefines.NAI.MAX_AIR_WINGS_RELEASED_PER_UPDATE` to `1`. For each mission,
this caps how many wings an over-allocated region can release during one air
AI update. Measure wings released per mission and update. Total aircraft,
the number of regions and elapsed days are different quantities. For air
region diagnostics see [the ImGui panel](console-commands.md#air-regions-and-pause-dates).

### Fuel conservation in 1.19.4

The installed `common/ai_strategy/_documentation.md` documents this payload
inside an otherwise normal strategy plan:

```pdx
ai_strategy = {
	type = stockpile_fuel
	start_below = 30
	stop_above = 80
}
```

This is a documentation-backed example, not an observed active vanilla plan
or a native test. There is no `id`, `target` or `value` in the documented payload.
The thresholds are percentages of **wanted maximum fuel**, not fixed amounts
or universally percentages of tank capacity. The wanted target depends on
`WANTED_MAX_FUEL_BUFFER_IN_DAYS_FOR_*`, can be adjusted by `fuel_buffer`, and is
capped by actual capacity.

`stop_above` alone changes the recovery target without forcing a new pause.
When `start_below` is supplied, `stop_above` must also be supplied and be
greater; an empty payload is invalid. Follow these specific validation rules,
despite the document's contradictory sentence that either threshold works alone.
Multiple active blocks choose the strictest threshold rather than adding values.
Forced `front_control` execution and desperate fronts can override conservation;
faction pings do not. Existing movements, exercises and battles still consume
army fuel, so do not promise a total fuel-use freeze.

## AI equipment and division templates

Current vanilla separates equipment design logic from division-template logic.

- AI equipment design groups use real equipment categories, `blocked_for` or
  `available_for`, roles, and priority. Designs use module slots, requirements,
  allowed modules, target variants, enable conditions, and priority.
- AI equipment designs can request a `design_team` MIO. Verify that the
  organization exists, is allowed for the country, and supports the design's
  equipment before adding it.
- AI template entries are role-based. Use either `blocked_for` or
  `available_for`, not both. The installed documentation calls behavior
  undefined if selection is ambiguous. Avoid competing entries for the same
  country and role unless current vanilla proves the intended selection rule.
- `front_role_override` can force the front assignment class. Copy only values
  present in current vanilla templates, and test that the override does not
  starve defensive or reserve roles.
- Validate `target_template`, `replace_at_match`, `replace_with`,
  `target_min_match`, and `upgrade_prio` against current documentation.
- Target-template selection is deterministic; equal priority prefers the first
  definition, so file order can be semantic. AI upgrades by copying the best
  matching template and modifying the copy, not by editing it in place.
- Inspect runtime selection with `imgui show ai_templates` and
  `imgui show ai_division_production` when available. Current 1.19 adds
  template weighting to the AI-template view and raw matching scores to the
  equipment-role debug view.

## OOB and variants

Trace the entire chain before writing an OOB reference:

```text
technology unlock -> equipment archetype/type -> module-valid variant
-> produced or stockpiled equipment -> OOB battalion/wing/ship reference
```

- `type`, creator/producer, and `variant_name` must match the created variant
  and OOB reference exactly.
- Designer modules live in `common/units/equipment/modules`. Register icons as
  `GFX_EMI_<module token>`. Do not put oil in module `build_cost_resources`.
- `create_equipment_variant` must DLC-branch. With BBA, aircraft use airframes
  such as `small_plane_airframe_*`; do not present legacy `fighter_equipment_*`
  as the default designer type.
- Combat tactics live in `common/combat_tactics.txt` as one file, not a
  folder. IDs that technologies unlock must start with `tactic_`. Do not
  replace the vanilla `phases` list unless copying the current file.
- Land OOB `location` is a province ID. Country-history `capital` is a state
  ID. There is no current vanilla `army_history`/`history_queue` OOB block;
  unit history uses `add_history_entry`.
- `hardness` is a 0–1 hardness fraction. `armor_value` is armor thickness. Do
  not swap those Chinese glosses from old tutorial tables.
- Verify module slots, prerequisites, parent version, DLC branch, and the real
  loaded archetype or sub-unit name.
- Distinguish stockpiles from deployed divisions, air wings, and ships.
- Use explicit DLC/fallback branches where required. Another mod's number of
  airframes, equipment groups, or module taxonomy is not an engine invariant.

## Equipment stat blocks in 1.19.4

Current `common/units/equipment/tank_chassis.txt` places
`module_add_stats_multiplier` inside individual equipment definitions; it is
not an equipment-module `add_stats` replacement. Early light chassis use
`soft_attack = -0.05` (likewise hard/air attack), while later chassis use
positive `0.05` and `0.1`. Preserve the signed adjustment convention and the
archetype/parent hierarchy. Do not rewrite these as `0.95` or `1.05`.

The chassis archetypes use `scaled_by_reliability = { max_strength = 0.5 }`.
This is an equipment-level contribution tied to reliability, not a direct
battalion HP replacement. The official exclusion list is reliability itself,
reliability factor, carrier deck size and IC cost. Exact behavior outside the
observed stat should be established when needed, not inferred from a patch-note
HP example. Read battalions, technologies, modules and doctrines together.

`module_multiply_stats_multiplier` is also announced, but this audit found no
current definition or schema example. Do not teach a validated sign/stacking
formula for it. The shipped equipment schema omits all three names; for the
two observed blocks, the current chassis definitions are the stronger evidence.

## Sub-unit HP in 1.20.2

For a percentage change to total sub-unit HP, use `max_strength_factor` in
the sub-unit or category bonus. For example, a named doctrine reward can
grant cavalry 10% more HP with `category_cavalry = { max_strength_factor = 0.10 }`.
Keep `max_strength` for the flat stat. The installed
`common/doctrines/grand_doctrines/_documentation.md` gives the calculation
as `(equipment HP * (1 + max_strength) + max_strength) * (1 + max_strength_factor)`.
Read the equipment contribution before estimating the result.

| Placement | Decision |
| --- | --- |
| Unit definitions or sub-unit bonuses from doctrines and technologies | Supported. See `beasts_of_war` and `people_not_things` in `common/doctrines/subdoctrines/land/infantry_subdoctrines.txt` and `land_cruiser` in `common/technologies/NSB_armor.txt`. |
| Country effect `add_unit_bonus` | The sub-unit or category payload accepts the stat. This effect is permanent. Keep replaceable rewards inside their doctrine. |
| Equipment definitions, `duplicate_archetypes` transforms, modules, upgrades, MIO traits or policies, `equipment_bonus` (including `add_equipment_bonus`), `battalion_mult` | The shipped documentation reports load errors. Move a percentage bonus to the intended sub-unit consumer. |
| Railway guns | No effect. |

Check `common/script_enums.txt` alongside the doctrine document. A generic
country `modifier` block is not a documented sub-unit bonus. Preserve
equipment `scaled_by_reliability` and deliberate flat HP values when migrating.

## Army HQ deployment data and sub-unit readiness

- HOI4 1.20.0 documents `is_deployed = yes` in the general's character scope.
  The unit-leader variables `state_deployed` and `province_deployed` return
  numeric IDs. Both return `0` for an undeployed general. `state_deployed` also
  returns `0` when the deployed HQ is outside a state, such as at sea. Check
  the ID before using it as a state or province target. These values come from
  the shipped documentation. Check any movement or withdrawal behavior that
  the consuming feature relies on.
- The official 1.20.0 fix lets `division_has_battalion_in_template` match before
  the final battalion or support slot. Use the division context and a subunit ID,
  as in the trait's `unit_trigger` in `common/unit_leader/00_traits.txt`.
  Revisit compensating slot order or duplicate checks when migrating.
- Battalion adjusters now scale with the equipment and manpower status of the
  affected sub-unit. Test custom adjusters at full strength and at realistic
  shortages; a fully equipped tooltip or old 1.19.2 result is not enough.
- `essential = { ... }` determines equipment without which a sub-unit should
  not contribute its intended capability. Current 1.19.3 adds or changes these
  blocks for multiple HQ, staff, flame-tank, and support definitions. Re-merge
  full unit-file overrides and trace `essential`, `need`, manpower, unlock, AI,
  and template consumers together.

## Goal-based naval AI and faction theatres

- Naval goals define an objective type, country allow/block lists, and a
  minimum/maximum priority range. Each concrete objective supplies normalized
  importance from `0` to `1`; the score interpolates within the goal range.
- Current documented objective types include invasion support/defense, mine
  sweeping, coast defense, convoy protection, and convoy raiding. Verify new
  types against the installed file rather than extrapolating names.
- Inspect goal selection with `imgui show ai_navy`. Treat the task-force
  composition document's unresolved comments as documentation gaps, not
  guaranteed semantics.
- AI faction-theatre regions must form a connected area. `can_skip_first_region`
  permits creation when another listed region is available; it does not waive
  the connectivity requirement.

## Name lists

Use current vanilla name-list files as the structural template and current
loaded sub-unit/ship/equipment IDs as the vocabulary.

- Keep keys unique and localisation complete.
- Match list type to the consumer that reads it.
- Preserve encoding and exact punctuation in tokens.
- Do not import Millennium Dawn's modern ship classes, unit groups, tags, or
  list-count expectations unless the project explicitly depends on them.

## Verification sources

Check current installed copies of `common/ai_strategy/_documentation.md`,
`common/ai_equipment/_documentation.md`,
`common/ai_templates/_documentation.md`, and
`common/units/equipment/_documentation.md`, plus working files in
`history/units`, `common/units`, and `common/technologies`.

The Wiki explains the systems, but installed documentation and working vanilla
files decide exact current-version tokens. Re-read `launcher-settings.json`
before retaining the version-specific assumptions in this reference. The fuel
and equipment additions were source-checked in 1.19.4 (a783) on 2026-10-28.
The HQ definitions and battalion-membership guidance use the 1.20.0 (0c4f)
documentation and consumers reviewed on 2026-11-21.
The construction, air AI and HP notes use installed 1.20.2.1 (cd8b) files
reviewed on 2026-12-17. See the [patch evidence](recent-official-modding-changes.md#1202-modding-changes).
