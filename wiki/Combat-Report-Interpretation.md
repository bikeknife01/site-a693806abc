# Combat report interpretation

The Combat Analyst adds auditable interpretations to the local extractor's visible
action ledger. The canonical sources of truth are
[`data/combat_report_rules.json`](../data/combat_report_rules.json) and
[`data/combat_report_observations.json`](../data/combat_report_observations.json). This
page describes the workflow; it does not duplicate their mappings.

## Evidence vocabulary

| Class | Meaning | Safe wording |
| --- | --- | --- |
| `observed` | Directly visible in a cited action, detail line, or retained frame. | “The report shows…” |
| `derived` | Deterministic calculation over observed values. | “The visible parsed total is…” |
| `inferred` | Supported interpretation not directly stated by this report. | “The evidence supports…” |
| `unknown` | Source, meaning, or completeness remains unresolved. | “The source remains unresolved.” |

Confidence is separate: `tentative`, `supported`, `corroborated`, or `disputed`. These
are review categories, not invented probabilities.

## Relationship types

- `explicit`: one report card directly names source and result.
- `ui_alias`: displayed phrases are evidenced as the same concept.
- `emitted_effect`: a named source produces a separately reported effect.
- `unnamed_result`: a separate result is attributed without repeating its source name.
- `inferred_exclusive_mapping`: controlled comparisons exclude recorded alternatives.
- `timing_correlation`: events recur at a stable offset without establishing causality.
- `unresolved`: a useful pattern exists but source or meaning remains open.

## Current rule state

Established and disputed rules are the entries with the corresponding `status` in
`data/combat_report_rules.json`. Accepted rules currently include directly displayed
results for Velar, Moondancer, Vhagar, Zivern, and Rhysarion; Vhagar's displayed
Bulwark Strength and mitigation cards; Moondancer's granted Crescent Blade to Rising
Tide mitigation chain; Crimson's Bloodscale Terror results; Rhysarion's Inspiring
Melody and Dawnsong results; and Seasmoke's Cleansing Wrath and Infectious Wrath
results. Their exact IDs, match bounds,
limitations, and portable supporting and contradicting observation references remain
in the machine data. Use the validator and generated analysis to enumerate current IDs;
do not infer an additional rule from this summary.

The 2026-11-07 installed English resources contain new action-text templates for
Evade, Redirect and Split (see [client review](client-updates/2026-11-07.md)).
They are discovery leads, not observed report cards or accepted mappings. Preserve
unrecognized report text and corroborate it with cited frames before adding rules.

## Rules for decoded collector rows

A rule can also match rows exported by the android-mem-collector, which carry decoded
values and no card text. Its optional `match.fields` lists conditions on the row itself
(the outcome type, the Apply or Expire lifecycle, and the sign of a decoded modifier such as
Instinct). The clause applies only to the row that names the rule's own dragon and ability,
and only to `explicit` and `ui_alias` rules, so another ability's row cannot be attributed
to it. A clause rides on the rule's reviewed screen observation, and the decoded-versus-screen
pairing it relies on is stated in the rule's `limitations`. In an enriched report the
annotation's `match_basis` begins "structured fields" for this form and "exact report phrase"
or "constrained report pattern" for card text, so the two kinds of evidence stay
distinguishable.

