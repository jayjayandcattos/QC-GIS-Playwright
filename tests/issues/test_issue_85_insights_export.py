"""#85: Relationship (now Insights): export to Excel and PDF."""

import zipfile

from playwright.sync_api import expect


def test_insights_exports_an_excel_workbook(console):
    console.open("tab=relationship")
    with console.page.expect_download(timeout=60_000) as download:
        console.view("Insights").get_by_role("button", name="Export Excel").click()
    assert download.value.suggested_filename.endswith(".xlsx")
    # An .xlsx is a zip with a workbook inside.
    assert "xl/workbook.xml" in zipfile.ZipFile(download.value.path()).namelist()


def test_insights_offers_a_pdf(console):
    console.open("tab=relationship")
    expect(console.view("Insights").get_by_role("button", name="Export PDF")).to_be_visible()
