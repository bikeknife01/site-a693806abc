# Find the governing source

Start from [CURRENT](CURRENT.md). Pick the route that answers the question. Stop at sufficient
evidence or identify the exact missing fact. Read further on conflict, risk or dependency.

| Question | Read first | What settles it |
| --- | --- | --- |
| Which formation can I deploy? | [Rules](../../data/recommendation_rules.json), [handoff](../../RECOMMENDATION_HANDOFF.md), [planner](../../projects/recommendation-planner/README.md) | Confirm roster and objective. Return the validated report and preserve candidate IDs. Check strategic qualification separately. |
| Why did Counter exclude a PvP trio? | [Eligibility](../../projects/counter-picking-assistant/README.md#pvp-eligibility), [fixture](../../projects/shared-data-foundation/tests/endgame-counter.json) | Check the selected profile and context. Use the planner for full strategic qualification. |
| How should roster screenshots be handled? | [Roster ingestion](../../projects/roster-ingestion/README.md) | Verify visible count. Stop on mismatch. For a new dragon use the existing [add-dragon skill](../../.agents/skills/add-dragon/SKILL.md). |
| What does the agent promise? | [Strategist](../../.github/agents/dragonfire-strategist.agent.md), [benchmarks](../../projects/strategist-evaluation/README.md) | Preserve the historic prompt and check inherited instructions as well as the agent itself. |
| Can the analyst use a report? | [Local procedure](../workflows/COMBAT-REPORTS.md), [analyst](../../.github/agents/dragonfire-combat-analyst.agent.md), [current contract](../../projects/combat-report-extractor/docs/INTERPRETER_CONTRACT.md) | No device access. Keep raw reports local. Only reviewed evidence can cross into canonical use. |
| What changed in an installed client? | [Procedure](../workflows/CLIENT-CAPTURE.md), [classifications](DECISIONS.md), [evidence](../../data/installed_evidence.json) | Check named instance before access. Distinguish installed and live. Never publish raw snapshots. |
| Is this map applicable? | [Atlas](../../projects/strategic-atlas-overlays/README.md) | Check server and season. Disclose unknown server identity. |
| Which tool or build owns this? | [Tool index](../../projects/README.md), [build workflow](../../.github/workflows/pages.yml) | Confirm the current component and build inputs. No implicit publication. |
| Which work is current? | [Plan](../project/PROJECT-PLAN.md), [design](../project/DESIGN-SPEC.md), [observations](../project/AS-BUILT.md) | Prefer the current request and verified state. Check supersession before resuming. |

## Historical sources and exclusions

[Player tools planning](../../projects/MASTER_PLAN.md) and [collector planning](../MASTER-PLAN.md)
have different scopes. The [old restart prompt](../../projects/combat-report-extractor/docs/NEXT_SESSION_PROMPT.md)
records an earlier assignment. Use these for provenance only unless explicitly revisiting them.
Skip ignored evidence and generated outputs unless the task and authority require them.
