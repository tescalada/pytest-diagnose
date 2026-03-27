---
name: run-tests
description: Run pytest test suites, parse failures, and help fix broken tests. Use when the user asks to run tests, check test results, fix test failures, or debug test errors.
---

# Run Tests

Run a project's pytest test suite, analyze failures, and suggest fixes.

## Triggers

Use this skill when the user:
- Asks to "run tests", "run the tests", or "check if tests pass"
- Asks to "fix test failures" or "debug test errors"
- Asks to "check test results" or "show test output"
- Uses `/run-tests` with or without arguments

## Boundaries

- Never do modifications to test assertions to make tests pass — fix the code under test instead
- Never do weakening of assertions (e.g. changing `==` to `in`, or `assert x == 5` to `assert x > 0`)
- Always check with the user before changing test expectations
- Avoid doing repeated test runs in a loop hoping for different results
- Never use `@pytest.mark.skip` to hide failing tests
- Always verify what a test is actually testing before changing it

## Running Tests

Run pytest with `--diagnose` to get structured per-test failure reports:

```bash
uv run pytest --diagnose "$@"
```

### Arguments

Pass through any arguments the user provides:

```bash
# Run the full suite
uv run pytest --diagnose

# Run a specific file
uv run pytest --diagnose path/to/test_file.py

# Run tests matching a pattern
uv run pytest --diagnose -k test_login

# Stop after N failures
uv run pytest --diagnose --maxfail=3

# Custom output directory
uv run pytest --diagnose --diagnose-dir=my_reports
```

### Prerequisites

The project must have `pytest-diagnose` installed as a dev dependency. If `--diagnose` is not recognized, tell the user to install it:

```bash
# Add to pyproject.toml [dependency-groups] dev
# Then: uv sync --group dev
```

On first setup, ensure the diagnose output directory is in `.gitignore` so reports don't get committed:

```
# pytest-diagnose output
diagnose/
```

If using a custom `--diagnose-dir`, add that directory instead.

## Failure Reports

When `--diagnose` is used, each failed test produces a JSON file in the `diagnose/` directory (configurable with `--diagnose-dir`). Each file contains:

- `nodeid` — full test path (e.g. `tests/test_foo.py::TestBar::test_baz`)
- `file` / `line` — test location
- `exception_type` — e.g. `AssertionError`, `ValueError`
- `message` — the exception message with assertion diff
- `crash_location` — exact file and line where the exception was raised
- `traceback` — structured list of frames with file, line, and source code
- `stdout` / `stderr` — captured output scoped to that test
- `logs` — captured log records scoped to that test
- `worker_id` — xdist worker ID if running in parallel

## Analyzing Failures

1. **List the diagnose files** to see how many tests failed
2. **Read each JSON file** — everything needed to diagnose the failure is in the structured report
3. **Group by cause** — multiple tests often fail for the same reason (missing fixture, import error, API change)
4. **Read the failing code** — use `file` and `line` from the traceback entries to open the relevant source
5. **Check the code under test** — the bug is usually in the implementation, not the test
6. **Look for patterns**:
   - `AssertionError` — logic bug or changed behavior
   - `ImportError` / `ModuleNotFoundError` — missing dependency or renamed module
   - `AttributeError` — API change in dependency or refactored code
   - `fixture not found` — missing or renamed fixture
   - `OperationalError` / `ProgrammingError` — database schema mismatch

## Suggesting Fixes

When suggesting fixes:
- **Fix the code, not the test** — unless the test itself is wrong
- **Never do weakening of assertions** — don't use `in` instead of `==` or drop checks to make tests pass
- **Always check with the user** before changing test expectations — the test may be correct and the code may be wrong
- **Batch related fixes** — if 10 tests fail for the same import, fix the import once

## Output

Present results concisely:
- Total passed/failed/error counts
- List of failures grouped by cause
- Specific fix recommendations with file paths and line numbers
- Avoid doing full traceback dumps unless they're needed to understand the failure
