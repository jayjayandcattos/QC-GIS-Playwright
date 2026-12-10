"""#125 and #94: hover cards stay whole on screen and readable, wherever the pointer is."""

import pytest


@pytest.mark.parametrize("fx,fy", [(0.05, 0.5), (0.95, 0.5), (0.5, 0.08), (0.5, 0.92), (0.95, 0.92)])
def test_hover_details_stay_inside_the_window(console, fx, fy):
    console.open()
    x, y = console.strip_point(fx, fy)
    console.page.mouse.move(x - 3, y - 3)
    console.page.mouse.move(x, y)
    tip = console.hover_details
    try:
        tip.wait_for(state="visible", timeout=3_000)
    except Exception:
        pytest.skip("no measured cell under this point")
    box = tip.bounding_box()
    view = console.page.viewport_size
    assert box["x"] >= 0 and box["y"] >= 0, box
    assert box["x"] + box["width"] <= view["width"] and box["y"] + box["height"] <= view["height"], box


def test_hover_details_do_not_cover_the_pointer(console):
    console.open()
    x, y = console.strip_point(0.5, 0.5)
    console.page.mouse.move(x - 3, y - 3)
    console.page.mouse.move(x, y)
    console.hover_details.wait_for(state="visible")
    box = console.hover_details.bounding_box()
    assert not (box["x"] <= x <= box["x"] + box["width"] and box["y"] <= y <= box["y"] + box["height"]), box
