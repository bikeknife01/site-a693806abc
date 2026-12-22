# Ownership and interfaces

[Domain rules](../../data/recommendation_rules.json) own machine-readable choices.
The [handoff](../../RECOMMENDATION_HANDOFF.md) explains mechanics. The
[planner](../../projects/recommendation-planner/README.md) owns inputs, outputs and validation.
The [Strategist](../../.github/agents/dragonfire-strategist.agent.md) owns response behavior.
The [root](../../AGENTS.md) governs repository workflow. Each change starts at its owner.

Counter and the planner share [competitive eligibility](../../projects/shared-data-foundation/src/competitive-policy.mjs).
[Counter](../../projects/counter-picking-assistant/README.md#pvp-eligibility) applies
the PvP Rare rule before limiting tactical results. The planner owns strategic
qualification and expert-prior selection.

Local combat evidence stays separate from canonical data. Follow the [report route](../workflows/COMBAT-REPORTS.md).
Preserve contradictory evidence, uncertainty and review decisions. Verify the impacted
consumer before describing a change as effective. Keep published outputs reproducible from
[their build inputs](../../.github/workflows/pages.yml).

The repository map below is preserved from `AGENTS.md` at `6f27d3b`. All paths are relative to the repository root.

## Repository Map

- `RECOMMENDATION_HANDOFF.md`: compact discovery and reasoning handoff for formation recommendations.
- `data/dragons/*.json`: canonical normalized dragon profiles.
- `data/game_mechanics.json` and `data/effects.json`: shared mechanics and status definitions.
- `data/dragon_application_knowledge.json`: installed-client roster, progression, ability templates, and evidence status.
- `data/live_updates.json`: first-party client discoveries that may not yet be screenshot-complete or live.
- `wiki/`: human-readable source-audited documentation.
- `.github/agents/dragonfire-strategist.agent.md`: the user-facing Strategist agent definition.
- `.github/agents/dragonfire-combat-analyst.agent.md`: the local report interpretation and evidence-review workflow.
- `data/combat_report_rules.json` and `data/combat_report_observations.json`: canonical reviewed report mappings and portable evidence.
- `data/community_simulation_reference.json`: reviewed public simulator constants,
  benchmarks, and formation hypotheses for sensitivity checks; not a live combat formula.
- `.agents/skills/add-dragon/`: screenshot-complete dragon ingestion workflow.
- `Game_Details/Resources/`: extraction scripts plus the historical working resource set.
- `Game_Details/Resources/_snapshots/`: ignored, local-only installed-client snapshots and their analyses.
- `projects/recommendation-planner/`: deterministic single-formation, portfolio, and
  multi-matchup planning with validated JSON and Markdown reports.
- `projects/roster-ingestion/`: evidence-aware Formation Forge and screenshot roster
  ingestion that emits planner-ready profiles.
- `projects/`: data foundation, encyclopedia, combat explorer, counter assistant, and related tools.
