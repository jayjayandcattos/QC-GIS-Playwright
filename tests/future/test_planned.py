"""Planned tests: written down now, built later. Each one is skipped with why it waits, so every
run's report (and spreadsheet, sheet "Planned") shows what is still not covered.

To build one: move it to the right folder (smoke, security, features or issues), write the
steps, and delete its line here.
"""

import pytest

PLANNED = [
    # (area, what it will check, why it waits)
    ("Security", "A viewer account cannot open /admin or /upload, and gets 403 from every write", "needs a throwaway viewer account the suite creates and deletes (database)"),
    ("Security", "An editor can edit places but not accounts", "needs a throwaway editor account (database)"),
    ("Security", "The 6th wrong password in 15 minutes is refused with 429 and Retry-After", "would lock this machine out for 15 minutes: run only on a CI box with its own address"),
    ("Security", "A new account must change its password before the console opens", "needs a throwaway account created with a temporary password (database)"),
    ("Security", "Sign out everywhere ends a second browser's session", "needs a throwaway account (database)"),
    ("Security", "A session idle for 2 hours is refused", "needs the clock moved or a session row aged in the database"),
    ("Security", "Usernames longer than 64 characters are refused before they are checked or logged", "the GIS repo accepts and logs them today: write it with the fix"),
    ("Security", "Uploaded GeoJSON with script in a name is shown as text on the map and in the table", "needs an upload test file and a database that is reset after the run"),
    ("Security", "An upload over the size limit is refused before it is read", "needs QC_API=live and a database reset"),
    ("Feature", "Upload a facilities file, preview it, commit it, delete it and restore it", "needs QC_API=live and a database reset after the run"),
    ("Feature", "Save a barangay edit, see it on the map, then revert it", "needs QC_API=live and a database reset after the run"),
    ("Feature", "Create, reset and disable an account from Administration", "needs a database reset after the run"),
    ("Feature", "Timelapse play steps through every year and stops at 2026", "slow (12 years): add as a nightly test"),
    ("Feature", "Compare: a different year on each side", "needs the year control on each compare side"),
    ("Feature", "Planner: a drawn area gives the cooling estimate", "waiting for the planner's figures to be final"),
    ("Feature", "Live GIS weather and air quality show when online and say so when offline", "needs the weather API mocked"),
    ("Regression", "#114: road signs do not flicker or jump while zooming", "needs a frame-by-frame screenshot comparison"),
    ("Regression", "#118: a barangay name is not shown twice (our label and the basemap's)", "needs a way to read the basemap's label layer"),
    ("Regression", "#92: map overlays are crisp at every zoom (nearest sampling)", "needs pixel sampling of the map canvas"),
    ("Regression", "#97: exported PDFs have the Quezon City letterhead", "needs PDF text extraction (pypdf)"),
    ("Performance", "Switching a layer or a year paints within 100 ms on a mid-range laptop", "needs a fixed CPU throttle to be repeatable"),
    ("Performance", "No frame longer than 50 ms while zooming with the wheel", "needs a fixed CPU throttle to be repeatable"),
    ("Accessibility", "Every page passes axe-core with no serious problems", "needs axe-core added to the suite"),
    ("Accessibility", "The whole console can be used with the keyboard only", "long scripted walk-through: write it after the layout settles"),
    ("Smoke", "A production build (npm run build && npm start) passes the smoke tests", "run in CI against port 3100"),
]


@pytest.mark.parametrize("area,check,why", PLANNED, ids=[f"{a}: {c[:40]}" for a, c, _ in PLANNED])
def test_planned(area, check, why):
    pytest.skip(f"Planned ({area}): {why}")
