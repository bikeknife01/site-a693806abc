# Local report workflows

Moved from the Dragonfire root at `6f27d3b`. Paths are repository-relative.
Consult the [extractor guide](../../projects/combat-report-extractor/README.md)
and the [interpretation contract](../../projects/combat-report-extractor/docs/INTERPRETER_CONTRACT.md)
for the current tool interfaces. This workflow stays local.

## Combat Report Video Extraction

Use `projects/combat-report-extractor/combat_report_extractor.py` for user-supplied
combat-report recordings. Read its README before running it. The workflow is local-only:
it must not upload recordings or frames, connect to the game, attach instrumentation,
intercept TLS, inspect memory, or modify the emulator.

Treat the user's ownership convention as authoritative: blue action backgrounds and blue
dragon names are the user's side; red backgrounds and red names are the enemy side. Run
the extractor into a dated ignored snapshot under
`Game_Details/Resources/_snapshots/<date>/analysis/`. Preserve `ocr_frames.json`,
`combat-report.json`, `insights.md`, and their cited frames together for audit. Reparse
retained OCR instead of rerunning expensive video decoding when only parser logic changes.

The generated totals describe successfully parsed text visible in sampled frames. They
are not server totals. Read `coverage.warnings` and inspect cited frames before using a
claim. Never silently repair ambiguous OCR, infer a missing round, or assign an unknown
side. Unsupported records remain raw evidence or rejected actions until visually
corroborated. Keep recordings, extracted frames, OCR runs, local virtual environments,
and downloaded model/runtime files ignored by Git.

## Combat Report Interpretation

Use `projects/combat-report-extractor/combat_report_interpreter.py` only after a
`combat-report.json` exists. The interpreter is a local-file transform and must not
launch MuMu, connect ADB, inspect the game, capture traffic, use instrumentation, or
upload evidence. It accepts extractor schema `1.0.0`, preserves every source action,
and adds annotations with stable event IDs and input/rule hashes.

Validate `data/combat_report_rules.json` and `data/combat_report_observations.json` with
`projects/combat-report-extractor/validate_combat_report_rules.py`. Keep observed,
derived, inferred, and unknown claims distinct. Treat timing relationships as
correlations unless independent evidence establishes more. `rule-candidates.json` is an
ignored local review queue and must never be promoted automatically.

One-command ingestion also writes `combat-measurements.json` and
`combat-measurements.md`. These group multiple result cards under one activation, keep
observable and unknown RNG opportunities separate, and annotate later outcome samples
with effect exposure. Group repeated runs with `-Experiment`, `-Variant`, and
`-Question`, then aggregate their measurements with
`combat_empirical_analyzer.py aggregate`. Local measurements and aggregates are not
canonical evidence.

Committed observations must be portable and reviewed: no account identifiers, absolute
local paths, raw recordings, or unreviewed claims presented as established. Preserve all
supporting and contradicting observation references. The Strategist must not consume
draft/disputed rules or generated local reports. Only an accepted, corroborated,
canonical-text-compatible durable mechanic may enter the separate review proposal
described in `wiki/Combat-Report-Interpretation.md`; that proposal does not mutate
Strategist or canonical mechanic data automatically.

Reviewed cross-report metrics belong in `data/combat_empirical_findings.json`. The
Strategist may consume only accepted, corroborated findings with
`recommendation.eligible: true` and an approved Strategist gate. Missing report text is
never a failed proc, and exposure-correlated damage or Recovery is not an isolated
causal effect without a controlled comparison.
