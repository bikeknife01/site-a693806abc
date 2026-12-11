# Dragon ability catalog

[`data/dragon_ability_catalog.json`](../data/dragon_ability_catalog.json) is the
authoritative reference for installed dragon ability configuration and localization.
It uses client `26.11.58533`, package version code `347`, and the downloaded
resources from the November 17, 2026 snapshot.

## Lookup

```powershell
python Game_Details/Resources/_build_dragon_ability_catalog.py show --dragon Daemoros --ability "Instill Fear"
```

Omit `--ability` to retrieve the whole kit. The command resolves definition links
locally. A search-only reader can find the dragon under `dragons`, find the Command or
ordered Vanguard/Habit slot in `abilities`, and follow each `table` and `key` pair
under `definitions`. Cite the client version, template key, and decisive definition
and field. For example, Instill Fear's second group
`effectgroup_habit_epic_instillfear_enemy_02` records
`ActCheckType: PreviousCheckAlsoPass` and a configured chance progression of `1.0`.
Include the preceding-check setting when interpreting that value.

| Catalog field | Interpretation |
| --- | --- |
| Slot names and descriptions | Captured English locale with base and delta merged. `text` preserves markup and template tokens. `display_text` removes markup for display. |
| Ability levels, ranks, groups, and effects | Ordered references as serialized. Follow the selected definition for a variant. A position alone does not establish the player's equipped rank. |
| Trigger, targeter, and condition fields | Configured checks, ranges, filters, priorities, rounds, duration, and effects. Keep runtime order unresolved where the proof stops at deserialization. |
| Progression values | Ordered doubles and source/slot references where present. Inspect the separate source progression and keep unsupported subtypes or unvalidated indices explicit. |
| Missing or unresolved fields | An omitted field has no catalog value. An explicit empty reference is `null`. An unresolved reference retains its key and signed ID. |

The graph covers 38 dragons, 38 Command slots and 228 Vanguard/Habit slots. Direct
variants and transitive references reach 218 ability definitions, 545 effect groups,
and 809 effects. The field map distinguishes native-reader verified fields from names
read from retained generated declarations. Eight progression rows have unsupported
subtypes. Calculation and Item table references remain unresolved.

## Evidence and scoring

Use catalog facts to describe the captured build. Use current roster observations for
player level, Stars, Habit investment, Power, and availability. Use accepted
[empirical findings](../data/combat_empirical_findings.json) within their scope for
runtime claims. A configured target filter, chance, or duration alone does not
establish live execution, server selection, proc frequency, stacking, or damage.

The older [dragon profiles](../data/dragons/), [wiki transcriptions](dragons/), and
ad hoc updates are historical references. Their exact wording and normalized fields
remain available to the existing planner, counter model, and combat timeline. Treat
disagreements as build-specific or unresolved until reviewed. Present the validated
planner report with its candidate IDs and ranking, and flag any decisive mechanic
the catalog does not corroborate. Catalog facts have no scoring weight until the
relevant mechanics are validated.

The encyclopedia displays configuration and localization first. The Combat Explorer
and Counter Assistant link to the same records and label their existing projections
and scoring evidence as historical.

## Offline rebuild

```powershell
python Game_Details/Resources/_build_dragon_ability_catalog.py build --snapshot Game_Details/Resources/_snapshots/2026-11-17
python Game_Details/Resources/_build_dragon_ability_catalog.py build --snapshot Game_Details/Resources/_snapshots/2026-11-17 --check
```

The builder checks the snapshot manifest, resource marker, exact ELF and metadata
hashes, source file hashes, signed IDs, and slot keys. The roster and field-map
JSON hashes use LF line endings for reproducibility across operating systems.
A later client build needs a reviewed field map passed via `--field-map`. The current map points to the saved
November 22 collector review at revision `3dc93418e6a199227680ab3138db9861c52a503c`
and its native-reader proof. The packaged web tools and lookup command consume the
generated JSON. Raw client artifacts and reports stay in their ignored local stores.
