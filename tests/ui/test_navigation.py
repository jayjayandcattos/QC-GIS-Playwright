"""Every view opens, and the pages link to each other."""

import re

import pytest
from playwright.sync_api import expect

from pages.about import AboutPage

from pages.console import VIEWS


@pytest.mark.parametrize("view", list(VIEWS))
def test_each_view_opens_from_the_dock(console, view):
    console.open()
    console.go_to_view(view)
    expect(console.view(view)).to_be_visible()


def test_view_is_kept_in_the_address(console):
    console.open("tab=barangays")
    expect(console.tab("Barangays")).to_have_attribute("aria-selected", "true")


def test_brand_goes_home_and_the_account_menu_reaches_administration(console):
    """The brand opens the homepage; an admin's account menu opens Administration (/admin)."""
    console.open()
    console.page.locator(".topbar-brand").click()
    expect(console.page).to_have_url(re.compile(r"/$"))
    console.page.go_back()
    console.page.locator(".acctbtn").click()
    console.page.locator('.acctmenu-item[href="/admin"]').click()
    expect(console.page).to_have_url(re.compile(r"/admin$"))


@pytest.mark.parametrize("view", ["Compare", "Insights", "Barangays", "Method"])
def test_homepage_links_open_each_view(page, api, view):
    about = AboutPage(page).open()
    about.view_link(view).click()
    expect(page.get_by_role("tab", name=view)).to_have_attribute("aria-selected", "true")


def test_about_page_works_with_no_internet(page, api, offline):
    about = AboutPage(page).open()
    expect(about.hero_image).to_have_count(1)
    assert about.hero_image.evaluate("img => img.complete && img.naturalWidth > 0")
