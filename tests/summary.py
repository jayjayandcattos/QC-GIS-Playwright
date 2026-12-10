"""Results of every run: a table in the terminal and a spreadsheet in ``reports/``.

Each test has a **kind**, taken from its folder (see KINDS), so a smoke failure, a security hole
and a broken feature are never mixed up. Rows are grouped by kind and by feature (the file), so a
red row says which part of the console broke. "What it checked" is the test's docstring when it
has one, otherwise its name in plain words, plus the parameter it ran with.

The spreadsheet (``reports/qc-gis-tests-<date>-<time>.xlsx``) has a Summary sheet, an "All tests"
sheet with filters, and one sheet per kind. Set ``QC_REPORT=0`` to skip it.
"""

import os
import re
from datetime import datetime
from pathlib import Path

import pytest

# Folder -> (kind, marker). Order is the order the table and the spreadsheet use.
KINDS = {
    "smoke": ("Smoke", "smoke"),
    "security": ("Security", "security"),
    "features": ("Feature", "feature"),
    "ui": ("Feature", "feature"),
    "issues": ("Regression", "regression"),
    "future": ("Planned", "planned"),
}
ORDER = ["Smoke", "Security", "Feature", "Regression", "Planned"]
RESULT = {"passed": "PASS", "failed": "FAIL", "skipped": "SKIP"}
# KNOWN: an xfail test, a problem already found and written down (its reason says what and where).
WORD = {"PASS": "passed", "FAIL": "failed", "SKIP": "skipped", "KNOWN": "known problems"}
MAX_CHECK = 64
REPORTS = Path(__file__).resolve().parents[1] / "reports"

_rows: list[dict] = []
# Passwords the suite signs in with (conftest adds them): blanked from every reason it writes down.
SECRETS: set[str] = set()


def _scrub(text: str) -> str:
    for secret in SECRETS:
        text = text.replace(secret, "********")
    return text


def kind_of(path: str) -> tuple[str, str]:
    """('Security', 'security') for tests/security/...; unknown folders count as features."""
    parts = path.replace("\\", "/").split("/")
    for part in parts:
        if part in KINDS:
            return KINDS[part]
    return "Feature", "feature"


def where(path: str) -> tuple[str, str]:
    """('Regression', '#95 remove worship layer') for an issue file; ('Feature', 'Map lock') for tests/ui/test_map_lock.py."""
    name = re.sub(r"\.py$", "", path.replace("\\", "/").rsplit("/", 1)[-1]).removeprefix("test_")
    issue = re.match(r"issue_(\d+)_(.+)", name)
    feature = f"#{issue[1]} {issue[2].replace('_', ' ')}" if issue else name.replace("_", " ").capitalize()
    return kind_of(path)[0], feature


