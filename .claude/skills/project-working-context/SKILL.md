---
name: project-working-context
description: "Use for setup, resumption, complex context selection, conflicting evidence, material checkpoints and handoffs. Skip routine lookups already answered by the project entry."
---

# Shared working-context entry point

Read the repository-root `.agents/skills/working-context/SKILL.md` and follow
that canonical workflow. Resolve its project record paths from the repository
root. This entry point adds no independent process or permission.

Its distinct name avoids a same-name collision with `working-context` if a
client discovers both skill locations. Claude may invoke `/project-working-context`;
other clients may invoke the canonical `working-context` entry point.
