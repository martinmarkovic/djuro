# Git workflow

How work is recorded in Git for Jarvis, and how to undo it. Every procedure
below was run on 2026-12-23 and worked, unless it is marked as not verified.

## Setup

- One repository at the project root, with its main branch named `main`.
- The repository is also hosted on GitHub at
  https://github.com/martinmarkovic/djuro, under the remote name `origin`. It
  is public, so anyone can read it. The `main` branch there is kept identical to
  the local one.
- Git 2.32.0 is installed. The user name and email come from the existing global
  configuration, which this project does not change.
- `.gitattributes` stores text files with LF line endings. This overrides the
  machine-wide setting `core.autocrlf=true` for this repository only.
- `.gitignore` excludes the environment (`backend/.venv`), caches, `.env`
  files, databases and model files. None of them is ever committed.
- `backend/uv.lock` is committed, so every copy installs the same versions.

## Branches

- `main` always builds and its whole test suite passes.
- Work on a branch when a change needs more than one commit, when it should be
  reviewed as a whole, or when it might be abandoned. Name it
  `feature/<topic>`. The Phase 1 example used `feature/settings-example`.
- A change that fits in one commit and has been reviewed may be committed on
  `main` directly.
- Merge a branch with a merge commit, so that the whole feature can be undone
  in one step:
  `git merge --no-ff feature/<topic>`.

## Commits

- One commit per logical change. A commit that passes its tests and can be
  reverted on its own is the right size.
- Commit only after the whole test suite passes and the Reviewer approves.
- Message format: `<type>(<scope>): <summary>` on the first line, a blank line,
  then the reason. Types: `feat`, `fix`, `docs`, `build`, `test`, `refactor`,
  `chore`.
- Push only after the whole test suite passes and the Reviewer approves:
  `git push origin main`.
- Never force-push or rewrite a save point that has been pushed, and never
  push anywhere else, unless the user asks for it. Undo a pushed change with a
  new commit instead.
- Save points carry GitHub's anonymous email address. It is set for this
  repository only, with `git config user.email`, so that no personal email
  address is published. Keep that setting.

Before committing:

```shell
uv run --directory backend python -m pytest; $LASTEXITCODE
git status --short
git diff --staged
```

The first command must print `0`. The other two must show only the files you
intended to change.

## Versions

Every published, working state of `main` is numbered:

- The phase gives the first number and each published, working state inside it
  gives the second: a publish during Phase 1 is `v1.0`, `v1.1`, `v1.2` and so
  on; Phase 2 starts at `v2.0`.
- Phase 1 so far was preparation only. It has published nothing, so no version
  number exists yet. While nothing is published, `backend/pyproject.toml` says
  `0.1.0`, which marks work in development, not a published version.
- A third number is added only for a correction inside one published step,
  such as `v1.0.1`.
- Each version is a Git tag on `main`, so any earlier version can be found
  again with its number. The `version` field in `backend/pyproject.toml` says
  the same number with three parts: `1.0.0` for `v1.0`.
- Publishing always needs the user's yes, and the push is set to `ask` in the
  project configuration, so an agent cannot push without the user seeing it.
  The `/release` command runs the checks, proposes the next number, asks the
  user, and only then tags and pushes: `git push origin main v1.1`.

## A normal change

1. `git switch main`, then `git switch -c feature/<topic>`.
2. Work test-first (`TDD_WORKFLOW.md`).
3. Run the suite and get the Reviewer's approval.
4. Commit on the branch.
5. `git switch main`, then `git merge --no-ff feature/<topic>`.
6. Run the suite again on `main`.
7. Publish only when the user wants it, with `/release`.

## Rollback procedures

Choose by what needs undoing. The first two create new commits and are safe
for history that others may have.

| To undo | Command | Effect |
| --- | --- | --- |
| Uncommitted edits to one file | `git restore <file>` | The file returns to its last committed state. The edits are lost |
| All uncommitted edits to tracked files | `git restore .` | Same, for every tracked file. Untracked files stay |
| Uncommitted edits, to set them aside | `git stash push -- <file>` then, later, `git stash pop` | The edits are stored and then reapplied |
| One commit | `git revert <commit>` | A new commit reverses the change. History is kept |
| A commit that has already been pushed | `git revert <commit>` | The same, and the only safe way. Rewriting a pushed save point breaks every copy that already has it |
| A merged feature | `git revert -m 1 <merge commit>` | A new commit removes the whole feature |
| A revert that was wrong | `git revert <revert commit>` | A new commit restores what the revert removed |
| Later commits on a branch that nobody else has | `git reset --hard <commit>` | The branch returns to that commit. The later commits are discarded from the branch |
| Discarded commits, by mistake | `git reflog`, then `git reset --hard <commit from the list>` | Brings the branch back to a state listed in the reference log |
| A deleted branch | `git branch <name> <commit>` | Recreates the branch at a commit it pointed to |

Two cautions:

- `git restore` and `git reset --hard` discard work without keeping a copy.
  Run `git status --short` and `git stash` first when anything might be
  needed later.
- Discarded commits stay recoverable through the reference log only until Git
  removes them, which it does after a period of inactivity.

## Recovering the environment

The environment is not committed and can be rebuilt from the lock file:

```shell
uv sync --directory backend
```

Run it after a fresh copy of the repository, or after deleting
`backend/.venv`. It was verified on a fresh copy of the repository, which then
passed all 52 tests.

## Configuration changes

- The workforce, its commands and its model assignments are files in this
  repository (`.opencode/`). They are undone with the procedures above.
- The global OpenCode configuration in `~/.config/opencode` is its own Git
  repository. Its history shows changes to it, and `git -C ~/.config/opencode
  diff` shows uncommitted edits. That folder had uncommitted changes at the
  end of Phase 1 (`opencode.json` modified; `cli.json`, `service.json` and
  `opencode.json.rea.backup` not tracked). `git restore` there would discard
  them.
- After any change to `.opencode/opencode.jsonc`, check what the server
  loaded (`AGENT_WORKFORCE.md`): a file with a syntax error is dropped as a
  whole.

## OpenCode's own undo

OpenCode's `/undo` restores the files changed by a recent assistant response
together with the conversation. It is a convenience for the last few steps and
needs the folder to be a Git repository. It does not undo commits, shell side
effects or anything outside the folder, and it was not verified in Phase 1:
the session context given to agents reported the folder as not being a Git
repository. Use the Git procedures above for anything that matters.

## Record of the drill

Run in a temporary copy of the repository, created with `git clone` and
deleted afterwards.

| Procedure | Result |
| --- | --- |
| Fresh copy, `uv sync`, test suite | 52 passed, exit code 0 |
| `git revert -m 1` of the merge commit | The feature's three files were removed by a new commit; the suite then collected no tests (exit code 5) |
| `git revert` of that revert | The files returned; 52 passed |
| `git revert` of one ordinary commit | The commit's file was removed |
| `git restore` of one modified file | The modification was gone |
| `git stash push` of one file, then `git stash pop` | The modification was stored, then reapplied |
| `git reset --hard` to an earlier commit, then to the commit found with `git reflog` | The later commits were discarded, then the branch was back at the same commit as before |
| `git branch -D`, then `git branch <name> <commit>` | The deleted branch was recreated |
