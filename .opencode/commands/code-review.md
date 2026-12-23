---
description: Independently review the current changes and return an APPROVE or REJECT verdict with findings.
agent: reviewer
---

Review the current changes in the Jarvis project and return a verdict.

Scope (a commit, branch or files; empty means the uncommitted changes): $ARGUMENTS

Check the change against its requirements, `AGENTS.md` and
`docs/development/ENGINEERING_STANDARDS.md`. Verify what you can yourself and
mark anything you cannot verify as reported, not verified.
