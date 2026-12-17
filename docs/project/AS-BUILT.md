# Observed implementation at `6f27d3b`

- The [planner](../../projects/recommendation-planner/README.md) documents a portfolio contract and the [contract suite](../../projects/strategist-evaluation/tests/test_contract.py) checks its instruction ownership.
- The [interpreter contract](../../projects/combat-report-extractor/docs/INTERPRETER_CONTRACT.md) describes a second group of field clauses. The [older prompt](../../projects/combat-report-extractor/docs/NEXT_SESSION_PROMPT.md) predates this work. Verify current tests before inferring runtime coverage.
- [Pages](../../.github/workflows/pages.yml) defines the build and publication path. It does not prove the current deployment.
- The [collector plan](../MASTER-PLAN.md) is historical and carried an unstaged provenance edit during review. Keep that edit out of migration changes.

These are repository observations. No live player state, deployment, account access or collector compatibility was established.
