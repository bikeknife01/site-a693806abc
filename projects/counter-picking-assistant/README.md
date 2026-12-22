# Counter-Picking Assistant

Dependency-free, evidence-first static matchup planner. It extracts explicit enemy damage,
harmful-status and Recovery threats, filters to the selected roster, evaluates every legal
three-dragon lane permutation, and returns formations with one shared troop type, exact
counter wording, uncovered-risk disclosure, Encyclopedia links, and Combat Explorer export.
The shared browser-local player profile stores owned dragons, levels, Star Ranks, and
per-Habit levels. Each exported dragon entry also includes its array of verified positive
troop affinities as `preferred_troops`. Verified level/Star gates affect eligibility; saved
Habit levels determine documented chance tracks. Rankings expose their contributions from threat coverage,
reliability, timing, explicit producer/payoff chains, lane fit, control, and troop fit.

The assistant treats same-lane pressure, lane/breed priorities, directional Vanguard support,
Round 1-10 schedules, and status prerequisites as evidence. Unknown proc order, damage
formulas, and adjacency geometry remain unresolved rather than being guessed.

Enemy lanes may be left unknown. The result then reports lower input confidence and scores
only documented threats. Two proposed counters can be compared side by side. Real match
outcomes can be saved and exported from browser-local storage under the observed-match
schema; observation records are deliberately marked `scoring_effect: none` and do not alter
recommendations without a separate reviewed calibration change.

It does not predict wins, invent damage totals, or collapse all contexts into a universal
dragon tier score.

## PvP eligibility

The [shared policy](../shared-data-foundation/src/competitive-policy.mjs) reads
[competitive viability](../../data/recommendation_rules.json) for both Counter and
the planner. Counter resolves context from the entire selected active roster, including
assumed progression. Check your profile before relying on it. The engine requires
the bound policy as its sixth argument for PvP. A missing or invalid policy blocks
PvP suggestions. Defender and POI scoring stay independent.

Counter keeps tactical order within eligible trios. It shows up to three eligible
cards and separately lists up to three excluded higher-ranked options with reasons.
Only eligible cards feed comparisons and new observations. Input confidence describes
enemy information. For expert priors, Power comparison, strategic qualification or
disjoint deployments use the [planner](../recommendation-planner/README.md).
Manage profile records deployable Commanders. The counter list compares direct coverage and troop safety before full pairings with at least two positive affinities, then dragon score and partial matches. Commander evidence appears separately in comparisons and observations. The Rare check itself is unchanged. See [Commander seats](../recommendation-planner/README.md#commander-seats).

The [nine-dragon regression](../shared-data-foundation/tests/endgame-counter.json)
is also a saved planner CLI input. The first three tactical options fail the endgame
Rare rule. Malachite, Seasmoke and Kalspire must remain available as Cavalry.

## Build and test

Counter ability links open the
[versioned ability catalog](../../wiki/Dragon-Ability-Catalog.md) in the encyclopedia.
The ranking engine continues to use the historical scoring evidence.

```powershell
python projects/counter-picking-assistant/scripts/build.py
node --test projects/counter-picking-assistant/tests/engine.test.mjs
```
