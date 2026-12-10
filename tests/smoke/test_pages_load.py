"""Smoke: every page and every data endpoint comes up at all. Run first: if these fail, nothing else means much."""

import re

import pytest
from playwright.sync_api import expect

from pages.console import VIEWS

SIGNED_IN_PAGES = ["/console", "/admin", "/upload", "/account/password"]


def test_homepage_is_public_and_shows_the_study(anon_page):
    """The homepage opens with no account and shows its title and a way into the map."""
    response = anon_page.goto("/")
    assert response.status == 200
    expect(anon_page.get_by_role("heading", level=1)).to_be_visible()
    expect(anon_page.locator('a[href="/console"]').first).to_be_visible()


@pytest.mark.parametrize("path", SIGNED_IN_PAGES)
def test_signed_in_pages_open(page, page_errors, path):
    """Each page an admin can reach opens without a server error or a script error."""
    response = page.goto(path)
    assert response.status < 400, response.status
    expect(page.locator("body")).not_to_contain_text("Application error")
    assert page_errors == []


def test_console_paints_the_map(console):
    """The console opens and the map draws its data layer."""
    console.open()
    expect(console.map).to_have_attribute("data-layers", re.compile(r"\bdata-top\b"))


@pytest.mark.parametrize("view", list(VIEWS))
def test_every_view_renders_without_errors(console, view):
    """Each view in the dock shows its section and no "Could not load" message."""
    console.open()
    console.go_to_view(view)
    expect(console.view(view)).to_be_visible()
    expect(console.view(view)).not_to_contain_text("Could not load")


@pytest.mark.parametrize("path", ["/api/safenet", "/api/osm", "/api/barangays", "/api/auth/session"])
def test_data_endpoints_answer_when_signed_in(member, path):
    """The live API (database) answers the reads the console makes."""
    response = member.get(path)
    assert response.status == 200, (path, response.status)
    assert response.headers["content-type"].startswith("application/json")


def test_session_reports_the_signed_in_admin(member):
    """/api/auth/session names the signed-in user and their role."""
    body = member.get("/api/auth/session").json()
    assert body.get("user"), body
    assert body["user"]["role"] == "admin"
