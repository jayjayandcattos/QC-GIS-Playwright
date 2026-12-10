"""The console page (``/console``): map, side panels, layers, selection and the bottom bar.

Locators prefer the roles and labels the app already exposes; a few stable ids and classes stand
in where there is no role (the map, the island, the hover details, the offline pill).

The map is drawn on the GPU (MapLibre), so there are no tiles or outline paths to measure. Each map
publishes its state on its container when it settles (lib/safenet/glmap.ts publishState):
data-ready, data-zoom, data-layers, data-opacity, data-city-box, and data-moving while it moves.
"""

from playwright.sync_api import Locator, Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

# A range input is set the way a drag sets it: native setter, then the input event React listens to.
SET_RANGE = """(el, value) => {
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, String(value));
  el.dispatchEvent(new Event('input', { bubbles: true }));
}"""

# Where the city sits on screen, in viewport pixels, as the map last settled.
CITY_BOX = "(map) => JSON.parse(map.dataset.cityBox)"

# Opacity of every data layer on the map, bottom first.
RASTER_OPACITY = "(map) => JSON.parse(map.dataset.opacity || '[]')"


def wait_for_opacities(page: Page, root: str, expected: list[float]) -> None:
    check = f"([root, want]) => JSON.stringify(({RASTER_OPACITY})(document.querySelector(root))) === JSON.stringify(want)"
    try:
        page.wait_for_function(check, arg=[root, expected], timeout=5_000)
    except PlaywrightTimeoutError:
        assert page.locator(root).evaluate(RASTER_OPACITY) == expected


# The views in the dock: the name a person reads, and the key in the address and section id.
VIEWS = {"Console": "console", "Compare": "compare", "Planner": "planner", "Insights": "relationship", "Barangays": "barangays", "Method": "method"}


