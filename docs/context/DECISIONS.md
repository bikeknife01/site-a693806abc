# Dragonfire decisions

## Existing decisions carried forward

This is an index to prior decisions. No new domain decision is implied by a file move.

- `6bd6e72` and the [portfolio repair plan](../../projects/recommendation-planner/TROOP_PRESERVATION_FIX_PLAN.md) establish disjoint armies unless reuse is explicitly requested.
- `2e96947` and the [recommendation contract](../../data/recommendation_rules.json) distinguish expert priors from evaluation-only examples. Check legal candidates and actual progression before applying a default.
- The [report policy](../workflows/COMBAT-REPORTS.md) separates local observations from reviewed evidence. The [Atlas guide](../../projects/strategic-atlas-overlays/README.md) limits claims to the supported server and season.
- The [collector study](../MASTER-PLAN.md) records historical research scope. It does not authorize resuming a collector or changing another repository.

## Evidence carried forward from AGENTS.md at `6f27d3b`

Preserve the dated findings below. Consult [the evidence file](../../data/installed_evidence.json) for the applicable current rows. Record any later replacement alongside its evidence and scope.

## Classified Local Findings

The 2026-10-01 local snapshot compares client `26.9.56700` (`versionCode` 326) with the 2026-09-16 snapshot of `26.9.56160`.

The following findings have already been classified and must not be reopened merely
because they originated in an installed snapshot:

- Meleys and Smoketail are user-confirmed available and their complete records are
  `cross_site_verified`; they are recommendation-eligible only with source disclosure.
- Meleys' Relentless/Physical DPS labels, Reflect limit, and related mechanics are recorded
  in her canonical profile and `data/installed_evidence.json` with that same provenance.
- Smoketail's Ember Snare naming its ongoing Fire damage as Burn is likewise
  cross-site-verified and canonicalized.
- Installed targeter and condition rows are `corroboration_only`; use them to support
  explicit ability wording, never to invent targeting semantics.
- Commander affinities and talent changes for Corlys, Criston, Daemon, young Alicent, and
  young Rhaenyra remain `staged` and `exclude` for recommendations.
- Alpha savage-dragon rows and the additional `Westeros_*` cache files remain discovery
  evidence, not proof of live activation or a map revision.

Consult `data/installed_evidence.json`, the local snapshot report, and machine-readable
manifests for exact IDs and row-level changes. New findings still require lifecycle and
recommendation-use classification before incorporation.

## December 22 — optional Commander assignments

Andy approved full Commander pairings overriding one missing affinity and
expert defaults under protected comparisons. Every army may remain unstaffed.
The [planner contract](../../projects/recommendation-planner/README.md#commander-seats)
uses official guide evidence and confirmed availability. Previously excluded
installed changes retain their classification.
