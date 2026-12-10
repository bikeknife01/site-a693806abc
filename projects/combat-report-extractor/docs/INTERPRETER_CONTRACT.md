# Combat Analyst deterministic boundary

The interpreter accepts extractor reports with schema version `1.0.0`. It never
changes an input action. Each enriched event contains the original action under
`source_action` and receives an ID constructed as:

```text
event.<first 16 hex characters of SHA-256(canonical input report)>.<zero-based position, six digits>.<first 12 hex characters of SHA-256(canonical action)>
```

Canonical JSON uses UTF-8, sorted object keys, compact separators, and preserves list
order. Generated lists are ordered by input position, then stable rule or candidate ID.
No generated file contains a run timestamp. Consequently, identical reports, rules,
and observations produce byte-identical outputs.

The fixture `tests/fixtures/combat_report_v1.json` locks the existing extractor
boundary. `tests/fixtures/interpreter_synthetic.json` deliberately includes source
activations, separately reported results, an ambiguous result, and an unmatched result.
It is synthetic evidence and does not establish a game mechanic.

Recordings, extracted frames, OCR manifests, and generated runs remain excluded by the
repository ignore rules. Test fixtures contain only synthetic or already-minimized
extractor data.

## Field clauses on decoded rows

A rule may carry an optional `match.fields`: a non-empty list of `{field, operator, value}`
conditions on the event itself, all of which must hold. Fields are dotted paths from the
action root and are limited to the vocabulary in `validate_combat_report_rules.py`
(currently the decoded outcome type, lifecycle, the `statModifier_` additive flag and
instinct value, the `turnPriorityModifier_` turn priority, the `dmgReceivedModifier_` damage
modifier, the `recoveryReceivedModifier_` recovery modifier, and the row's `recovery` figure
of an `android-mem-collector` row); operators are `equals`, `less_than` and
`greater_than`, and ordering operators need a numeric field. A clause is allowed only on
`explicit` and `ui_alias` rules whose `source.dragon` and `source.ability` are both non-null
(the interpreter treats a null source field as a wildcard, so without them the clause would
annotate any row carrying those fields); the rules schema restricts `field` and `operator` to
the validator's vocabulary. A clause is evaluated on the row that is both source and result,
so another row of the same dragon and round never supplies its fields. An absent or null
field fails the clause; it is never read as zero. Report phrases and patterns are unchanged
and a rule that has both matches on either; `match_basis` begins "structured fields" for the
decoded form, and each added clause raises specificity by one only when the structured
fields are what matched; a link matched on report text ranks exactly as before clauses existed. Introduced with tool version
1.2.0; the evidence standard for a clause is the rule's reviewed observation plus the
collector pairing named in the rule's `limitations`. Regression: `tests/fixtures/collector_rows_v1.json`
and `FieldClauseTests` in `tests/test_interpreter.py`.

### Second slice (tool version unchanged)

Five more rules carry clauses on the same mechanism: Dawnsong recovery (a Recover Apply row
with `recovery` above zero), Fiery Bonds taunt (a TargetingMod Apply row), Gales of Power
First-Strike (a TurnPriority Apply row with positive `turn_priority`), Silent Shade tactical
vulnerability (a DamageReceivedMod Apply row with positive `damage_mod`) and Cleansing Wrath
Infectious Wrath (a RecoveryReceivedMod Apply row with negative `recovery_mod`). The Apply
condition keeps Expire rows out, the sign keeps opposite-direction rows out, and the rule's
source dragon and ability keep other abilities' rows of the same shape out. A condition the
operators cannot express (a list such as `affected_damage_types`, or a target pool equal to
the caster) is named in the rule's `limitations`, not tested. Regression:
`SecondSliceFieldClauseTests` and `PlacedExportTests` in `tests/test_interpreter.py`.
