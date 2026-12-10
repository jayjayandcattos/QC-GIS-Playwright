"""#119: the selected barangay's border is easy to see (a dark casing under a bright line)."""

import re

from playwright.sync_api import expect


def test_selected_barangay_gets_a_cased_outline(console):
    console.open()
    console.select_barangay("Batasan Hills")
    expect(console.map).to_have_attribute("data-layers", re.compile(r"\bpick-ink\b.*\bpick-line\b"))


def test_clearing_the_selection_keeps_the_study_area(console):
    console.open()
    console.select_barangay("Batasan Hills")
    console.page.locator(".selbar").get_by_role("button", name="Clear").click()
    expect(console.scope_label()).to_have_text("Study area")
