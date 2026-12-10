"""Chart marks are interactive: a scatter dot, a barangay bar and a histogram bar each show their
value on hover and do something on click."""

import re

from playwright.sync_api import expect


def _charts(console):
    console.open()
    console.inspector("charts")
    for name in ("Vegetation vs. temperature", "Temperature by barangay", "How temperatures are spread"):
        console.open_fold(name)


def _find_dot(console):
    """Sweep the scatter until a dot is under the pointer, as a person hunting for one does."""
    box = console.page.locator("#c-scatter").bounding_box()
    for fy in (0.3, 0.4, 0.5, 0.6, 0.2, 0.7):
        for fx in (0.3, 0.4, 0.5, 0.25, 0.6, 0.7):
            x, y = box["x"] + box["width"] * fx, box["y"] + box["height"] * fy
            console.page.mouse.move(x, y)
            if console.page.locator(".chartdot").count():
                return x, y
    raise AssertionError("no scatter dot found under the pointer")


def test_scatter_dot_shows_its_values(console):
    _charts(console)
    _find_dot(console)
    tip = console.page.locator("#rs-scatter .charttip")
    expect(tip).to_contain_text(re.compile(r"Greenery -?\d\.\d\d · \d+\.\d °C"))


def test_scatter_tip_names_the_barangay(console):
    _charts(console)
    _find_dot(console)
    expect(console.page.locator("#rs-scatter .charttip b")).to_have_text(re.compile(r"\w+"))


def test_clicking_a_dot_selects_its_barangay(console):
    _charts(console)
    x, y = _find_dot(console)
    name = console.page.locator("#rs-scatter .charttip b").inner_text()
    console.page.mouse.click(x, y)
    expect(console.island).to_contain_text(name)


def test_scatter_tip_goes_away_off_the_chart(console):
    _charts(console)
    _find_dot(console)
    console.page.mouse.move(5, 5)
    expect(console.page.locator(".chartdot")).to_have_count(0)


def test_barangay_bar_shows_its_values_and_selects(console):
    _charts(console)
    bars = console.page.locator("#c-bar")
    box = bars.bounding_box()
    console.page.mouse.move(box["x"] + box["width"] * 0.6, box["y"] + 14)
    tip = console.page.locator("#rs-bars .charttip")
    expect(tip).to_contain_text(re.compile(r"\d+\.\d\d °C · NDVI"))
    name = tip.locator("b").inner_text()
    console.page.mouse.click(box["x"] + box["width"] * 0.6, box["y"] + 14)
    expect(console.island).to_contain_text(name)


def _hist_bar(console, fx=0.75):
    box = console.page.locator("#c-hist").bounding_box()
    return box["x"] + box["width"] * fx, box["y"] + box["height"] * 0.6


def test_histogram_bar_shows_its_share(console):
    _charts(console)
    console.page.mouse.move(*_hist_bar(console))
    tip = console.page.locator("#rs-spread .charttip")
    expect(tip).to_contain_text(re.compile(r"\d+–\d+ °C"))
    expect(tip).to_contain_text(re.compile(r"\d+\.\d% of squares"))
    expect(tip).to_contain_text("Click to show these places on the map")


def test_histogram_bar_highlights_its_places_on_the_map(console):
    _charts(console)
    console.page.mouse.click(*_hist_bar(console))
    expect(console.page.locator("#rs-spread .cap")).to_contain_text(re.compile(r"Map shows \d+–\d+ °C"))
    expect(console.map).to_have_attribute("data-layers", re.compile(r"\bband\b"))


def test_clicking_the_bar_again_clears_the_map(console):
    _charts(console)
    console.page.mouse.click(*_hist_bar(console))
    expect(console.map).to_have_attribute("data-layers", re.compile(r"\bband\b"))
    console.page.mouse.click(*_hist_bar(console))
    expect(console.map).not_to_have_attribute("data-layers", re.compile(r"\bband\b"))


def test_leaving_the_charts_clears_the_highlight(console):
    _charts(console)
    console.page.mouse.click(*_hist_bar(console))
    expect(console.map).to_have_attribute("data-layers", re.compile(r"\bband\b"))
    console.inspector("overview")
    expect(console.map).not_to_have_attribute("data-layers", re.compile(r"\bband\b"))


def test_histogram_tip_compares_with_the_city_when_scoped(console):
    console.open()
    console.select_barangay("Batasan Hills")
    console.inspector("charts")
    console.open_fold("How temperatures are spread")
    console.page.mouse.move(*_hist_bar(console))
    expect(console.page.locator("#rs-spread .charttip")).to_contain_text("city")
