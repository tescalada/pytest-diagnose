import json
import os
import re

from _pytest._code.code import ReprEntry


def pytest_addoption(parser):
    group = parser.getgroup(
        "diagnose", "Structured failure reports for LLM consumption"
    )
    group.addoption(
        "--diagnose",
        action="store_true",
        default=False,
        help="Write per-test JSON failure reports to the diagnose output directory",
    )
    group.addoption(
        "--diagnose-dir",
        action="store",
        default="diagnose",
        help="Directory for failure reports (default: diagnose/)",
    )


def pytest_configure(config):
    if config.getoption("diagnose", default=False):
        output_dir = config.getoption("diagnose_dir")
        os.makedirs(output_dir, exist_ok=True)
        # Clean previous reports
        for f in os.listdir(output_dir):
            if f.endswith(".json"):
                os.remove(os.path.join(output_dir, f))
        config.pluginmanager.register(DiagnoseReporter(output_dir), "diagnose-reporter")


class DiagnoseReporter:
    def __init__(self, output_dir):
        self.output_dir = output_dir

    def pytest_runtest_logreport(self, report):
        if report.outcome != "failed":
            return
        if report.when != "call":
            return

        diagnosis = _build_diagnosis(report)
        filename = _nodeid_to_filename(report.nodeid)
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "w") as f:
            json.dump(diagnosis, f, indent=2, default=str)


def _build_diagnosis(report):
    file_path, line, domain = report.location

    diagnosis = {
        "nodeid": report.nodeid,
        "file": file_path,
        "line": line,
        "outcome": report.outcome,
        "phase": report.when,
    }

    # Extract structured traceback and crash info
    longrepr = report.longrepr
    if hasattr(longrepr, "reprcrash") and longrepr.reprcrash is not None:
        diagnosis["exception_type"] = _extract_exception_type(
            longrepr.reprcrash.message
        )
        diagnosis["message"] = longrepr.reprcrash.message
        diagnosis["crash_location"] = {
            "file": longrepr.reprcrash.path,
            "line": longrepr.reprcrash.lineno,
        }

    if hasattr(longrepr, "reprtraceback"):
        diagnosis["traceback"] = _extract_traceback(longrepr.reprtraceback)
    else:
        # Fallback to string representation
        diagnosis["longrepr"] = report.longreprtext

    # Captured output sections
    stdout = []
    stderr = []
    logs = []
    for section_name, content in report.sections:
        if not content.strip():
            continue
        if "stdout" in section_name:
            stdout.append(content)
        elif "stderr" in section_name:
            stderr.append(content)
        elif "log" in section_name:
            logs.append(content)

    if stdout:
        diagnosis["stdout"] = "\n".join(stdout)
    if stderr:
        diagnosis["stderr"] = "\n".join(stderr)
    if logs:
        diagnosis["logs"] = "\n".join(logs)

    # Worker ID for xdist
    worker_id = getattr(report, "worker_id", None)
    if worker_id is not None:
        diagnosis["worker_id"] = worker_id

    return diagnosis


def _extract_traceback(reprtraceback):
    entries = []
    for entry in reprtraceback.reprentries:
        if isinstance(entry, ReprEntry) and entry.reprfileloc:
            source_lines = [line for line in entry.lines if line.strip()]
            entries.append(
                {
                    "file": entry.reprfileloc.path,
                    "line": entry.reprfileloc.lineno,
                    "message": entry.reprfileloc.message,
                    "source": source_lines,
                }
            )
    return entries


def _extract_exception_type(crash_message):
    """Pull exception class name from crash message like 'AssertionError: ...'"""
    if ":" in crash_message:
        return crash_message.split(":")[0].strip()
    return crash_message


def _nodeid_to_filename(nodeid):
    """Convert test node ID to a safe filename."""
    name = re.sub(r"[^\w\-.]", "_", nodeid)
    return name + ".json"
