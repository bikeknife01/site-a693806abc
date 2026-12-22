# Combat Interaction Explorer

Dependency-free static combat timing explorer. The first slice supports two three-dragon
formations, fixed lanes, level/Star/Vanguard eligibility, shared troop context, stable
scenario URLs, a ten-round schedule, lane-aware target candidates, conservative status
state/expiry projections, probability branches, instant Recovery interactions that stay
out of persistent status state, and links to Encyclopedia evidence.
The shared browser-local player profile supplies owned allied dragons and their saved
level, Star Rank, and per-Habit progression. Scenario links retain explicit progression
and therefore remain portable without exposing the rest of the profile.

It deliberately does not claim exact damage, action order, target selection, chance
outcomes or status state before those mechanics are implemented and validated.

## Build and test

Ability names and configuration links come from the
[versioned ability catalog](../../wiki/Dragon-Ability-Catalog.md). The timeline is a
historical projection using the existing evidence model.

```powershell
python projects/combat-interaction-explorer/scripts/build.py
node --test projects/combat-interaction-explorer/tests/engine.test.mjs
```

The build consumes the generated normalized dataset at
`projects/game-data-encyclopedia/public/data/encyclopedia.json` and writes `dist/`.

The Commander selector defaults to an empty seat. A shared link can specify a Commander. Unconfirmed selections are hypothetical. [Trait and lane matches](../recommendation-planner/README.md#commander-seats) are separate from the event timeline.
