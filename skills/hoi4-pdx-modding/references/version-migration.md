# Version migration

The current migration notes use installed Operation Postern v1.20.2.1.0f3f
(cd8b) and official patch notes, checked on 2026-12-17. Earlier sections
retain their historical evidence. Verify exact syntax against the target
build's documentation and vanilla consumers.

## Migration order

1. Record old and new game versions, DLC assumptions, dependencies, playset,
   launcher `.mod`, `descriptor.mod`, and every `replace_path`.
2. Run the sibling review skill's `audit-vanilla-overrides.ps1`. Exact-path
   overrides are forks of vanilla files: compare the complete new vanilla file,
   not only the block the mod originally changed.
3. Classify each change as parser/schema, lifecycle, scope, database content,
   GUI/GFX, map/history, AI, media, or balance. Patch notes locate likely
   changes; generated documentation and a current consumer prove syntax.
4. Merge new vanilla containers, callbacks, defaults, fallbacks, and DLC gates
   into retained overrides. Remove an override when an additive file can express
   the same mod behavior.
5. Validate only the affected paths. Follow
   [test-mod.md](../../hoi4-content-builder/workflows/test-mod.md) before
   launching HOI4; a source-only refresh does not require a launch. When an
   in-game run is needed and authorized, check its fresh `error.log` and the
   smallest affected path. A clean parser does not prove runtime behavior.

## Current high-risk gates

### Operation Postern 1.20.1 through 1.20.2.1

