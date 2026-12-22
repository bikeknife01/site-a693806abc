# Observed implementation

## Counter eligibility and portfolio costs on top of 0d0d850

The [Counter guide](../../projects/counter-picking-assistant/README.md#pvp-eligibility)
owns the PvP behavior. The [shared case](../../projects/shared-data-foundation/tests/endgame-counter.json)
previously returned three unsupported tactical trios. The engine and planner tests
now preserve the eligible Malachite, Seasmoke and Kalspire Cavalry trio.
The planner CLI reproduced both the original single-case JSON and the
[three-army example](../../projects/recommendation-planner/README.md) JSON.
Portfolio Markdown now explains the unchanged zero-based cost.

A fresh local copy restricted to Pages inputs built all four static tools and
published four Atlas seasons to a scratch directory. A simulated DOM exercised
the built Counter app, including an observation for the eligible trio, a roster
with no eligible option and missing rules. No live browser or deployment check.

## December 21 Atlas and Commander evidence at 0d0d850

[Season 4](../../projects/strategic-atlas-overlays/README.md) became the default.
The [dated review](../../wiki/client-updates/2026-12-21.md) limits Aemond availability
to the player report for server 628 that season. Commander scoring stays excluded.

## 2026-12-16 · Retrofit checks

Copilot CLI skipped [add-dragon](../../.agents/skills/add-dragon/SKILL.md)
because the unquoted YAML description contained a colon followed by a space.
Quoting the value restored discovery. Codex still lists the skill.
The description text and procedure are unchanged.

In isolated copies, both versions recovered the Combat Analyst handoff
without restarting completed work. Copilot performed the authorized typo
edit directly even with Claude's instructions present. A simulated framework
upgrade preserved all three local instruction sections. A concurrent edit
invalidated the review, and an edited managed prefix stopped a later check.

The [six Strategist cases](../../projects/strategist-evaluation/README.md)
ran twice each per version in fresh, read-only Copilot sessions. The comparison
used `6f27d3b` and `8ba4d0a` with the skill fix. The same Strategist definition,
canonical profiles and expert priors were available. The fixtures excluded
answer keys, prior runs and live tools. No planner execution or live combat
was measured.

| Measure | Before | After |
| --- | ---: | ---: |
| Input including cache reads, plus output | 4,066,584 | 3,931,794 |
| Input excluding cache reads | 722,206 | 710,131 |
| Reviewed troop type and all three lanes | 6/6 | 6/6 |
| Strict grader formation matches | 0/6 | 0/6 |
| Strict critical reasoning passes | 9/12 | 6/12 |

The small aggregate token reduction varied between passes. The grader
missed troop headings and equivalent wording. For example, it rejected
`Absent` for the loss of Vermithor's six-Star mitigation. Check original
answers alongside scores. Exact agreement with known expert priors cannot
establish independent ranking accuracy.

## Baseline at `6f27d3b`

- The [planner](../../projects/recommendation-planner/README.md) documents a portfolio contract and the [contract suite](../../projects/strategist-evaluation/tests/test_contract.py) checks its instruction ownership.
- The [interpreter contract](../../projects/combat-report-extractor/docs/INTERPRETER_CONTRACT.md) describes a second group of field clauses. The [older prompt](../../projects/combat-report-extractor/docs/NEXT_SESSION_PROMPT.md) predates this work. Verify current tests before inferring runtime coverage.
- [Pages](../../.github/workflows/pages.yml) defines the build and publication path. It does not prove the current deployment.
- The [collector plan](../MASTER-PLAN.md) is historical and carried an unstaged provenance edit during review. Keep that edit out of migration changes.

These are repository observations. No live player state, deployment, account access or collector compatibility was established.

## December 22 — Commander seats based on 3b2f62b

The planner, Counter, Combat Explorer and simulator share guide-based matching.
Planner tests cover changed picks, empty seats, disjoint allocations,
affinity gates and Power. Simulator and profile tests cover active Taunt
and saved availability. Local static builds exercise packaging. No deployment,
live battle verification or rank-based scoring. See the [contract](../../projects/recommendation-planner/README.md#commander-seats).
