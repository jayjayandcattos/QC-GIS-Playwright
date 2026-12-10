"""Model fit tiles are buttons with a plain-language meaning, and every number and chart explains itself on hover."""

import re

import pytest
from playwright.sync_api import expect

TILES = {"s-r": "greenery and heat move together", "s-r2": "explains", "s-slope": "cooler", "s-n": "40 m squares"}
AFTER = "(el) => getComputedStyle(el, '::after').content"


def _tile(console, tile_id):
    return console.page.locator(f"button.stat:has(#{tile_id})")


@pytest.mark.parametrize("tile_id,words", list(TILES.items()))
def test_each_tile_carries_a_plain_meaning(console, tile_id, words):
    console.open()
    console.inspector("fit")
    tile = _tile(console, tile_id)
    expect(tile).to_have_attribute("data-tip", re.compile(words))
    # Screen readers get the same sentence.
    expect(tile.locator(".sr")).to_contain_text(words)


def test_tile_meaning_shows_on_hover(console):
    console.open()
    console.inspector("fit")
    tile = _tile(console, "s-r")
    tile.hover()
    console.page.wait_for_timeout(600)  # the tip waits a moment so passing over it does not flash
    assert "greenery" in tile.evaluate(AFTER)
    assert tile.evaluate("(el) => getComputedStyle(el, '::after').visibility") == "visible"


def test_tile_meaning_shows_on_keyboard_focus(console):
    console.open()
    console.inspector("fit")
    _tile(console, "s-r2").focus()
    console.page.keyboard.press("Tab")
    console.page.keyboard.press("Shift+Tab")
    console.page.wait_for_timeout(600)
    assert _tile(console, "s-r2").evaluate("(el) => getComputedStyle(el, '::after').visibility") == "visible"


@pytest.mark.parametrize("tile_id", ["s-r", "s-r2", "s-slope"])
def test_fit_tiles_open_the_scatter_chart(console, tile_id):
    console.open()
    console.inspector("fit")
    _tile(console, tile_id).click()
    expect(console.right_panel.locator('[data-tab="charts"]')).to_have_attribute("aria-pressed", "true")
    expect(console.page.locator("#c-scatter")).to_be_in_viewport()


def test_cells_tile_opens_the_temperature_spread(console):
    console.open()
    console.inspector("fit")
    _tile(console, "s-n").click()
    expect(console.page.locator("#c-hist")).to_be_visible()


def test_tiles_follow_the_selection(console):
    console.open()
    console.inspector("fit")
    city = console.page.locator("#s-n").inner_text()
    console.select_barangay("Batasan Hills")
    console.inspector("fit")
    expect(console.page.locator("#s-n")).not_to_have_text(city)


@pytest.mark.parametrize("title", ["Vegetation vs. temperature", "Temperature by barangay", "How temperatures are spread"])
def test_chart_titles_explain_the_chart(console, title):
    console.open()
    console.inspector("charts")
    tip = console.right_panel.locator(".hastip", has_text=title)
    expect(tip).to_have_attribute("data-tip", re.compile(r"\w+.{40,}"))


@pytest.mark.parametrize("name", ["Mean", "Median", "Mode", "LST", "NDVI", "Building %"])
def test_statistics_rows_and_columns_explain_themselves(console, name):
    console.open()
    tip = console.page.locator("#statcard .hastip", has_text=name).first
    expect(tip).to_have_attribute("data-tip", re.compile(r".{10,}"))


@pytest.mark.parametrize("layer", ["Vegetation (NDVI)", "Surface temperature (LST)", "Heat residual", "Vegetation class", "Building cover"])
def test_layer_info_buttons_explain_each_layer(console, layer):
    """#66 too: the (i) beside each layer says what it means."""
    console.open()
    button = console.page.get_by_role("button", name=f"What is {layer}?")
    button.hover()
    bubble = console.page.locator(f"#{button.get_attribute('aria-describedby')}".replace(":", "\\:"))
    expect(bubble).to_be_visible()
    expect(bubble).to_contain_text(re.compile(r"\w{3,}"))
