# TDD workflow

How every change to production code is made in Jarvis: RED, GREEN,
REFACTOR, then independent verification and review. The global instructions in
`~/.config/opencode/AGENTS.md` make this workflow mandatory; this document
says who does each step and when a step is finished.

## The cycle

| Step | Who | What happens | Finished when |
| --- | --- | --- | --- |
| 1. RED | Tester | Tests are written from the requirements or acceptance criteria and run before any production code exists | The tests fail, and the failure is for the intended reason, which the Tester states and the Orchestrator confirms |
| 2. GREEN | Developer | The smallest production change that makes the failing tests pass, then the whole suite | The whole suite passes |
| 3. REFACTOR | Developer | Structure, duplication and naming are improved while behavior stays the same | The whole suite still passes after the change |
| 4. Verify | Tester | The whole suite is run against the final code, and gaps in the tests are closed | The suite passes and the Tester gives a verdict |
| 5. Review | Reviewer | The change is checked against the requirements and the standards | The verdict is APPROVE |

A step that is not finished is not skipped. Work returns to the step that
caused the problem.

## RED

- The Tester works from a statement of behavior, not from the implementation.
- The required reason for failure is stated before the run, for example
  "the module does not exist yet". A failure for another reason (a syntax
  error, a wrong import, a wrong path) is fixed in the tests first.
- No production code is written before the failing tests have been seen.

## GREEN

- The Developer reads the failing tests and runs them to see each failure.
- Each failure is classified before anything is changed (see below).
- Only enough code is written to pass the tests. Nothing is added for a
  future need.

## REFACTOR

- Behavior must not change. The tests are the proof that it did not.
- Tests that match only loosely, for example a substring of an error
  message, cannot prove this. When a refactor touches messages or error
  causes, compare the outcomes before and after in another way and report it.
- An improvement that is not clearly worthwhile is not made. "Nothing to
  change" is an acceptable outcome of this step when it is true.

## Verify and review

- The Tester runs the whole suite, not only the new tests, and reports the
  printed exit code and the counts.
- The Reviewer works from the files and the test run, not from what other
  agents have said.
- Work is committed only after both steps succeed.

## Evidence, not claims

A report from an agent is a claim until it is checked. In Phase 1, checking
found real problems that the reports had missed or stated wrongly:

- A reported exit code was the code the shell tool reports for any failing
  command, not the real code.
- Tests covered less than the brief required.
- A revision stopped at an agent's step limit without any report.

So:

- Run the test command with `; $LASTEXITCODE` and report the printed number.
  The meanings of the exit codes are in `TESTING_STANDARDS.md`.
- Read the files that were changed.
- Check `git status --short` for files that should not exist.

## Classifying a test failure

Find the cause first. The cause decides who acts.

| Cause | How to recognize it | Who acts |
| --- | --- | --- |
| Wrong implementation | The test describes agreed behavior and the code does not do it | Developer changes the production code |
| Wrong test | The test asserts behavior that was not agreed, or contradicts the requirements | Tester corrects the test and states why. This is never done to make failing code pass |
| Environment or configuration | Wrong interpreter, wrong path, wrong selection, a permission or tool problem | Whoever owns the environment fixes the environment; code and tests stay as they are |
| Missing dependency | An import fails for a third-party package | The dependency is installed and declared, and recorded if it is new |

Two cases look alike and must be told apart:

- During RED, an import fails because a module of this project does not exist
  yet. That is the expected state before implementation.
- An import fails because a third-party package is not installed. That is a
  missing dependency, not RED.

A test that fails for an unexpected reason is fixed before work continues.
A test is never weakened, skipped or deleted to obtain a passing result.

## Bug fixes

A bug fix also starts with a failing test: one that reproduces the bug and
fails before the fix and passes after it.

## Keeping steps small

- Give the Tester one behavior group at a time. A task with many changes to
  several files can exceed an agent's step limit (see `AGENT_WORKFORCE.md`).
- When several changes are needed in one test file, ask for the file to be
  rewritten in one call.
- Each delegation states the behavior, the file paths, the constraints and
  the report expected.

## Demonstration in Phase 1

The example module `backend/src/jarvis/settings.py` was built with this
workflow by the workforce agents. Each result below was confirmed by an
independent run of the suite or by reading the files.

| Step | Agent | Result |
| --- | --- | --- |
| Plan | `planner` | A plan with 21 acceptance criteria, edge cases and four questions. The Orchestrator adopted the plan's stated assumptions as the answers. |
| RED | `tester` | Two test files written. The suite stopped with 2 errors during collection, exit code 2, each `ModuleNotFoundError: No module named 'jarvis.settings'`. The Tester's report named the failure reason correctly and gave exit code 1, which is what the shell tool reports for any failing command, instead of the real code 2. |
| RED, revised | `tester` | The tests did not yet cover everything required, so they went back twice. The first revision stopped at the Tester's step limit without a report. With the limit raised for this project, the second revision finished. |
| GREEN | `developer` | `settings.py` created. 37 passed, exit code 0. No other file changed. |
| REFACTOR | `developer` | Two duplications removed in `settings.py`; messages and chained causes compared before and after and found identical. 37 passed, exit code 0. |
| Verify | `tester` | Further behaviors pinned by tests (value stored as written, whitespace rejected, order of checks, no chained cause, all five level names). 52 passed, exit code 0. Verdict PASS. |
| Review | `reviewer` | APPROVE, with two non-blocking suggestions. The Reviewer read the three files and ran the suite itself: 52 passed, exit code 0. Whether the Reviewer can also reject defective work was tested separately; the result is in `AGENT_WORKFORCE.md`. |

Final state: 52 tests, all passing, exit code 0.