class ConsolePage:
    def __init__(self, page: Page):
        self.page = page
        self.map = page.locator("#map")
        self.zoom_label = page.locator("#mapctl .zl")
        self.island = page.locator(".island")
        self.hover_details = page.locator(".hovertip")
        self.offline_pill = page.locator(".offlinepill")
        self.map_note = page.locator(".mapnote")
        self.overlay = page.locator("#op")
        self.left_panel = page.locator(".rail-left")
        self.right_panel = page.locator(".rail-right")

    # ---- navigation
    def open(self, query: str = "") -> "ConsolePage":
        self.page.goto("/console" + (f"?{query}" if query else ""))
        # Only the console tab mounts the map on load; other tabs mount on first visit.
        if "tab=" not in query or "tab=console" in query:
            self.wait_painted()
        return self

    def wait_painted(self, root: str = "#map") -> None:
        expect(self.page.locator(f"{root}[data-ready]")).to_be_attached(timeout=60_000)

    def tab(self, name: str) -> Locator:
        return self.page.get_by_role("tab", name=name)

    def go_to_view(self, name: str) -> None:
        self.tab(name).click()
        expect(self.tab(name)).to_have_attribute("aria-selected", "true")

    def view(self, name: str) -> Locator:
        """A view's section, by the name in the dock (Insights is ``#view-relationship``)."""
        return self.page.locator(f"#view-{VIEWS[name]}")

    # ---- map
    def zoom_level(self) -> float:
        return float(self.zoom_label.inner_text().lstrip("z"))

    def zoom_button(self, name: str) -> Locator:
        """A zoom button, with the zoom box shown: it hides until its handle is pointed at, as a person does."""
        # Once open, the box covers its handle; pointing at the spot keeps it open either way.
        self.page.locator("#mapctl-peek").hover(force=True)
        return self.page.get_by_role("button", name=name)

    def zoom_out(self, times: int = 1) -> None:
        for _ in range(times):
            self.zoom_button("Zoom out").click()
        self.wait_still()

    def zoom_in(self, times: int = 1) -> None:
        for _ in range(times):
            self.zoom_button("Zoom in").click()
        self.wait_still()

    def wait_still(self, root: str = "#map") -> None:
        """Wait until the city stops moving on screen (zoom and pan animations have landed)."""
        self.page.wait_for_function(
            "(root) => { const m = document.querySelector(root); return !!m && !m.dataset.moving; }", arg=root, timeout=10_000
        )
        last = None
        for _ in range(40):
            now = self.city_box(root)
            if now == last:
                return
            last = now
            self.page.wait_for_timeout(250)

    def drag_map(self, dx: float, dy: float, start: tuple[float, float] | None = None) -> None:
        """Drag the map; the pointer stays over the map strip between the panels, as a person's does.

        Headless Chromium leaves MapLibre's drag running when the button comes up over a side panel
        (a visible Chrome ends it), so the end point is kept inside the strip.
        """
        box = self.map.bounding_box()
        x, y = start or (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        left = (self.left_panel.bounding_box() or {"x": box["x"], "width": 0})
        right = (self.right_panel.bounding_box() or {"x": box["x"] + box["width"]})
        low, high = left["x"] + left["width"] + 12, right["x"] - 12
        end_x = min(max(x + dx, low), high)
        end_y = min(max(y + dy, box["y"] + 12), box["y"] + box["height"] - 12)
        self.page.mouse.move(x, y)
        self.page.mouse.down()
        self.page.mouse.move(end_x, end_y, steps=12)
        self.page.mouse.up()
        self.wait_still()

    def city_box(self, root: str = "#map") -> dict:
        return self.page.locator(root).evaluate(CITY_BOX)

    def raster_opacities(self, root: str = "#map") -> list[float]:
        return self.page.locator(root).evaluate(RASTER_OPACITY)

    def expect_no_visible_data(self, root: str = "#map") -> None:
        """At 0% the data layers are hidden or fully transparent: nothing of them is drawn."""
        self.page.wait_for_function(
            f"(root) => ({RASTER_OPACITY})(document.querySelector(root)).every((o) => o === 0)", arg=root, timeout=5_000
        )

    def expect_raster_opacities(self, expected: list[float], root: str = "#map") -> None:
        """Wait (up to 5 s) for the raster layers to reach these opacities: React applies a bar change on its next render."""
        wait_for_opacities(self.page, root, expected)

    # ---- left panel: a strip of tool tabs (Layers, Live GIS, Reference, Composite) opens it at that tool
    def tool(self, name: str) -> Locator:
        return self.page.locator(".tooltab", has_text=name)

    def open_tool(self, name: str) -> None:
        if self.tool(name).get_attribute("aria-pressed") != "true":
            self.tool(name).click()
        expect(self.left_panel).to_have_attribute("data-collapsed", "false")

    def layer(self, name: str) -> Locator:
        return self.left_panel.locator(".layer", has_text=name)

    def section(self, name: str) -> Locator:
        """A left-panel section's header button (Layers, Display, Reference, Basemap, Composite)."""
        return self.left_panel.locator(".foldhead", has_text=name)

    def open_section(self, name: str) -> None:
        head = self.section(name)
        if head.get_attribute("aria-expanded") != "true":
            head.click()

    def basemap(self, key: str) -> Locator:
        """A basemap button, with its section opened first: the section starts folded."""
        self.open_section("Basemap")
        return self.page.locator(f'[data-basemap="{key}"]')

    def switch(self, label: str) -> Locator:
        return self.page.get_by_role("switch", name=label)

    def set_overlay(self, percent: int) -> None:
        self.overlay.evaluate(SET_RANGE, percent)

    # ---- side panels
    def toggle_left(self) -> None:
        """Clicking the open tool's tab folds the panel; clicking it again opens it."""
        pressed = self.page.locator('.tooltab[aria-pressed="true"]')
        (pressed if pressed.count() else self.tool("Layers")).click()

    def toggle_right(self) -> None:
        self.right_panel.locator(".railhead > .railtoggle").first.click()

    # ---- right panel: Overview, Charts and Model fit tabs
    def inspector(self, name: str) -> None:
        self.right_panel.locator(f'.insptabs [data-tab="{name}"]').click()

    def draw_tool(self, name: str) -> Locator:
        return self.right_panel.locator(".drawtools button", has_text=name)

    # ---- selection
    def select_barangay(self, name: str) -> None:
        # The barangay picker is on the Overview tab of the analytics panel.
        if not self.page.locator(".picker-trigger").first.is_visible():
            self.inspector("overview")
        self.page.locator(".picker-trigger").first.click()
        self.page.get_by_role("searchbox", name="Filter Barangay").fill(name)
        self.page.get_by_role("listbox", name="Barangay").get_by_role("option", name=name, exact=True).click()

    # ---- added for the feature suite
    def strip_point(self, fx: float = 0.5, fy: float = 0.5) -> tuple[float, float]:
        """A point on the map strip between the two panels, as fractions of that strip."""
        box = self.map.bounding_box()
        left = self.left_panel.bounding_box() or {"x": box["x"], "width": 0}
        right = self.right_panel.bounding_box() or {"x": box["x"] + box["width"]}
        x0, x1 = left["x"] + left["width"], right["x"]
        return x0 + (x1 - x0) * fx, box["y"] + box["height"] * fy

    def open_fold(self, name: str) -> None:
        """Open a section of the analytics panel (Selection, Statistics, a chart) if it is folded."""
        head = self.right_panel.locator(".foldhead", has_text=name).first
        if head.get_attribute("aria-expanded") != "true":
            head.click()

    def scope_label(self) -> Locator:
        """What the statistics are about: "Study area", a barangay, "Drawn box", "Parcel", "Cell"."""
        return self.page.locator("#rs-statistics .foldhead em").first

    def map_zoom(self) -> float:
        return float(self.map.get_attribute("data-zoom") or 0)
