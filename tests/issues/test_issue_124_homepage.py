"""#124: the about page becomes the homepage (/), public, with the study and links into the console."""

import re

from playwright.sync_api import expect


def test_homepage_is_the_index(anon_page):
    anon_page.goto("/")
    expect(anon_page).to_have_url(re.compile(r"/$"))
    expect(anon_page.get_by_role("heading", level=1)).to_be_visible()


def test_homepage_links_into_the_console(anon_page):
    anon_page.goto("/")
    links = anon_page.locator('a[href^="/console"]')
    assert links.count() >= 3


def test_homepage_map_link_asks_strangers_to_sign_in(anon_page):
    anon_page.goto("/")
    anon_page.locator('a[href="/console"]').first.click()
    expect(anon_page).to_have_url(re.compile(r"signin=1"))
    expect(anon_page.locator('input[autocomplete="username"]').first).to_be_visible()


def test_old_about_address_does_not_break(anon_page):
    response = anon_page.goto("/about")
    assert response.status < 500
