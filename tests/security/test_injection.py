"""Security: text a person types or puts in the address is shown as text, never run as code (XSS)."""

import pytest
from playwright.sync_api import expect

PAYLOADS = [
    "<img src=x onerror=window.__xss=1>",
    "\"><svg onload=window.__xss=1>",
    "javascript:window.__xss=1",
    "'; window.__xss=1; '",
]


def _ran(page) -> bool:
    return bool(page.evaluate("window.__xss === 1"))


@pytest.mark.parametrize("payload", PAYLOADS)
def test_barangay_search_shows_markup_as_text(console, payload):
    console.open()
    dialogs = []
    console.page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    console.page.locator(".picker-trigger").first.click()
    console.page.get_by_role("searchbox", name="Filter Barangay").fill(payload)
    console.page.wait_for_timeout(300)
    assert not _ran(console.page) and dialogs == []


@pytest.mark.parametrize("payload", PAYLOADS)
def test_barangays_table_search_shows_markup_as_text(console, payload):
    console.open("tab=barangays")
    console.page.locator("#tb-search").fill(payload)
    console.page.wait_for_timeout(300)
    assert not _ran(console.page)
    expect(console.page.locator("#tb-none")).to_be_visible()


@pytest.mark.parametrize("query", [
    "select=<script>window.__xss=1</script>",
    "layer=<img src=x onerror=window.__xss=1>",
    "tab=\"><svg onload=window.__xss=1>",
    "year=1e400&layer=__proto__",
])
def test_address_parameters_cannot_inject_or_crash(page, api, page_errors, query):
    """Odd values in the address fall back to defaults; nothing runs and the page does not crash."""
    page.goto(f"/console?{query}")
    expect(page.locator("#map[data-ready]")).to_be_attached(timeout=60_000)
    assert not _ran(page)
    assert page_errors == []


def test_sign_in_form_shows_markup_as_text(anon_page, restore_sign_in):
    """A username full of markup is shown back as text, never run (one failed sign-in, made-up user)."""
    anon_page.goto("/?signin=1&next=/console")
    anon_page.locator('input[autocomplete="username"]').first.fill(PAYLOADS[0])
    anon_page.locator('input[autocomplete="current-password"]').first.fill("not-the-password")
    anon_page.locator(".signinsubmit").click()
    expect(anon_page.get_by_role("alert").or_(anon_page.locator(".loginerr, .upmsg.is-bad")).first).to_be_visible()
    assert not _ran(anon_page)