def what(item: pytest.Item) -> str:
    """The test's docstring, or its name in words, with any parameter other than the browser."""
    doc = (getattr(getattr(item, "function", None), "__doc__", None) or "").strip().splitlines()
    text = doc[0] if doc else item.originalname.removeprefix("test_").replace("_", " ").capitalize()
    params = getattr(item, "callspec", None)
    extra = [str(v) for k, v in (params.params.items() if params else []) if k != "browser_name"]
    return f"{text} ({', '.join(extra)})" if extra else text


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Mark each test with its kind, so ``-m smoke`` or ``-m security`` runs just that kind."""
    for item in items:
        item.add_marker(getattr(pytest.mark, kind_of(item.nodeid.split("::")[0])[1]))


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call):
    report = yield
    # One row per test: its call, or its setup when setup failed or skipped it.
    if report.when == "call" or (report.when == "setup" and not report.passed):
        kind, feature = where(item.nodeid.split("::")[0])
        reason = ""
        if not report.passed:
            text = str(report.longrepr[2] if report.skipped and isinstance(report.longrepr, tuple) else report.longrepr or "")
            lines = [line for line in text.splitlines() if line.startswith("E ")] or text.splitlines()[-1:]
            reason = _scrub(" ".join(line.removeprefix("E").strip() for line in lines[:2]))[:300]
        result = "KNOWN" if hasattr(report, "wasxfail") else RESULT.get(report.outcome, report.outcome.upper())
        if hasattr(report, "wasxfail"):
            reason = report.wasxfail or reason
        _rows.append({"kind": kind, "feature": feature, "check": what(item), "full": what(item),
                      "result": result, "seconds": report.duration,
                      "test": item.nodeid, "reason": reason})
    return report


def _order(r: dict) -> tuple:
    number = re.match(r"#(\d+)", r["feature"])  # issues by number: #95 before #100
    return (ORDER.index(r["kind"]) if r["kind"] in ORDER else len(ORDER), int(number[1]) if number else 0, r["feature"])


def write_spreadsheet(rows: list[dict], path: Path) -> Path:
    """Summary, All tests (with filters), then one sheet per kind. Returns the file written."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    fill = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "SKIP": "FFEB9C", "KNOWN": "F8CBAD"}
    head = ["Kind", "Feature", "What it checked", "Result", "Seconds", "Why it failed or skipped", "Test id"]
    keys = ["kind", "feature", "full", "result", "seconds", "reason", "test"]
    widths = [12, 30, 70, 9, 9, 70, 70]

    book = Workbook()
    summary = book.active
    summary.title = "Summary"
    summary.append(["GreenSpace-LST console tests", datetime.now().strftime("%Y-%m-%d %H:%M")])
    summary.append([])
    summary.append(["Kind", "Tests", "Passed", "Failed", "Skipped", "Known problems"])
    for kind in ORDER + ["Total"]:
        group = rows if kind == "Total" else [r for r in rows if r["kind"] == kind]
        if group:
            summary.append([kind, len(group), *(sum(r["result"] == res for r in group) for res in ("PASS", "FAIL", "SKIP", "KNOWN"))])
    for cell in (*summary[1], *summary[3]):
        cell.font = Font(bold=True)
    summary.column_dimensions["A"].width = 30

    def sheet(title: str, group: list[dict]) -> None:
        ws = book.create_sheet(title)
        ws.append(head)
        for r in group:
            ws.append([round(r[k], 2) if k == "seconds" else r[k] for k in keys])
            ws.cell(ws.max_row, 4).fill = PatternFill("solid", fgColor=fill.get(r["result"], "FFFFFF"))
        for i, width in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = width
        for cell in ws[1]:
            cell.font = Font(bold=True)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    sheet("All tests", rows)
    for kind in ORDER:
        group = [r for r in rows if r["kind"] == kind]
        if group:
            sheet(kind, group)
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)
    return path


def pytest_terminal_summary(terminalreporter):
    if not _rows:
        return
    rows = sorted(_rows, key=_order)
    for row in rows:
        if len(row["check"]) > MAX_CHECK:
            row["check"] = row["check"][: MAX_CHECK - 1] + "…"
    head = {"kind": "Kind", "feature": "Feature", "check": "What it checked", "result": "Result", "seconds": "Time"}
    width = {k: max(len(head[k]), *(len(str(r[k])) for r in rows)) for k in ("kind", "feature", "check", "result")}

    def cells(r: dict) -> list[str]:
        return [str(r["kind"]).ljust(width["kind"]), str(r["feature"]).ljust(width["feature"]), str(r["check"]).ljust(width["check"])]

    tr = terminalreporter
    tr.section("What was tested")
    tr.write_line("  ".join(cells(head) + [head["result"].ljust(width["result"]), head["seconds"]]), bold=True)
    tr.write_line("-" * (sum(width.values()) + 2 * 4 + 6))
    last = None
    for r in rows:
        group = (r["kind"], r["feature"])
        shown = cells(r) if group != last else ["".ljust(width["kind"]), "".ljust(width["feature"]), cells(r)[2]]
        last = group
        tr.write("  ".join(shown) + "  ")
        tr.write(r["result"].ljust(width["result"]), green=r["result"] == "PASS", red=r["result"] == "FAIL", yellow=r["result"] in ("SKIP", "KNOWN"), bold=True)
        tr.write(f"  {r['seconds']:5.1f}s\n")
    counts = {name: sum(r["result"] == name for r in rows) for name in WORD}
    tr.write_line(f"\n{len(rows)} checks: " + ", ".join(f"{n} {WORD[name]}" for name, n in counts.items() if n), bold=True)
    by_kind = ", ".join(f"{k} {sum(r['kind'] == k for r in rows)}" for k in ORDER if any(r["kind"] == k for r in rows))
    tr.write_line(f"By kind: {by_kind}")
    if os.environ.get("QC_REPORT", "1") != "0":
        path = write_spreadsheet(rows, REPORTS / f"qc-gis-tests-{datetime.now():%Y%m%d-%H%M%S}.xlsx")
        tr.write_line(f"Spreadsheet: {path}")
