"""#84 and #83: Compare: two barangays side by side, each map with its own layer and overlay level."""

from playwright.sync_api import expect

from pages.compare import ComparePage


def test_two_maps_side_by_side(page, api):
    compare = ComparePage(page).open()
    a, b = compare.map("a").bounding_box(), compare.map("b").bounding_box()
    assert a["x"] + a["width"] <= b["x"] + 2, (a, b)


def test_each_side_has_its_own_overlay_level(page, api):
    compare = ComparePage(page).open()
    compare.set_opacity("a", 30)
    compare.expect_raster_opacities("a", [0.3])
    assert compare.raster_opacities("b") != [0.3]


def test_compare_exports_a_csv(page, api):
    ComparePage(page).open()
    with page.expect_download() as download:
        page.get_by_role("button", name="Export CSV").click()
    assert download.value.suggested_filename.endswith(".csv")


def test_each_compare_map_has_an_export(page, api):
    ComparePage(page).open()
    for side in ("A", "B"):
        expect(page.get_by_label(f"Export Map {side} view")).to_be_visible()
