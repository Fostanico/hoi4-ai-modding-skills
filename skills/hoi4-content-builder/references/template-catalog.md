# Verified template catalog

Verified against installed Hearts of Iron IV Operation Postern 1.19.3.0 (5632)
on 2026-09-20. Paths below are relative to the installed
game root.

The 2026-12-17 review checked the [1.20.2 changes](../../hoi4-pdx-modding/references/recent-official-modding-changes.md#1202-modding-changes)
against 1.20.2.1 (cd8b). Adapt the existing templates as follows.

- For a building level at one location, reuse the plan wrapper in
  `ai-strategy-plan.txt`. Replace its alliance payload with a
  [construction target](../../hoi4-pdx-modding/references/ai-and-military-content.md#construction-targets-in-1202)
  and set the plan's active dates and exit condition.
- For a percentage HP reward in `subdoctrine.txt`, put
  [`max_strength_factor`](../../hoi4-pdx-modding/references/ai-and-military-content.md#sub-unit-hp-in-1202)
  inside the reward's sub-unit or category block.
- `dynamic-modifier.txt` illustrates a country bonus. For a penalty in one
  state use a state-compatible stat and the [country or attacker pattern](../../hoi4-pdx-modding/references/content-objects.md#dynamic-state-modifiers-in-1202).

The 2026-11-21 refresh covered the 1.20.0 (0c4f) delta. For a country
decision, event or focus that checks war contribution, use the
[documented war-participation trigger](../../hoi4-pdx-modding/references/diplomacy-factions-assets.md#war-participation)
with the existing skeleton. For Romanian overrides and division-scoped
conditions, use the [1.20.0 migration gates](../../hoi4-pdx-modding/references/version-migration.md#operation-postern-1200).
Individual template verification dates and builds remain in the manifest.

The 2026-10-28 refresh checked the 1.19.4 (a783) delta, not every historical
template again. Before building fuel AI, use the new
[threshold contract](../../hoi4-pdx-modding/references/ai-and-military-content.md#fuel-conservation-in-1194)
instead of copying `ai-strategy-plan.txt`'s generic `id`/`value` payload.
Equipment-level stat blocks and current GUI override targets are routed in the
[1.19.4 evidence map](../../hoi4-pdx-modding/references/recent-official-modding-changes.md#1194-additions-and-evidence-gaps).
The module template remains a module definition; do not insert equipment-only
blocks into it. Parameters without complete local evidence are not new verified
templates, and the manifest retains the verification build for unchanged resources.

The Korean skeleton and the expanded advanced localisation set were source-checked
on 2026-11-10 against Operation Postern 1.19.4.2 (0bdb), using
localisation/korean/ and the installed localisation documentation below.
The examples still require verification in their intended in-game consumers.

| Resource | Intended use | Installed documentation | Current vanilla consumer |
| --- | --- | --- | --- |
| `country-event.txt` | Triggered country event | `documentation/effects_documentation.md` | `events/AAT_Generic_Events.txt`, `events/WUW_Germany.txt` |
| `decision-category.txt` | Decision category | `common/decisions/_documentation.md` | `common/decisions/categories/AFG_decision_categories.txt` |
| `decision.txt` | Non-targeted instant decision | `common/decisions/_documentation.md` | `common/decisions/AFG.txt` |
| `mission-decision.txt` | Caller-started mission | `common/decisions/_documentation.md` | `common/decisions/INS.txt` |
| `national-focus-tree.txt` | One-focus country tree | effect/trigger docs plus consumer | `common/national_focus/afghanistan.txt` |
| `joint-focus.txt` | Shared joint focus with originator/member rewards | current consumer | `common/national_focus/indonesia_joint.txt` |
| `continuous-focus.txt` | Continuous-focus palette | current consumer | `common/continuous_focus/generic.txt` |
| `idea.txt` | Country national spirit | modifier docs plus consumer | `common/ideas/afghanistan.txt` |
| `law-idea.txt` | Economy/trade/manpower law | `common/idea_tags/00_idea.txt` | `common/ideas/_economic.txt` |
| `character.txt` | Country leader plus advisor | `common/characters/_documentation.md` | `common/characters/AFG.txt`, `common/characters/AST.txt` |
| `country-history.txt` | Start-date country setup | consumer; no adjacent schema | `history/countries/GER - Germany.txt` |
| `state-history.txt` | Start-date state setup | consumer; no adjacent schema | `history/states/64-Brandenburg.txt` |
| `scripted-effect.txt` | Reusable country effect | `documentation/effects_documentation.md` | `common/scripted_effects/00_scripted_effects.txt` |
| `scripted-trigger.txt` | Reusable country trigger | `documentation/triggers_documentation.md` | `common/scripted_triggers/00_diplo_action_valid_triggers.txt` |
| `diplomatic-enable-trigger.txt` | Diplomacy action enable gate | vanilla header comments | `common/scripted_triggers/diplomacy_scripted_triggers.txt` |
| `on-action.txt` | Weekly hook | `common/on_actions/_documentation.md` | `common/on_actions/00_on_actions.txt` |
| `sprite.gfx` | One DDS sprite registration | consumer; no adjacent schema | `interface/goals.gfx` |
| `localisation_l_english.yml` | English player-facing localisation skeleton | current localisation consumers | `localisation/english/*.yml` |
| `localisation_l_simp_chinese.yml` | Simplified Chinese player-facing localisation skeleton | current localisation consumers | `localisation/simp_chinese/*.yml` |
| `localisation_l_russian.yml` | Russian player-facing localisation skeleton | current localisation consumers | `localisation/russian/*.yml` |
| `localisation_l_japanese.yml` | Japanese player-facing localisation skeleton | current localisation consumers | `localisation/japanese/*.yml` |
| `localisation_l_korean.yml` | Korean player-facing localisation skeleton | current localisation consumers | `localisation/korean/*.yml` |
| `localisation-advanced/*` | Five-language colours, icons, formatted variables, scope functions, nested text, and bound-localisation examples | `documentation/loc_objects_documentation.md`, `documentation/dynamic_variables_documentation.md` | `interface/core.gfx`, current `localisation/*/*.yml`, current bound/context-aware GUI consumers |
| `collection-effect.txt` | Filtered collection iteration in a scripted effect | `common/collections/_documentation.md` | `common/factions/goals/faction_goals_short_term.txt` |
| `array-effects.txt` | Scope-array add, iterate, and cleanup effects | `documentation/effects_documentation.md` | `common/decisions/SWI.txt` |
| `event-target-caller.txt` | Save a state target and immediately fire an event | `documentation/effects_documentation.md` | `common/decisions/POL.txt`, `WTT_border_conflicts.txt` |
| `dynamic-modifier.txt` | Variable-backed country dynamic modifier | current dynamic-modifier header | `common/dynamic_modifiers/wuw_dynamic_modifiers.txt` |
| `mtth-variable.txt` | Named MTTH block consumed as `mtth:` | `common/mtth/mtth_variables.txt` comments | `common/mtth/mtth_variables.txt` |
| `scripted-localisation.txt` | Ordered conditional text with fallback | consumer; no generated schema | `common/scripted_localisation/00_scripted_localisation.txt` |
| `state-name-effect.txt` | State and province renaming effect | effect docs | `common/national_focus/china_communist_sea.txt` |
| `targeted-state-decision.txt` | Core-state-bounded targeted decision | `common/decisions/_documentation.md` | `common/decisions/AUS.txt` |
| `bookmark.txt` | Label-filtered bookmark with deterministic label order | current consumer comments | `common/bookmarks/the_gathering_storm.txt` |
| `building.txt` | Custom building definition | current building comments | `common/buildings/00_buildings.txt` |
| `bop.txt` | Balance-of-power definition | current consumer | `common/bop/PRC.txt` |
| `ability.txt` | Army-leader ability | current consumer | `common/abilities/generic_leader_abilities.txt` |
| `combat-tactics.txt` | Extra combat tactics appended to the vanilla file | current file header | `common/combat_tactics.txt` |
| `opinion-modifier.txt` | Opinion modifier | current header comments | `common/opinion_modifiers/00_opinion_modifiers.txt` |
| `scripted-diplomatic-action.txt` | Scripted diplomatic action | vanilla commented schema | `common/scripted_diplomatic_actions/scripted_diplomatic_actions.txt` |
| `ai-area.txt` | Strategic-region AI area | current consumer | `common/ai_areas/default.txt` |
| `reversed-ai-strategy.txt` | Reversed AI strategy | omitted from AI docs; current consumers | `common/ai_strategy/USA.txt`, `INS.txt` |
| `equipment-module.txt` | Designer equipment module | current module files | `common/units/equipment/modules/00_tank_modules.txt` |
| `create-equipment-variant.txt` | DLC-branched equipment variant | current history consumers | `history/countries/SIA - Siam.txt` |
| `map-mode.txt` | Scripted map mode | `common/map_modes/documentation.md` | installed documentation example; no live vanilla consumer |
| `achievement.txt` | Custom achievement file | `documentation/triggers_documentation.md` | trigger `has_completed_custom_achievement`; no vanilla `common/achievements/` folder |
| `unit-subunit.txt` | Land sub-unit | current unit files | `common/units/infantry.txt` |
| `oob-land.txt` | Start-date land OOB | current history consumers | `history/units/CZE_1936.txt` |
| `operation.txt` | Intelligence operation | `common/operations/_documentation.md` | `common/operations/00_operations.txt` |
| `intelligence-agency-upgrade.txt` | Agency upgrade branch | `common/intelligence_agency_upgrades/_documentation.md` | `common/intelligence_agency_upgrades/intelligence_agency_upgrades.txt` |
| `subdoctrine.txt` | Subdoctrine with named rewards | `common/doctrines/subdoctrines/_documentation.md` | `common/doctrines/subdoctrines/land/infantry_subdoctrines.txt` |
| `unit-leader-trait.txt` | Land personality plus assignable trait | `common/unit_leader/00_traits.txt` header | `common/unit_leader/00_traits.txt`, `ETH_traits.txt` |
| `focus-inlay.txt` | Focus-tree inlay definition | `common/focus_inlay_windows/documentation.md` | `common/focus_inlay_windows/sia_khana_ratsadon_inlay_window.txt` |
| `faction-member-upgrade.txt` | Faction member upgrade plus group | `common/factions/_documentation.md` | `common/factions/member_upgrades/member_upgrades.txt`, `member_groups/member_upgrade_groups.txt` |
| `model-animation.asset` | One animation registration | consumer; no adjacent schema | `gfx/models/animations_test.asset` |
| `model-entity.asset` | One mesh-backed entity registration | consumer; no adjacent schema | `gfx/models/buildings/bridge_railway.asset` |
| `descriptor.mod` | Portable launcher/mod metadata starting point | launcher format plus current mod descriptors | installed and local working descriptors |
| `country-tag.txt` | Tag-to-country-definition registration | current consumers | `common/country_tags/00_countries.txt` |
| `country-definition.txt` | Country color and graphical cultures | current consumers | `common/countries/Germany.txt` |
| `scientist-character.txt` | Character with a scientist role | `common/characters/_documentation.md` | `common/characters/CAN.txt` |
| `mio-organization.txt` | Country-gated MIO including a generic organization | MIO organization documentation | `common/military_industrial_organization/organizations/SLO_organization.txt` |
| `special-project.txt` | Project definition and country output | project/specialization/reward docs | `common/special_projects/projects/radar_projects.txt` |
| `raid-category.txt` | Raid UI/intelligence category | `common/raids/_documentation.md` | `common/raids/categories/raid_categories.txt` |
| `raid-type.txt` | Land raid lifecycle with four outcomes | `common/raids/_documentation.md` | `common/raids/land_infiltration_raids.txt` |
| `ai-strategy-plan.txt` | Enabled/aborted strategic AI desire | `common/ai_strategy/_documentation.md` | `common/ai_strategy/ARG.txt` |
| `ai-equipment-design.txt` | AI equipment role and target variant | `common/ai_equipment/_documentation.md` | `common/ai_equipment/SOV_planes.txt` |
| `ai-division-template.txt` | AI division role and target battalions | `common/ai_templates/_documentation.md` | `common/ai_templates/templates_INS.txt`, `generic.txt` |
| `oob-air-wing.txt` | Start-date air wing | current history consumers | `history/units/AFG_1939_air_legacy.txt` |
| `faction-rule.txt` | Faction member-rule trigger | `common/factions/_documentation.md` | `common/factions/rules/faction_set_goal_rules.txt` |
| `faction-template.txt` | Faction manifest, icon, goals, and rules | `common/factions/_documentation.md` | `common/factions/templates/government_of_national_defense.txt` |
| `faction-goal.txt` | Short-term faction goal lifecycle | `common/factions/_documentation.md` | `common/factions/goals/faction_goals_short_term.txt` |
| `unit-name-list.txt` | Country equipment/name pool skeleton | current consumers | `common/units/names/00_FRA_names.txt` |
| `kits/focus-event-idea` | Focus to event to idea chain | rows above | rows above |
| `kits/scripted-gui-modal` | Player-context modal with dirty refresh and close callback | `common/scripted_guis/_documentation.md` | vanilla scripted-GUI and sprite consumers |
| `kits/decision-category-cover` | Decision-category GUI with a `500x220` PNG covering the complete native description frame and an overlaid text region | `common/scripted_guis/_documentation.md`, `common/decisions/_documentation.md` | current vanilla decision-category scripted-GUI consumers; field-tested `500x220` cover layout |
| `kits/targeted-state-event` | Targeted decision to saved-state event chain | decision/effect docs | `common/decisions/AUS.txt`, `POL.txt`, current event consumers |
| `kits/frontend-background` | Selectable main-menu background and thumbnail registration | current database comments | `common/frontend/backgrounds/base_backgrounds.txt`, `interface/small_background.gfx` |
| `kits/named-ace-operative` | Script-only named ace plus fixed-portrait custom operative | effect/modifier docs and sibling `aces-operatives.md` | `events/USA.txt`, `events/AAT_Denmark.txt`, `common/unit_leader/00_traits.txt`, ace/operative GFX consumers |
| `kits/music-track` | OGG track added to the base music station | consumer; no adjacent schema | `music/music.asset`, `music/_songs.txt` |
| `kits/technology-equipment-chain` | Technology, inherited equipment variant, technology sprite, and localisation | technology/effect documentation plus consumers | `common/technologies/infantry.txt`, `common/units/equipment/infantry.txt`, `interface/Technologies.gfx` |
| `kits/game-rule-startup` | Game rule cached once per human country through a startup event and country flag | `common/on_actions/_documentation.md`, trigger documentation | `common/game_rules/00_game_rules.txt`, `common/on_actions/00_on_actions.txt`, `events/AAT_Sweden.txt` |
| `scripts/generate-gfx-manifest.ps1` | Deterministic sprite and optional focus-shine manifest | consumer; no adjacent schema | `interface/goals.gfx`, `interface/goals_shine.gfx` |
| `scripts/new-country-scaffold.ps1` | Staged country/tag/history/character/localisation generator | current consumers | `country_tags/00_countries.txt`, `countries/Germany.txt`, `history/countries/GER - Germany.txt` |
| `assets/template-manifest.json` | Machine-readable inventory, provenance, target build, runtime status, and required checks for every template and kit | this catalog | `scripts/validate-template-manifest.ps1` |
| `scripts/build-template-manifest.ps1` | Deterministic manifest rebuild after a reviewed catalog change | this catalog | `assets/templates/`, `assets/kits/` |
| `scripts/validate-template-manifest.ps1` | Reject missing, duplicate, stale, or incompletely described template resources | manifest schema in script | `assets/template-manifest.json` |

## Project engineering templates

These templates describe the mod being built rather than HOI4 database syntax:

| Resource | Intended use |
| --- | --- |
| `mod-technical-guide.md` | Durable architecture, identifiers, lifecycle, compatibility, and test contract |
| `development-handoff.md` | Current change state, evidence, risks, and concrete next actions |

## Boundaries

- These are structural skeletons, not globally correct gameplay defaults.
- Reuse an established project guide or handoff instead of creating duplicate
  documentation. The engineering templates are starting points only.
- The basic localisation templates intentionally share the same keys. Copy each
  requested language into its matching `localisation/<language>/` directory,
  translate values only, and preserve scripted tokens, variables, icons, and
  color codes exactly. The skill instructions remain English; these files are
  player-facing output templates.
- Advanced localisation templates are demonstrations, not a single drop-in
  feature. Replace `MOD`, define `MOD_example_modifier`, and copy only entries
  whose real consumer provides the required country scope or bound parameters.
  A token being documented does not make every GUI textbox context-aware.
- `GER`, state `64`, state `999`, province `1`, and every `MOD`
  identifier are deliberate replacement markers.
- The state template is not a complete map-change kit. Follow the map/history
  workflow and verify every numeric ID.
- The on_action template uses the verified country-specific `on_weekly_TAG`
  form. Prefer an event-driven caller when the real design allows it, and never
  migrate a daily invariant merely because a weekly skeleton exists.
- The decision-category cover kit keeps a `500x200` GUI container and places an
  exact `500x220` PNG at `{ x = 5 y = -18 }`; do not resize the container to
  the texture. Keep the ordinary `<category>_desc` localisation value as one
  space so the engine does not expose a missing/empty description, and put all
  visible prose in the GUI text key. PNG support here is consumer-specific and
  does not override the DDS-only loading-screen rule.
- Recheck this table after a HOI4 update. Current vanilla consumers are the
  practical authority when generated documentation and runtime behavior differ.
- The modal kit is statically verified but still requires an in-game click test
  after it is copied, renamed, and wired to a real caller.
- The targeted-state kit is statically verified but still needs an in-game
  target-selection and both-event-options test after identifiers are replaced.
- The country generator deliberately omits flags, state ownership, OOB, focus,
  ideas, and AI. Its output is a staging scaffold, not a playable country by
  itself.
- The bookmark template's tag, labels, idea, focus, localisation, date, and
  picture are placeholders. Include only filters the intended selection UI
  needs.
- The model templates register exported resources; they do not create a mesh,
  animation rig, material, entity consumer, or graphical-culture fallback.
- Descriptor path handling differs between the launcher-side `.mod` file and a
  Workshop `descriptor.mod`; discover the real target and do not copy a local
  absolute path into a distributed descriptor.
- MIO includes, scientist traits/specializations, project tags/rewards, raid
  targets/resources, AI roles/modules, OOB IDs, faction manifests/goals/rules,
  and unit categories are version-sensitive placeholders. Replace them only
  with tokens proven in the target build and dependencies.
- The frontend kit requires full and thumbnail DDS files named exactly after
  the database/GFX registrations. PNG loading screens failed a 1.19.2 runtime
  test even when pixel-identical and correctly registered. Current vanilla DDS
  examples are 1920x1440 and 192x144 respectively. The kit deliberately does
  not override `frontendmainview.gui`.
- The named ace/operative kit uses placeholders for country tag, names, assets,
  nationality, modifiers, and localisation. Ace portraits need tag-specific
  aliases and cannot be selected directly by `add_ace`; operative portraits
  use direct `GFX`, while trait icons resolve as `GFX_trait_<trait ID>`.
- The music kit requires `music/MOD_track.ogg`. It adds a track to
  `base_music`; a custom station needs additional GUI and station resources.
- The technology/equipment kit extends the vanilla infantry-equipment archetype.
  Replace every stat, year, folder position, parent, category, localisation,
  and icon for the intended equipment family. The verified field is
  `enable_equipments` (plural), and cross-tree prerequisites use
  `dependencies = { technology = 1 }`. The kit requires
  `gfx/interface/technologies/MOD_advanced_infantry_equipment.dds` and an
  in-game technology-tree and production test.
- The game-rule kit caches the selected option one hour after `on_startup` for
  each human-controlled country. Later features should test
  `has_country_flag = MOD_content_enabled`. Rework the target set for AI-only,
  country-specific, observer, or multiplayer-host semantics; do not assume a
  global startup hook already has country scope.
- Combat tactics are one vanilla file, not a folder. Append new `tactic_*`
  blocks. Do not replace the vanilla `phases` list unless copying the whole
  current file.
- Focus inlays also need a GUI `containerWindowType` named `window_name` and an
  `inlay_window` block in the focus tree. Sprite names in the template are
  placeholders.
- Faction member upgrades must keep `upgrade_type` on a code-supported token
  such as `faction_member_upgrade_manpower`. Split the copied file into the
  upgrade and member_groups directories.
