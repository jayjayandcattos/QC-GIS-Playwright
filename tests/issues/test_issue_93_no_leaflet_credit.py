"""#93: remove the Leaflet and Esri credit line from the maps (credits move to a quiet button)."""

from playwright.sync_api import expect


def test_no_leaflet_credit_on_the_console(console):
    console.open()
    expect(console.page.locator(".leaflet-control-attribution")).to_have_count(0)
    expect(console.map).not_to_contain_text("Leaflet")


def test_credits_live_behind_a_button(console):
    console.open()
    button = console.page.locator(".mapcredits-btn").first
    expect(button).to_be_visible()
    button.click()
    expect(console.page.get_by_role("region", name="Map data credits").first).to_be_visible()
