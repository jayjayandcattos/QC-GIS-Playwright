# QC-GIS Playwright

End-to-end tests for the GreenSpace–LST console written by Justin Rivera

## This uses pytest-playwright and it runs with `uv`.

## Run

1. Start the console in the GIS repo (`npm run dev` or `npm run build && npm run start`). The
   database does not need to be running: see "Data" below.
2. Here, once:

   ```bash
   uv sync
   uv run playwright install chromium
   ```

3. Run the suite:

   ```bash
   uv run pytest
   ```

   Another copy of the console: `uv run pytest --base-url http://127.0.0.1:3100`.
   One file or one test: `uv run pytest tests/issues/test_issue_104_opacity_zero.py -k stacked`.
   Watch it: add `--headed --slowmo 300`. Traces for failures: add `--tracing retain-on-failure`.

   After every run a **"What was tested"** table lists each test grouped by kind (Smoke, Security,
   Feature, Regression, Planned) and feature, with what it checked, PASS / FAIL / SKIP / KNOWN and
   its time (`tests/summary.py`). A test's docstring, when it has one, becomes its description.
   The same results are also written to a spreadsheet; see [Results spreadsheet](#results-spreadsheet).

## Data

The console's database is still experimental, so the tests do not depend on it. The `api`
fixture (`tests/conftest.py`) answers every `/api` read from the data files the GIS repo ships
(`public/data`), which are what the API serves. Writes are refused in this mode.

- `QC_DATA_DIR=...` points at those files if the GIS repo is not next to this one.
- `QC_API=live` lets requests reach the real API and database instead; that is where upload and
  delete tests will go once the database settles.

## Sign-in

The console needs an account, so the suite signs in once through the API at the start and signs
out at the end. It uses `QC_USERNAME` / `QC_PASSWORD`, or else `ADMIN_USERNAME` / `ADMIN_PASSWORD`
from the GIS repo's `.env`; the database must be up (`npm run db:up`, `npm run db:admin`).

Failed sign-ins count toward the console's lockout (5 per username or address in 15 minutes).
The security tests make at most three, all for made-up usernames, and sign in properly right after
each one, which clears the count: a run never locks the people on this machine out. The password
is never printed: it is blanked from every failure reason the report writes.

## Kinds of test

Every test has a kind, taken from its folder, so the report never mixes them up:

| Kind | Folder | What it answers | Run only these |
|---|---|---|---|
| Smoke | `tests/smoke` | Does every page and data endpoint come up at all? | `uv run pytest -m smoke` |
| Security | `tests/security` | Vulnerabilities: access without an account, sign-in, open redirect, XSS, cookies, headers | `uv run pytest -m security` |
| Feature | `tests/features`, `tests/ui` | Does each console feature behave as designed? | `uv run pytest -m feature` |
| Regression | `tests/issues` | Does each fixed GitHub issue (GIS repo) stay fixed? | `uv run pytest -m regression` |
| Planned | `tests/future` | What is not covered yet, and why (always skipped) | `uv run pytest -m planned` |

A security weakness the GIS repo has not fixed yet is an `xfail` test whose reason says what is
missing and where to fix it. It shows as **KNOWN** (not FAIL), and turns into a failure the day it
is fixed, as a reminder to remove the mark.

## Results spreadsheet

After every run the "What was tested" table is printed, and the same results are written to
`reports/qc-gis-tests-<date>-<time>.xlsx` (git-ignored):

- **Summary**: counts per kind: passed, failed, skipped, known problems.
- **All tests**: every check with its kind, feature, result, time, why it failed or was skipped,
  and its test id, with filters on every column.
- **Smoke**, **Security**, **Feature**, **Regression**, **Planned**: the same, one kind per sheet.

`QC_REPORT=0` skips the file.

## Layout

```text
tests/
├── conftest.py   fixtures: sign-in, browser defaults, the api mock, page errors, offline, signed-out clients
├── summary.py    the results table, the kinds, the spreadsheet
├── pages/        page objects: console, compare, about (homepage)
├── smoke/        every page and endpoint comes up
├── security/     access control, sign-in, injection (XSS), response headers
├── features/     console features: parcel tools, charts, tips, layers, timeline, admin, views
├── ui/           behaviour: navigation, map lock, side panels, selection and hover details
├── issues/       one file per GitHub issue of the GIS repo: test_issue_<number>_<slug>.py
└── future/       planned tests, skipped with the reason they wait
```

A failing test's file says which feature or issue broke.