Read the [1.20.2 evidence table](recent-official-modding-changes.md#1202-modding-changes)
for the new fields and diagnostics. For a mod built on 1.20.0, follow the
rows that match the files it overrides or the symptoms it exhibits.

| Affected feature | What to compare |
| --- | --- |
| Romanian focus pack | [1.20.1](https://store.steampowered.com/news/app/394360/view/684145170657053027) fixed focus and decision conditions, advisor changes and army HP. Trace `ROM_improve_army_medical_care` in `common/national_focus/romania_ttbe.txt` through `ROM_army_strength_factor` to `army_strength_factor` in `common/dynamic_modifiers/ttbe_dynamic_modifiers.txt`. Keep this country modifier distinct from the new sub-unit stat. For 1.20.2, merge `ROM_ai_behavior` options from `common/game_rules/00_game_rules.txt` with `common/ai_strategy_plans/ROM_TTBE_alternate_strategy_plans.txt`. |
| AI construction or aircraft allocation | Compare ENG, GER and SOV plans under `common/ai_strategy`. Check location type, overlapping date windows and the [sum of active level targets](ai-and-military-content.md#construction-targets-in-1202). For an override of `00_defines.lua` preserve the [air AI release cap](ai-and-military-content.md#air-ai-redistribution-in-1202). |
| Doctrine and tech HP | Review percentage rewards in `infantry_subdoctrines.txt`, sea subdoctrines and `NSB_armor.txt`. Check the [valid bonus block](ai-and-military-content.md#sub-unit-hp-in-1202) before changing `max_strength`. Leave intentional flat and equipment stats intact. |
| Combat and ideas | Audit [state modifier targets and cleanup](content-objects.md#dynamic-state-modifiers-in-1202). The patch also fixes spirits containing only DLC-gated modifiers, country-targeted naval attack, defence and spotting, and ship recovery chance. Check for duplicate compensation before retuning values. |
| Crashes and multiplayer | 1.20.2 addresses invalid war goals at peace conferences. [1.20.2.1](https://steamcommunity.com/games/394360/announcements/detail/719049969795862564) addresses facility destruction during active research, unintended multiplayer kicks and non-host problems lowering subject autonomy or reinstating an exiled government. Match build, action and host role to the report before attributing a failure to a mod. |

### 1.20.3 Open Beta

The [10 December announcement](https://store.steampowered.com/news/app/394360/view/719049969795859608)
identifies `1.20.3.0.7728 (e297)` as an `open_beta` build. Its rendering,
memory and font changes and removal of Windows DX9 support apply to that
branch. For beta-specific GUI or shader reports, record the actual build,
renderer, resolution, UI scale and language. Compare font wrapping, clipping
or shader output in the affected window under matching conditions. Keep
1.20.2.1 results separate. This audit did not install or test the beta.

### Operation Postern 1.20.0

Start with the [1.20.0 evidence map](recent-official-modding-changes.md#1200-additions-and-documentation-catch-up).
For a 1.19.x upgrade, prioritize the affected paths:

- **Romanian focus trees and history.** `common/national_focus/romania_ttbe.txt`
  defines `ba_romanian_focus` for ROM with `has_dlc = "To The Bitter End"`.
  `common/national_focus/romania.txt` carries the older `romanian_focus`.
  Check selection, cross-country focus references and `history/countries/ROM - Romania.txt`
  with both DLC configurations. Re-merge the character and MIO files
  (`common/characters/ROM.txt` and
  `common/military_industrial_organization/organizations/ROM_organization.txt`)
  where the mod overrides them. Paradox lists changes to both in the base game.
- **Romanian International Cooperation.** Follow `ROM_diplomacy_category` in
  `common/decisions/categories/ROM_decision_categories.txt` through
  `common/scripted_guis/ROM_diplomacy_scripted_gui.txt` and
  `interface/ROM_diplomacy.gui`. Retain the category's DLC gate and check
  `common/on_actions/17_ttbe_on_actions.txt` and `events/TTBE_Romania.txt` for
  callers and lifecycle. Infantry technology overrides should account for the
  hidden `TtbE_river_fleet_tech` in `common/technologies/infantry.txt` and its
  focus reward.
- **Trigger behavior.** Replace a war-score proxy only if the intended metric
  is a country's share of its side's effort. For battalion or support-company
  membership, review slot-dependent workarounds in division-scoped trait, raid,
  and focus conditions. If a native check is needed, use a single template
  with the matching subunit before the last slot.
- **Eastern Front, AI and other overrides.** Review state 93 (Volyn) in
  Reichskommissariat Ukraine setup and re-merge affected state-history forts.
  Check `common/ai_strategy` and `common/ai_templates` overrides for the
  countries covered in the official notes. Check generic versus country
  decision scoring if your mod customizes that competition, and compare any
  overridden research-tab shortcut tooltips with the current vanilla values.

### Operation Postern 1.19.4

Start from the [evidence-qualified change map](recent-official-modding-changes.md#1194-additions-and-evidence-gaps).
For 1.19.3-to-1.19.4 migrations, prioritize full GUI overrides containing these
current native names (paths are relative to the game root):

| Vanilla file | Controls that an old override can omit |
| --- | --- |
| `interface/nationalfocusview.gui` | `mini_map_clip`, `mini_map`, `minimap_border`; the inset is read by native code |
| `interface/countrytradeview.gui` | `auto_import_checkbox`, budget/slider controls, `auto_import_priority_window` |
| `interface/countryconstructionsview.gui` | `repair_order_window`, `repair_order_reset_queue_button` |
| `interface/countryintelligenceagencyview.gui` | queued-upgrade `queue_badge`, `queue_badge_text` |
| `interface/countrydiplomacyview.gui` | `edit_auto_response`, `recall_volunteers` |
| `interface/command_character_view.gui` | `command_character_view_filter_button`, advisor category sprite |

Merge the owning containers and referenced GFX from current vanilla, preserving
the mod's intended layout. A copied button name alone does not reproduce native
behavior. Do not infer a generic PDX API for automatic trade, volunteer recall,
or queueing from the presence of a GUI control.

For equipment, compare `tank_chassis.txt`, modules, affected battalions,
technologies and doctrine rewards together. Preserve equipment-level
`module_add_stats_multiplier` and `scaled_by_reliability` when merging a full
override. The new maximum casualty trickleback is defined in
`common/defines/00_defines.lua`; a large displayed bonus need not bypass it.
Do not retune a mod by copying selected patch-note numbers without its consumers.

Audit state-variable math workarounds and hidden advisor modifier text against
the corresponding engine fixes. The 1.19.4 audit lacked complete schemas for
`overlord_fights`, `set_major.immediate_status_update` and
`module_multiply_stats_multiplier`. See the [1.20.0 evidence map](recent-official-modding-changes.md#1200-additions-and-documentation-catch-up)
for the documented border-war placement and the remaining gaps. Verify the
intended load path before declaring compatibility in a descriptor.

### Operation Postern 1.19.3

For a 1.19.2-to-1.19.3 migration, audit these paths before broad testing:

- Full overrides of `common/on_actions/00_on_actions.txt` must retain
  `on_navy_leader_won_combat` and `on_navy_leader_lost_combat`. Both use
  `THIS = admiral`, `FROM = owner country`, and `FROM.FROM = combatant`.
- Naval-combat content can use
  `is_fighting_in_strategic_region = <strategic region ID>` only from a
  combatant scope. Do not substitute an AI-area token.
- `set_autonomy` paths that should preserve a target country's existing
  subjects need `keep_subjects = yes`; test both subject ownership and war
  state after the transition.
- The 1.19.3 generated Markdown omitted the new core-state operators and Army
  HQ tokens. If targeting 1.19.3, distinguish evidence from that build from the
  [documented 1.20.0 forms](recent-official-modding-changes.md#1200-additions-and-documentation-catch-up).
- Full unit-file overrides must be compared against current `essential`
  blocks. Rebalance battalion adjusters at partial equipment/manpower,
  because 1.19.3 scales their effect with sub-unit readiness.
- Recheck custom facility construction costs and infrastructure interaction;
  do not carry 1.19.2 numeric defaults forward by memory.

Patch 1.19.3 also fixes one native crash path for undersized modded text
buffers. It does not prove that long localisation fits: keep multilingual
wrap, clipping, and overflow tests.

### Selectable frontend backgrounds

Current `common/frontend/backgrounds/base_backgrounds.txt` defines one key per
`gfx/loadingscreens/<key>.dds`. A scalable thumbnail also requires
`GFX_<key>_small`, normally pointing to
`gfx/loadingscreens/<key>_small.dds`. Optional fields are `dlc_allowed`,
`locale`, and `gfx`. The current vanilla `load_1.dds` and
`load_1_small.dds` are 1920x1440 and 192x144 respectively; match those current
consumer dimensions unless a verified custom `gfx` path intentionally changes
the full-size behavior.

Treat DDS as mandatory in `gfx/loadingscreens`. A 1.19.2 runtime test converted
21 working uncompressed RGBA DDS loading screens to pixel-identical RGBA PNGs
and updated every known `.gfx` path; the engine failed to load them. Restoring
the original DDS files and registrations restored the supported contract.
Ordinary GFX sprites accepting PNG does not imply that the loading-screen
database accepts PNG.

Current `interface/frontendmainview.gui` contains the `change_background`,
`background_selection`, and `available_background` containers. A mod that
retains an older full-file override without these containers removes current UI
behavior and may destabilize the frontend. Prefer additive background/GFX files
and keep vanilla `frontendmainview.gui` unless the mod truly changes the layout.

### Bookmarks

Current `common/bookmarks/the_gathering_storm.txt` documents `filters = {
label }`, per-country `label = { ... }`, deterministic `label_order`,
`sort_unplayed_first`, `include_majors_in_minor_list`,
`apply_filter_to_majors`, `apply_filter_to_other_country`, and
`scrollable_country_list`. Older guidance claiming that label order cannot be
controlled is obsolete. Use the content-builder `bookmark.txt` skeleton.

### Regimental and divisional support

Current `common/units/fire_support.txt` uses
`allowed_battalion_groups = { ... }`, category
`category_regimental_support_battalions`, and `divisional = no` for regimental
support. Current divisional-support consumers such as `artillery.txt` use
`regimental = no`. Do not invent `regimental = yes`; copy the current consumer
matching the intended slot and DLC.

### Army headquarters

Current `history/general/taog_hq_template.txt` runs inside
`every_possible_country`, gates on `has_dlc = "Thunder at Our Gates"`, and
includes a generic fallback `division_template` with `is_army_hq = yes`.
Country-specific additions must preserve a working fallback. A full override of
this file must be re-merged after updates so newly added countries and fallback
logic are not lost.

## Tables and advanced systems

- Modifier and define lists from an old guide are search seeds only. Rebuild
  modifier facts from current `documentation/modifiers_documentation.md`, then
  find a current consumer of the same object type. Read current define files
  directly and never carry numeric balance defaults forward by memory.
- Collections, doctrines, factions, raids, special projects, scientists,
  focus inlays, math expressions, MIOs, and AI templates already have routed
  installed documentation in `vanilla-documentation-map.md`. Recheck the exact
  database document and a current consumer before promoting a tutorial snippet.
- Map and history migrations require complete ID-domain checks. GUI, GFX,
  models, music, and shaders require resource-chain checks plus runtime tests.
- Consumer goods still combine `consumer_goods_expected_value` with
  `(1 - consumer_goods_factor)`. Keep both tokens.
- Custom achievements belong in `common/achievements/` with `unique_id`, not
  in `common/achievements.txt`.

## Evidence paths

- `common/frontend/backgrounds/base_backgrounds.txt`
- `interface/frontendmainview.gui`
- `interface/small_background.gfx`
- `common/bookmarks/the_gathering_storm.txt`
- `common/units/fire_support.txt`
- `common/units/artillery.txt`
- `history/general/taog_hq_template.txt`
