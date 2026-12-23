---
description: Publish a task's version branch (merge into main and push), with the checks and the user's confirmation. No tags.
agent: orchestrator
---

Publish a version branch, following the "Versions" section of
`docs/development/GIT_WORKFLOW.md`.

Requested version, empty means propose the next one: $ARGUMENTS

1. Check what would be published: `git status --short`; no uncommitted work may
   remain (commit it first, with tests and review, or leave it out, and say
   which), and confirm which version branch holds the work.
2. Confirm that the whole test suite passes and that the branch's work has the
   Reviewer's approval; delegate the review first if it does not.
3. If the version is not yet agreed, state the next number and the save points
   it contains, and ask the user to confirm the number and the publication.
4. With the user's yes: on the version branch, set `backend/pyproject.toml` to
   the number with a commit named `chore(release): v<version>`; run the suite
   once more; `git switch main`; merge with
   `git merge --no-ff v<version> -m "Merge v<version> into main"`; and push
   with `git push origin main v<version>`. Create no Git tags.
5. Report exactly what was published: the branch, the merge commit, the save
   points it contains, and the result of the push.

Stop and report instead of publishing if any check fails or the user does not
confirm.
