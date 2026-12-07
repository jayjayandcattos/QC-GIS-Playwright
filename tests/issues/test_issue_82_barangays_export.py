"""#82: Barangays: export CSV and PDF, for one barangay and for all.

Done when: the table exports what it shows, the whole city, and one selected barangay, as CSV,
and the whole city as a PDF report.
"""

import csv
import io

from playwright.sync_api import expect


def _csv(download) -> list[list[str]]:
    text = open(download.path(), encoding="utf-8-sig").read()
    return list(csv.reader(io.StringIO(text)))


def test_export_all_csv_has_every_barangay(console):
    console.open("tab=barangays")
    with console.page.expect_download() as download:
        console.page.locator("#tb-export-all-csv").click()
    rows = _csv(download.value)
    assert download.value.suggested_filename.endswith(".csv")
    assert len(rows) - 1 >= 140, len(rows)
    assert any("lst" in h.lower() or "temperature" in h.lower() for h in rows[0]), rows[0]


def test_export_one_selected_barangay(console):
    console.open("tab=barangays")
    console.page.locator("#tb-body tr").first.click()
    with console.page.expect_download() as download:
        console.page.locator("#tb-export").click()
    assert len(_csv(download.value)) == 2  # the header and that one barangay


def test_export_follows_the_search(console):
    console.open("tab=barangays")
    console.page.locator("#tb-search").fill("Batasan")
    with console.page.expect_download() as download:
        console.page.locator("#tb-export").click()
    rows = _csv(download.value)
    assert 2 <= len(rows) <= 10 and all("Batasan" in ",".join(r) for r in rows[1:]), rows[:3]


def test_export_all_pdf_makes_a_pdf(console):
    console.open("tab=barangays")
    with console.page.expect_download(timeout=60_000) as download:
        console.page.locator("#tb-export-all-pdf").click()
    assert download.value.suggested_filename.endswith(".pdf")
    assert open(download.value.path(), "rb").read(5) == b"%PDF-"
    expect(console.page.locator("#tb-export-all-pdf")).to_be_enabled()
