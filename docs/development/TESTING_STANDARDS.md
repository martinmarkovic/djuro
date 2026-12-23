# Testing standards

How tests are written and run in Jarvis. The global rules on honesty, verdicts
and the standard test report are in `~/.config/opencode/TESTING_GUIDELINES.md`
and are not repeated here.

## Tools

| Tool | Version in Phase 1 | Role |
| --- | --- | --- |
| Python | 3.14 | Interpreter, in the project environment `backend/.venv` |
| uv | 0.10.12 | Creates the environment and installs dependencies from `backend/uv.lock` |
| pytest | 9.2.0 | Test runner and only dependency |

No coverage tool is installed in Phase 1. See [Known limitations](#known-limitations).

## Running tests

Run from the repository root:

```shell
uv run --directory backend python -m pytest
```

Add a path to run part of the suite, for example `tests/unit` or
`tests/unit/test_settings.py`, or `-k expression` to select tests by name.

pytest's exit code is part of the result. Read it from the shell rather
than inferring it. In the shell used on this machine (Windows PowerShell), a
failing command run on its own is reported with exit code 1 whatever its real
code was. Append one of these to get the true code:

```shell
uv run --directory backend python -m pytest; $LASTEXITCODE     # prints the code
uv run --directory backend python -m pytest; exit $LASTEXITCODE  # the shell then exits with it
```

| Exit code | Meaning | What to do |
| --- | --- | --- |
| 0 | All collected tests passed | Report it |
| 1 | At least one test failed | Diagnose; see "When a test fails" in `AGENTS.md` |
| 2 | pytest stopped before or during the run: interrupted by the user, or errors during collection, such as an import error in a test module | Read the error. An import of a module that does not exist yet is the expected RED state before implementation; an import of a missing third-party package is a missing dependency |
| 3 | Internal error in pytest | Environment problem |
| 4 | Command-line usage error | Environment problem |
| 5 | No tests were collected | Not a pass. A selection that matches nothing is usually the cause |

Codes 2 (errors during collection) and 5 were observed on this project in
Phase 1. The other meanings are those documented by pytest and have not been
observed here yet.

## Organization

```
backend/tests/
  conftest.py          Fixtures shared by the whole suite
  unit/                No external resources; in-memory inputs only
  integration/         Cross a real boundary: filesystem, database, HTTP
```

- **Unit test**: exercises one behavior through in-memory inputs. No file,
  network, clock, database or environment variable is touched. Fast and
  deterministic.
- **Integration test**: exercises several components together across a real
  boundary. Use a real temporary directory (`tmp_path`) rather than mocking
  the filesystem. Anything slower or less deterministic (a database, a network
  service) is isolated with a fixture.
- Each directory has an `__init__.py` so that test files in different
  directories may share a name.

## Writing a test

- **One behavior per test.** If a test needs the word "and" in its name, split
  it.
- **Name the behavior.** `test_<unit>_<expected behavior>_when_<condition>`,
  for example `test_load_settings_raises_settings_error_when_file_is_missing`.
- **Arrange, act, assert.** The act step is one statement where possible, and
  the assert states the expected outcome, not the absence of an error.
- **Test cases, not code lines.** Cover each acceptance criterion, each error
  path and each boundary value. Use `pytest.mark.parametrize` for lists of
  equivalent cases.
- **Assert on the error, not only that one occurred.** For expected errors,
  use `pytest.raises(SettingsError, match=...)` and match on the message.
- **Fixtures.** Put a fixture in `conftest.py` when at least two test files use
  it; otherwise keep it in the test file. Fixtures build the smallest object a
  test needs, and never depend on other tests.
- **Isolation.** To isolate a dependency, prefer passing a fake through the
  code's interface. Use pytest's `monkeypatch` only when the dependency cannot
  be passed in, such as an operating-system error that cannot be created for
  real. Never patch private functions of the unit under test.
- **Keep tests honest.** A test must fail when the behavior it describes is
  broken. If a test can pass with an empty implementation, it tests nothing.

## Tests must be repeatable

- No dependency on date, time, random values or machine configuration. When
  one is needed, inject it as a fixture.
- No dependence on the order of tests or on state left by another test.
- No network access. No writes outside `tmp_path`.
- No real credentials, paths or user names from the development machine.

## Test doubles and mocking

The order of preference for isolating a dependency:

1. Pass a real, simple value or a small fake object through the interface.
2. Use a `tmp_path` directory for filesystem access.
3. Use `monkeypatch` to replace the thing that cannot be injected.
4. Avoid `unittest.mock.patch` deep inside an implementation. It couples the
   test to private details and breaks during refactoring.

## Known limitations

- Coverage is not measured. Adding `pytest-cov` is a small change, but it is a
  new dependency, so it waits for a decision in a later phase.
- No type checker or linter is configured. Type hints are reviewed by hand.
