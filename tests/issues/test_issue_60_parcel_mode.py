"""#60: parcel mode: draw, select or zoom to one very specific place (a house, a compound).

Done when: the Parcel tool zooms in and lets a person trace a lot; the result shows its area in m²
and values weighted by how much of it falls in each 40 m square, with a note that the data is
coarser than a house; Pick cell selects exactly one painted 40 m square.
"""

import re

from playwright.sync_api import expect


def _trace(console, fx=0.5, fy=0.5, r=0.05):
    """Click four corners around a point of the strip, then the first one again to close."""
    corners = [(-r, -r), (r, -r), (r, r), (-r, r)]
    points = [console.strip_point(fx + dx, fy + dy) for dx, dy in corners]
    for x, y in points:
        console.page.mouse.click(x, y)
        console.page.wait_for_timeout(120)
    console.page.mouse.click(*points[0])


def test_parcel_tool_zooms_in_close(console):
    console.open()
    start = console.map_zoom()
    console.draw_tool("Parcel").click()
    expect(console.draw_tool("Parcel")).to_have_attribute("aria-pressed", "true")
    console.page.wait_for_function("() => parseFloat(document.querySelector('#map').dataset.zoom) >= 17", timeout=10_000)
    assert console.map_zoom() > start


def test_parcel_shows_area_and_weighted_values(console):
    console.open()
    console.draw_tool("Parcel").click()
    console.wait_still()
    _trace(console)
    card = console.page.locator("#parcelcard")
    expect(card).to_be_visible()
    expect(card).to_contain_text(re.compile(r"Area\s*[\d,]+ m²"))
    expect(card).to_contain_text("Grid squares touched")
    expect(card).to_contain_text(re.compile(r"Surface heat\s*\d+\.\d °C"))
    expect(card).to_contain_text("weighted by how much of it falls in each")
    expect(console.scope_label()).to_have_text("Parcel")


def test_parcel_hint_tells_how_to_trace(console):
    console.open()
    console.draw_tool("Parcel").click()
    expect(console.right_panel).to_contain_text("click around its edge")


def test_escape_cancels_a_parcel(console):
    console.open()
    console.draw_tool("Parcel").click()
    console.wait_still()
    x, y = console.strip_point()
    console.page.mouse.click(x, y)
    console.page.keyboard.press("Escape")
    expect(console.draw_tool("Parcel")).to_have_attribute("aria-pressed", "false")
    expect(console.page.locator("#parcelcard")).to_have_count(0)
    expect(console.scope_label()).to_have_text("Study area")


def test_pick_cell_selects_exactly_one_square(console):
    console.open()
    console.draw_tool("Pick cell").click()
    console.wait_still()
    console.page.mouse.click(*console.strip_point(0.5, 0.55))
    card = console.page.locator("#parcelcard")
    expect(card).to_contain_text(re.compile(r"Area\s*1,600 m²"))
    expect(card).to_contain_text(re.compile(r"Grid squares touched\s*1(?!\d)"))
    expect(card).to_contain_text("exactly as painted on the map")
    expect(console.scope_label()).to_have_text("Cell")
    # The statistics are about that one square.
    expect(console.page.locator("#statcard .cap")).to_contain_text(re.compile(r"^\s*1 cells"))


def test_pick_cell_matches_the_hover_details(console):
    """The picked square reads the same heat as the hover details over it."""
    console.open()
    console.draw_tool("Pick cell").click()
    console.wait_still()
    point = console.strip_point(0.45, 0.5)
    console.page.mouse.click(*point)
    heat = re.search(r"Surface heat\s*([\d.]+)", console.page.locator("#parcelcard").inner_text())[1]
    console.page.mouse.move(point[0] + 1, point[1] + 1)
    console.page.mouse.move(*point)
    expect(console.hover_details).to_contain_text(re.compile(rf"LST\s*{re.escape(heat)}"))


def test_clear_ends_a_parcel_selection(console):
    console.open()
    console.draw_tool("Pick cell").click()
    console.wait_still()
    console.page.mouse.click(*console.strip_point())
    expect(console.page.locator("#parcelcard")).to_be_visible()
    console.page.locator(".selbar").get_by_role("button", name="Clear").click()
    expect(console.page.locator("#parcelcard")).to_have_count(0)
    expect(console.scope_label()).to_have_text("Study area")


def test_map_zooms_to_level_20_on_the_imagery(console):
    """Close enough to trace one house: the satellite basemap goes to zoom 20."""
    console.open()
    console.draw_tool("Parcel").click()
    console.wait_still()
    console.zoom_in(4)
    assert 19.5 <= console.map_zoom() <= 20.01, console.map_zoom()
