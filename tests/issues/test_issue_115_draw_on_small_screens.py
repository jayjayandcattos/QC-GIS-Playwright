"""#115: draw box and draw polygon work on small screens (touch)."""

import pytest
from playwright.sync_api import expect


@pytest.fixture
def phone(browser, pytestconfig, signed_in, context):
    from pages.console import ConsolePage

    ctx = browser.new_context(base_url=pytestconfig.getoption("base_url"), viewport={"width": 390, "height": 844},
                              has_touch=True, is_mobile=True, storage_state=signed_in, reduced_motion="reduce")
    yield ConsolePage(ctx.new_page())
    ctx.close()


def test_draw_tools_are_reachable_on_a_phone(phone):
    phone.page.goto("/console")
    phone.wait_painted()
    tools = phone.page.locator('.drawtools[role="group"] button')
    tools.first.scroll_into_view_if_needed()
    assert tools.count() == 4
    for i in range(4):
        expect(tools.nth(i)).to_be_enabled()


def test_polygon_by_taps_on_a_phone(phone):
    phone.page.goto("/console")
    phone.wait_painted()
    phone.page.locator(".drawtools button", has_text="Draw polygon").tap()
    # On a phone the analytics sheet covers the lower map: tap the strip between the layer chips and it.
    top, bottom = 70, phone.right_panel.bounding_box()["y"] - 15
    width = phone.map.bounding_box()["width"]
    points = [(0.3, 0.1), (0.7, 0.15), (0.6, 0.9)]
    at = [(width * fx, top + (bottom - top) * fy) for fx, fy in points]
    for x, y in at:
        phone.page.touchscreen.tap(x, y)
        phone.page.wait_for_timeout(150)
    phone.page.touchscreen.tap(*at[0])
    expect(phone.scope_label()).to_have_text("Drawn polygon")
