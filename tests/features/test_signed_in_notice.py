"""After a successful sign-in, a short "Signed in as …" note shows, then goes away by itself."""

import re

from playwright.sync_api import expect


def _sign_in(page, credentials):
    user, password = credentials
    page.goto("/?signin=1&next=/console")
    page.locator('input[autocomplete="username"]').first.fill(user)
    page.locator('input[autocomplete="current-password"]').first.fill(password)
    page.locator(".signinsubmit").click()


def test_notice_names_the_person(anon_page, credentials):
    _sign_in(anon_page, credentials)
    toast = anon_page.locator(".toast[data-on]")
    expect(toast).to_be_visible()
    expect(toast).to_contain_text(re.compile(r"Signed in as \S+"))
    expect(anon_page.locator(".toast")).to_have_attribute("role", "status")


def test_notice_survives_the_trip_to_the_console(anon_page, credentials):
    _sign_in(anon_page, credentials)
    expect(anon_page).to_have_url(re.compile(r"/console"))
    expect(anon_page.locator(".toast[data-on]")).to_be_visible()


def test_notice_goes_away_on_its_own(anon_page, credentials):
    _sign_in(anon_page, credentials)
    expect(anon_page.locator(".toast[data-on]")).to_be_visible()
    expect(anon_page.locator(".toast[data-on]")).to_have_count(0, timeout=8_000)


def test_no_notice_without_a_sign_in(console):
    """Opening the console with a session already in place shows no notice."""
    console.open()
    expect(console.page.locator(".toast[data-on]")).to_have_count(0)
