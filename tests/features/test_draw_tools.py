"""Drawing an area: a box by dragging, a polygon by clicking corners. The statistics follow it."""

import re

import pytest
from playwright.sync_api import expect

TOOLS = ["Draw box", "Draw polygon", "Parcel", "Pick cell"]


def test_the_four_draw_tools_are_offered(console):
    console.open()
    for name in TOOLS:
        expect(console.draw_tool(name)).to_be_visible()
        expect(console.draw_tool(name)).to_have_attribute("aria-pressed", "false")


@pytest.mark.parametrize("name", TOOLS)
def test_a_tool_arms_and_disarms(console, name):
    console.open()
    console.draw_tool(name).click()
    expect(console.draw_tool(name)).to_have_attribute("aria-pressed", "true")
    expect(console.right_panel).to_contain_text("Esc or the button again cancels")
    console.draw_tool(name).click()
    expect(console.draw_tool(name)).to_have_attribute("aria-pressed", "false")


def test_only_one_tool_is_armed_at_a_time(console):
    console.open()
    console.draw_tool("Draw box").click()
    console.draw_tool("Draw polygon").click()
    expect(console.right_panel.locator('.drawtools button[aria-pressed="true"]')).to_have_count(1)


def test_drawing_a_box_scopes_the_statistics(console):
    console.open()
    console.draw_tool("Draw box").click()
    x0, y0 = console.strip_point(0.4, 0.4)
    x1, y1 = console.strip_point(0.6, 0.6)
    console.page.mouse.move(x0, y0)
    console.page.mouse.down()
    console.page.mouse.move(x1, y1, steps=8)
    console.page.mouse.up()
    expect(console.scope_label()).to_have_text("Drawn box")
    expect(console.page.locator("#statcard .cap")).to_contain_text(re.compile(r"[\d,]+ cells"))


def test_drawing_a_polygon_scopes_the_statistics(console):
    console.open()
    console.draw_tool("Draw polygon").click()
    points = [console.strip_point(*p) for p in ((0.4, 0.4), (0.6, 0.42), (0.55, 0.6))]
    for x, y in points:
        console.page.mouse.click(x, y)
    console.page.mouse.dblclick(*console.strip_point(0.42, 0.58))
    expect(console.scope_label()).to_have_text("Drawn polygon")


def test_a_drawn_area_can_be_downloaded_as_csv(console):
    console.open()
    console.draw_tool("Draw box").click()
    x0, y0 = console.strip_point(0.4, 0.4)
    x1, y1 = console.strip_point(0.6, 0.6)
    console.page.mouse.move(x0, y0)
    console.page.mouse.down()
    console.page.mouse.move(x1, y1, steps=8)
    console.page.mouse.up()
    with console.page.expect_download() as download:
        console.page.locator("#statcard").get_by_role("button", name="Download CSV").click()
    assert download.value.suggested_filename.endswith(".csv")
    assert "drawn-box" in download.value.suggested_filename


def test_picking_a_barangay_disarms_a_tool(console):
    console.open()
    console.draw_tool("Draw box").click()
    console.select_barangay("Batasan Hills")
    expect(console.draw_tool("Draw box")).to_have_attribute("aria-pressed", "false")
    expect(console.scope_label()).to_have_text("Batasan Hills")
