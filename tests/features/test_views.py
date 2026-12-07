"""The other views: the Barangays table, Compare, Planner and Insights, and their downloads."""

import re

from playwright.sync_api import expect


def test_barangays_table_lists_all_142(console):
    console.open("tab=barangays")
    expect(console.page.locator("#tb-count")).to_have_text(re.compile(r"^142 of 142 shown"))


def test_barangays_search_narrows_the_table(console):
    console.open("tab=barangays")
    console.page.locator("#tb-search").fill("Batasan")
    expect(console.page.locator("#tb-count")).to_have_text(re.compile(r"^[1-9] of 142 shown"))


def test_barangays_search_with_no_match_says_so(console):
    console.open("tab=barangays")
    console.page.locator("#tb-search").fill("zzzz-no-such-place")
    expect(console.page.locator("#tb-none")).to_be_visible()


def test_clicking_a_row_selects_that_barangay(console):
    console.open("tab=barangays")
    console.page.locator("#tb-body tr").first.click()
    expect(console.page.locator("#tb-selrow")).to_be_visible()


def test_planner_shows_its_figures(console):
    console.open("tab=planner")
    view = console.view("Planner")
    expect(view).to_be_visible()
    expect(view.locator(".stat").first).to_be_visible()


def test_insights_shows_the_relationship(console):
    console.open("tab=relationship")
    expect(console.view("Insights")).to_contain_text(re.compile(r"NDVI|greenness|greenery", re.I))


def test_compare_has_two_maps_with_their_own_layers(console):
    console.open("tab=compare")
    for side in ("A", "B"):
        expect(console.page.locator(f"#cmp{side}[data-ready]")).to_be_attached(timeout=60_000)
    expect(console.page.locator("#cmp-op-a")).to_be_visible()
    expect(console.page.locator("#cmp-op-b")).to_be_visible()