Five more rules read decoded rows this way. Dawnsong recovery and the Fiery Bonds taunt are
paired with their own cards on screen (tier 1); Gales of Power First-Strike, Silent Shade
tactical vulnerability and Cleansing Wrath Infectious Wrath are paired through another
ability's identical wording or value form, because their own cards have not yet been seen on
screen beside a decoded value (tier 2, stated in each rule's `limitations`). Over the 27
build 59110 exports placed on December 9, 2026 they annotate 11, 4, 1, 3 and 12 events
respectively, 31 in all (36 with the Zivern instinct rule). Each count is checked against
the same clause with one condition removed, which gives a different, known wrong number.

## Run and review

Before recording new evidence, follow the
[`Combat Report Capture Guide`](Combat-Report-Capture-Guide.md), especially its
single-dragon-swap protocol and local capture-note template.

```powershell
python projects/combat-report-extractor/validate_combat_report_rules.py
python projects/combat-report-extractor/combat_report_interpreter.py interpret `
  --report '<run>\combat-report.json' `
  --output '<run>'
```

Review `combat-insights.md`, then inspect `enriched-combat-report.json` for preserved
actions and annotations. Coverage warnings flow through both. `rule-candidates.json`
is a local queue and may remain unresolved. Its formation contexts and canonical source
clues correlate displayed abilities on both sides with exact dragon ability and Habit
wording. A uniquely owned ability can identify a canonical dragon behind a PvE role
label, but the correlation remains a clue until the displayed result and relationship
meet the review policy. The candidate proposal workflow is in
[`projects/combat-report-extractor/docs/CANDIDATE_REVIEW.md`](../projects/combat-report-extractor/docs/CANDIDATE_REVIEW.md).

## Empirical measurements and experiments

Every one-command ingestion writes `combat-measurements.json` and
`combat-measurements.md` from the enriched report. Reviewed definitions in
`data/combat_trial_definitions.json` identify countable RNG schedules and the accepted
rules that constitute one successful activation. Multiple result cards sharing a source
event count as one activation.

Each measurement keeps scheduled rounds, observable opportunities where the source is
positively active, and unknown opportunities that cannot safely be called failures
separate. Repeated measurements can be combined with
`combat_empirical_analyzer.py aggregate`. The output retains baseline/swap variants,
sample counts, unknown opportunities, and a Wilson interval. The interval describes
sampling uncertainty only.

Effect exposure on a later damage or Recovery sample remains correlation unless a
controlled comparison isolates the effect from troop state, target, progression, other
effects, and timing. Local measurements and aggregates remain ignored working evidence.
A reviewed aggregate may be proposed as a draft finding, but only explicitly curated
entries in `data/combat_empirical_findings.json` are canonical.

## Contribute a reviewed observation

1. Inspect the cited retained frame and exact OCR/report wording.
2. Remove account identifiers and use only a frame basename, never an absolute path.
3. Record report ID, capture date, extractor schema, round, timestamp, verbatim text,
   normalized fields, visual-review state, and coverage relevance.
4. Mark the observation `supports`, `contradicts`, or `context`. Counterevidence is
   retained even if a rule is later revised.
5. Reference the observation from a draft rule with a bounded deterministic match,
   conservative summary, limitations, and canonical ability citation.
6. Add positive and negative fixtures, run the full local tests, then explicitly change
   status only when the promotion policy in the specification is met.

Synthetic fixture examples under `projects/combat-report-extractor/tests/fixtures/` are
clearly marked and establish no live mechanic.

## Strategist handoff gate

Combat findings do not flow directly into formation recommendations. A proposal is
eligible for separate review only when the rule is `accepted` and `corroborated`, exact
canonical ability wording is compatible, limitations and counterexamples are retained,
the finding is a durable mechanic rather than an account-specific numeric outcome, and
the intended receiving file and tests are named. The handoff is a proposal; it never
automatically edits mechanics, effects, dragon profiles, recommendation data, or the
Strategist agent. Draft/disputed rules and local generated reports are ineligible. See
[`projects/combat-report-extractor/docs/STRATEGIST_HANDOFF.md`](../projects/combat-report-extractor/docs/STRATEGIST_HANDOFF.md)
for the proposal command and its explicit eligibility checks.

The same separation applies to empirical findings. The Strategist may use one only when
it is `accepted`, `corroborated`, marked `recommendation.eligible`, and has an `approved`
Strategist gate. Draft/disputed findings, local measurements, experiment summaries, and
account-specific raw values are never Strategist inputs. Eligible findings supplement
canonical ability wording; they do not replace an advertised chance or extend a PvE
sample beyond its reviewed scope.
