"""The left panel: layers, display switches, the overlay bar, tools, timeline and theme."""

import re

import pytest
from playwright.sync_api import expect

LAYERS = {"Vegetation (NDVI)": "ndvi", "Surface temperature (LST)": "lst", "Heat residual": "resid", "Vegetation class": "class", "Building cover": "built"}


@pytest.mark.parametrize("name,key", list(LAYERS.items()))
def test_each_layer_paints_and_is_kept_in_the_address(console, name, key):
    console.open()
    console.layer(name).click()
    expect(console.layer(name)).to_have_attribute("aria-pressed", "true")
    expect(console.left_panel.locator('.layer[aria-pressed="true"]')).to_have_count(1)
    expect(console.map).to_have_attribute("data-layers", re.compile(r"\bdata-top\b"))
    if key != "ndvi":
        expect(console.page).to_have_url(re.compile(rf"layer={key}"))


def test_layer_from_the_address_opens_selected(console):
    console.open("layer=lst")
    expect(console.layer("Surface temperature (LST)")).to_have_attribute("aria-pressed", "true")


@pytest.mark.parametrize("percent", [0, 25, 50, 100])
def test_overlay_bar_reads_back_its_value(console, percent):
    console.open()
    console.set_overlay(percent)
    expect(console.page.locator("#op-out")).to_have_text(str(percent))


@pytest.mark.parametrize("label", ["Lock colour ramp scale across years", "Stack NDVI and LST", "Barangay boundaries", "Barangay labels"])
def test_display_switches_flip(console, label):
    console.open()
    switch = console.switch(label)
    before = switch.get_attribute("aria-checked")
    switch.click()
    expect(switch).not_to_have_attribute("aria-checked", before)
    switch.click()
    expect(switch).to_have_attribute("aria-checked", before)


def test_hiding_boundaries_removes_their_lines(console):
    console.open()
    expect(console.map).to_have_attribute("data-layers", re.compile(r"\bbgy-line\b"))
    console.switch("Barangay boundaries").click()
    expect(console.map).not_to_have_attribute("data-layers", re.compile(r"\bbgy-line\b"))


@pytest.mark.parametrize("tool", ["Layers", "Live GIS", "Reference", "Composite"])
def test_each_tool_opens_its_panel(console, tool):
    console.open()
    console.open_tool(tool)
    expect(console.tool(tool)).to_have_attribute("aria-pressed", "true")
    expect(console.left_panel).to_have_attribute("aria-label", re.compile(tool.split()[0]))


@pytest.mark.parametrize("key", ["satellite", "streets", "dark", "light"])
def test_each_basemap_can_be_chosen(console, key):
    console.open()
    console.basemap(key).click()
    expect(console.basemap(key)).to_have_attribute("aria-pressed", "true")


@pytest.mark.parametrize("year", ["2017", "2020", "2024"])
def test_timeline_switches_year(console, year):
    console.open()
    button = console.page.locator(f'.scrubber-track [data-period="{year}"]')
    button.click()
    expect(button).to_have_attribute("aria-pressed", "true", timeout=30_000)
    expect(console.page.locator('.scrubber-track [data-period="2026"]')).to_have_attribute("aria-pressed", "false")


def test_timeline_change_mode_toggles(console):
    console.open()
    delta = console.page.locator('[data-period="delta"]')
    delta.click()
    expect(delta).to_have_attribute("aria-pressed", "true", timeout=30_000)
    delta.click()
    expect(delta).to_have_attribute("aria-pressed", "false")


def test_timeline_ball_follows_the_year(console):
    console.open()
    thumb = console.page.locator(".scrubber-thumb")
    expect(thumb).to_be_attached()
    before = thumb.bounding_box()["x"]
    console.page.locator('.scrubber-track [data-period="2015"]').click()
    console.page.wait_for_timeout(500)
    assert thumb.bounding_box()["x"] < before


@pytest.mark.parametrize("theme", ["Dark", "Light"])
def test_theme_switch_sets_the_page_theme(console, theme):
    console.open()
    console.page.get_by_role("radio", name=theme).click()
    expect(console.page.locator("html")).to_have_attribute("data-theme", theme.lower())


def test_theme_choice_survives_a_reload(console):
    console.open()
    console.page.get_by_role("radio", name="Light").click()
    console.page.reload()
    expect(console.page.locator("html")).to_have_attribute("data-theme", "light")


@pytest.mark.parametrize("tab", ["overview", "charts", "fit"])
def test_analytics_tabs_switch_and_are_remembered(console, tab):
    console.open()
    console.inspector(tab)
    expect(console.right_panel.locator(f'[data-tab="{tab}"]')).to_have_attribute("aria-pressed", "true")
    console.page.reload()
    expect(console.right_panel.locator(f'[data-tab="{tab}"]')).to_have_attribute("aria-pressed", "true")


def test_selecting_a_barangay_fills_the_island(console):
    console.open()
    console.select_barangay("Batasan Hills")
    expect(console.island).to_contain_text("Batasan Hills")
    expect(console.island).to_contain_text(re.compile(r"\d+\.\d\s*°C"))
    expect(console.page).to_have_url(re.compile(r"select="))
