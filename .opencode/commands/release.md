---
description: Publish the current state of main as the next numbered version, with the checks and the user's confirmation before anything is pushed.
agent: orchestrator
---

Publish a numbered version of the Jarvis project, following the "Versions"
section of `docs/development/GIT_WORKFLOW.md`.

Requested version, empty means propose the next one: $ARGUMENTS

1. Check what would be published: run `git status --short` and
   `git log origin/main..HEAD`. There must be no uncommitted work: commit it
   first (with tests and review) or leave it out, and say which you did.
2. Confirm that the whole test suite passes and that the work to be published
   has the Reviewer's approval. If it has not been reviewed, delegate the
   review first.
3. State the version number you will publish and what it contains, and ask the
   user to confirm the number and the publication. If the user named a version,
   check it against the numbering rules and say what you found.
4. With the user's yes: set `version` in `backend/pyproject.toml` to the number
   with three digits, commit as `chore(release): v<version>`, create the
   annotated tag `v<version>` with a one-line summary of what it contains, and
   push with `git push origin main v<version>`.
5. Report exactly what was published: the tag, the save points it contains, and
   the result of the push.

Stop and report instead of publishing if any check fails or the user does not
confirm.
