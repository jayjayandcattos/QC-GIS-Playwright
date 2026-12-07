"""#117 and #89: light mode is a complete theme, not a half-dark page."""

from playwright.sync_api import expect


def _luminance(page, selector):
    return page.locator(selector).first.evaluate("""(el) => {
      const m = getComputedStyle(el).backgroundColor.match(/\\d+(\\.\\d+)?/g).map(Number);
      return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255; }""")


def test_light_mode_panels_are_light(console):
    console.open()
    console.page.get_by_role("radio", name="Light").click()
    expect(console.page.locator("html")).to_have_attribute("data-theme", "light")
    assert _luminance(console.page, ".rail-left") > 0.8
    assert _luminance(console.page, ".rail-right") > 0.8


def test_dark_mode_panels_are_dark(console):
    console.open()
    console.page.get_by_role("radio", name="Dark").click()
    assert _luminance(console.page, ".rail-left") < 0.25
