"""The admin area (/admin): its tabs open and show the accounts and activity. Nothing is changed."""

import re

import pytest
from playwright.sync_api import expect

TABS = ["Overview", "Accounts", "Places", "Activity log", "Data"]


@pytest.fixture
def admin(page, page_errors):
    page.goto("/admin")
    expect(page.get_by_role("tab", name="Overview")).to_be_visible()
    yield page
    assert page_errors == []


@pytest.mark.parametrize("tab", TABS)
def test_each_admin_tab_opens(admin, tab):
    # The top tabs come first; Places has tabs of its own with the same names further down.
    top = admin.get_by_role("tab", name=tab, exact=True).first
    top.click()
    expect(top).to_have_attribute("aria-selected", "true")
    expect(admin.locator("body")).not_to_contain_text("Could not load")


def test_overview_counts_accounts_and_sign_ins(admin):
    expect(admin.locator("main")).to_contain_text(re.compile(r"Signed in now", re.I))
    expect(admin.locator("main")).to_contain_text(re.compile(r"Failed sign-ins", re.I))


def test_accounts_lists_the_signed_in_admin(admin, member):
    me = member.get("/api/auth/session").json()["user"]["username"]
    admin.get_by_role("tab", name="Accounts").click()
    expect(admin.locator("main")).to_contain_text(me)


def test_activity_log_shows_sign_ins(admin):
    admin.get_by_role("tab", name="Activity log").click()
    expect(admin.locator("main")).to_contain_text(re.compile(r"Signed in|signed in"))


def test_admin_api_is_for_admins(member):
    """The suite's account is an admin, so the admin API answers; strangers get 401 (security tests)."""
    for path in ("/api/admin/users", "/api/admin/overview", "/api/admin/activity"):
        assert member.get(path).status == 200, path
