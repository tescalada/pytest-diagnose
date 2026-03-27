import json


def test_no_output_without_flag(pytester):
    """Without --diagnose, no output directory is created."""
    pytester.makepyfile("""
        def test_fail():
            assert 1 == 2
    """)
    result = pytester.runpytest()
    result.assert_outcomes(failed=1)
    assert not (pytester.path / "diagnose").exists()


def test_creates_report_on_failure(pytester):
    """--diagnose creates a JSON file for each failed test."""
    pytester.makepyfile("""
        def test_pass():
            assert True

        def test_fail():
            x = 42
            assert x == 100
    """)
    result = pytester.runpytest("--diagnose")
    result.assert_outcomes(passed=1, failed=1)

    diagnose_dir = pytester.path / "diagnose"
    assert diagnose_dir.exists()
    reports = list(diagnose_dir.glob("*.json"))
    assert len(reports) == 1

    report = json.loads(reports[0].read_text())
    assert "test_fail" in report["nodeid"]
    assert report["outcome"] == "failed"
    assert report["phase"] == "call"
    assert "traceback" in report
    assert report["message"]


def test_no_report_on_pass(pytester):
    """Passing tests should not produce reports."""
    pytester.makepyfile("""
        def test_pass():
            assert True
    """)
    result = pytester.runpytest("--diagnose")
    result.assert_outcomes(passed=1)

    diagnose_dir = pytester.path / "diagnose"
    reports = list(diagnose_dir.glob("*.json"))
    assert len(reports) == 0


def test_captures_stdout(pytester):
    """Captured stdout appears in the report."""
    pytester.makepyfile("""
        def test_fail_with_output():
            print("debug info here")
            assert False
    """)
    result = pytester.runpytest("--diagnose")
    result.assert_outcomes(failed=1)

    reports = list((pytester.path / "diagnose").glob("*.json"))
    report = json.loads(reports[0].read_text())
    assert "debug info here" in report.get("stdout", "")


def test_captures_log_output(pytester):
    """Captured log records appear in the report."""
    pytester.makepyfile("""
        import logging

        def test_fail_with_logging():
            logging.warning("something went wrong internally")
            assert False
    """)
    result = pytester.runpytest("--diagnose", "--log-level=WARNING")
    result.assert_outcomes(failed=1)

    reports = list((pytester.path / "diagnose").glob("*.json"))
    report = json.loads(reports[0].read_text())
    assert "something went wrong internally" in report.get("logs", "")


def test_structured_traceback(pytester):
    """Traceback entries include file, line, and source."""
    pytester.makepyfile("""
        def helper():
            raise ValueError("boom")

        def test_error():
            helper()
    """)
    result = pytester.runpytest("--diagnose")
    result.assert_outcomes(failed=1)

    reports = list((pytester.path / "diagnose").glob("*.json"))
    report = json.loads(reports[0].read_text())
    assert "traceback" in report
    assert len(report["traceback"]) > 0

    entry = report["traceback"][-1]
    assert "file" in entry
    assert "line" in entry
    assert "source" in entry


def test_custom_output_dir(pytester):
    """--diagnose-dir controls the output directory."""
    pytester.makepyfile("""
        def test_fail():
            assert False
    """)
    result = pytester.runpytest("--diagnose", "--diagnose-dir=my_reports")
    result.assert_outcomes(failed=1)

    reports = list((pytester.path / "my_reports").glob("*.json"))
    assert len(reports) == 1


def test_multiple_failures(pytester):
    """Each failed test gets its own report file."""
    pytester.makepyfile("""
        def test_fail_one():
            assert 1 == 2

        def test_fail_two():
            assert "a" == "b"

        def test_pass():
            assert True
    """)
    result = pytester.runpytest("--diagnose")
    result.assert_outcomes(passed=1, failed=2)

    reports = list((pytester.path / "diagnose").glob("*.json"))
    assert len(reports) == 2


def test_cleans_previous_reports(pytester):
    """Old reports are cleaned on each run."""
    pytester.makepyfile("""
        def test_fail():
            assert False
    """)
    # First run
    pytester.runpytest("--diagnose")
    reports_first = list((pytester.path / "diagnose").glob("*.json"))
    assert len(reports_first) == 1

    # Rewrite to pass
    pytester.makepyfile("""
        def test_fail():
            assert True
    """)
    pytester.runpytest("--diagnose")
    reports_second = list((pytester.path / "diagnose").glob("*.json"))
    assert len(reports_second) == 0


def test_exception_type_extracted(pytester):
    """The exception class name is extracted from the crash message."""
    pytester.makepyfile("""
        def test_value_error():
            raise ValueError("bad value")
    """)
    result = pytester.runpytest("--diagnose")
    result.assert_outcomes(failed=1)

    reports = list((pytester.path / "diagnose").glob("*.json"))
    report = json.loads(reports[0].read_text())
    assert report["exception_type"] == "ValueError"
