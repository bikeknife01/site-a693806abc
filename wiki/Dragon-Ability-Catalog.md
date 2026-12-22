# Dragon ability catalog

[`data/dragon_ability_catalog.json`](../data/dragon_ability_catalog.json) is the
authoritative reference for installed dragon ability configuration and localization.
It uses client `26.12.59367`, package version code `353`, and the downloaded
resources from the December 10, 2026 snapshot. See the [build review](client-updates/2026-12-10.md) for the November 17 comparison and other client findings.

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
variants and transitive references reach 218 ability definitions, 546 effect groups,
and 810 effects. Eight progression rows have unsupported subtypes. Calculation and
Item table references remain unresolved.

## Evidence and scoring

Use catalog facts to describe the captured build. The December changes are verified
in the client files. In-game verification for those changes is pending. The site
labels the prior screenshot transcriptions as previously verified in-game wording.
Use current roster observations for player level, Stars, Habit investment, Power,
and availability. Use accepted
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

## November 22 offline report audit

The local audit for build `26.11.58533` deduplicated 50 exports into 18 report
contexts. It matched 817 Command and 1,764 Habit rows to 59 abilities. Of 922
Command rows, 64 were outside the catalog and 41 lacked a source mapping.
Rows can share an activation, so these counts cannot establish proc rates.

Of 840 Apply rows with an explicit schedule, 817 fell on listed rounds.
The 23 exceptions fell within earlier Shadowflame or Fearsome Reach status
windows. In context R13, round 7, the Instill Fear label rows at ordinals 25
and 27 recorded different target sets. The cause remains unresolved.

The local evidence is in
`Game_Details/Resources/_snapshots/2026-11-17/analysis/catalog-report-validation-2026-11-22/results.json`.
These observations apply only to the saved reports. They do not establish
behavior in build 59367 or qualify for planner scoring.

## Tests still needed

| Question | Comparison | Evidence to retain |
| --- | --- | --- |
| Proc rates and dependencies | Repeat comparable eligible opportunities at a known Habit rank. For Instill Fear, compare opportunities where the first check passes and fails, and separate status application from later damage ticks and expiries. | A denominator of independently observable eligible checks, their pass/fail outcomes, and grouping of result rows by activation. Leave unobserved opportunities out of the denominator and report them separately. |
| Target filters and priority | Swap which eligible enemy occupies the Right Flank while holding progression and other relevant inputs fixed. Include a missing or ineligible Right Flank and a priority tie. For Instill Fear, compare the candidate set and selected target for each group in the same turn. | The actual lane and eligibility of each candidate at each selection, both groups' target IDs, and the final effect recipients. This distinguishes a shared target from separate selections that can diverge. |
| Star gates and Habit progression | Compare Kalspire at 5 and 6 Stars to test branch eligibility. At a fixed Star Rank, vary only the relevant Habit skill level. Use Blazing Fury Recovery to test the value track with the same target state and known modifiers. | Independently recorded Star and Habit ranks, a qualified opportunity for the gated group, the exact effect and source slot, and the applied coefficient or a controlled outcome that distinguishes adjacent track values. |

Keep the report corroboration scoped to the saved build and observations. Use
the existing empirical review gate before any scoring change.

## Offline rebuild

```powershell
python Game_Details/Resources/_build_dragon_ability_catalog.py build --snapshot Game_Details/Resources/_snapshots/2026-12-10
python Game_Details/Resources/_build_dragon_ability_catalog.py build --snapshot Game_Details/Resources/_snapshots/2026-12-10 --check
```

The builder checks the snapshot manifest, resource marker, exact ELF and metadata
hashes, source file hashes, signed IDs, and slot keys. The roster and field-map
JSON hashes use LF line endings for reproducibility across operating systems.
The 59367 [field map](../Game_Details/Resources/dragon_ability_catalog_schema_59367.json)
pins the December binaries and reviewed resource set. Across all 14 catalog tables,
the observed protobuf tag and wire-type sets match the November capture. Stable
outer IDs and reference keys resolve through the same graph. Existing rows changed
in four source tables covering Commands, ability definitions, effect groups, and
effects. The December map reuses the November field and enum names. Exact-build
native-reader evidence remains scoped to 58533, which can still be rebuilt with
`--field-map Game_Details/Resources/dragon_ability_catalog_schema_58533.json`.
A later build needs a reviewed field map. Raw client artifacts and reports stay in
their ignored local stores.
