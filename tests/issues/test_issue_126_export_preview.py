"""#126 and #88: exporting the map (image or PDF) shows a preview before anything is saved."""

import pytest
from playwright.sync_api import expect


def _open_export(console, kind):
    console.page.get_by_label("Export Console map view").click()
    console.page.locator(".mapexport-menu").get_by_role("button", name=kind).click()
    dialog = console.page.get_by_role("dialog", name="Preview of the Console map export")
    expect(dialog).to_be_visible(timeout=30_000)
    return dialog


@pytest.mark.parametrize("kind", ["PNG image", "PDF document"])
def test_export_opens_a_preview_first(console, kind):
    console.open()
    downloads = []
    console.page.on("download", lambda d: downloads.append(d))
    dialog = _open_export(console, kind)
    expect(dialog.locator("img")).to_be_visible()
    assert dialog.locator("img").evaluate("img => img.complete && img.naturalWidth > 0")
    assert downloads == []


def test_cancel_saves_nothing(console):
    console.open()
    downloads = []
    console.page.on("download", lambda d: downloads.append(d))
    dialog = _open_export(console, "PNG image")
    dialog.get_by_role("button", name="Cancel").click()
    expect(dialog).to_have_count(0)
    console.page.wait_for_timeout(500)
    assert downloads == []


def test_save_downloads_the_previewed_file(console):
    console.open()
    dialog = _open_export(console, "PNG image")
    name = dialog.locator(".mono").inner_text()
    with console.page.expect_download() as download:
        dialog.get_by_role("button", name="Save PNG").click()
    assert download.value.suggested_filename == name
    assert open(download.value.path(), "rb").read(8) == b"\x89PNG\r\n\x1a\n"
