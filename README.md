# pytest-diagnose

Per-test structured failure reports for LLM consumption.

When tests fail, `pytest-diagnose` writes a JSON report for each failure containing the traceback, exception details, captured output, and crash location. These reports are designed to be fed directly to LLMs for automated debugging.

## Installation

```bash
pip install pytest-diagnose
```

## Usage

```bash
pytest --diagnose
```

Each failed test produces a JSON file in the `diagnose/` directory (configurable with `--diagnose-dir`):

```bash
pytest --diagnose --diagnose-dir=my_reports
```

## Report format

Each report is a JSON file containing:

```json
{
  "nodeid": "tests/test_example.py::test_math",
  "file": "tests/test_example.py",
  "line": 4,
  "outcome": "failed",
  "phase": "call",
  "exception_type": "AssertionError",
  "message": "AssertionError: assert 42 == 100",
  "crash_location": {
    "file": "tests/test_example.py",
    "line": 6
  },
  "traceback": [
    {
      "file": "tests/test_example.py",
      "line": 6,
      "message": "AssertionError",
      "source": ["assert x == 100"]
    }
  ],
  "stdout": "debug info here",
  "stderr": "",
  "logs": "WARNING: something went wrong"
}
```

Fields like `stdout`, `stderr`, `logs`, and `worker_id` (for pytest-xdist) are included only when present.

## AI agent integration

This repo includes a [SKILL.md](SKILL.md) file — a structured prompt that teaches AI coding agents how to run tests, read the failure reports, and suggest fixes. It works with any agent that supports [SkillKit](https://github.com/rohitg00/skillkit).

Install the skill in your project:

```bash
skillkit install tescalada/pytest-diagnose
```

Then ask your agent to run tests:

```
> /run-tests
> run tests for the auth module
> fix test failures
```

The agent will run pytest with `--diagnose`, read the structured JSON reports, and use them to diagnose failures and suggest targeted fixes — without needing to parse raw terminal output.

The skill enforces good practices: it fixes the code under test rather than weakening assertions, and checks with you before changing test expectations.

## License

MIT
