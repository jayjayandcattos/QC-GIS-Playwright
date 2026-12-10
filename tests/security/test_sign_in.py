"""Security: the sign-in itself. No sign-up, no user enumeration, no open redirect, a safe cookie.

Failed sign-ins count toward the lockout (5 per username or address in 15 minutes, cleared by a
good sign-in from that address). The whole suite makes at most three, all for made-up usernames,
and each test that makes one signs in properly afterwards (``restore_sign_in``) so the count is
back at zero: a run must never lock the people using this machine out.
"""

import secrets
from urllib.parse import parse_qs, urljoin, urlparse

import pytest
from playwright.sync_api import expect

EVIL_NEXT = ["//evil.example", "https://evil.example/", "/\\evil.example", "javascript:alert(1)", "/%2F%2Fevil.example"]


def test_unknown_user_and_wrong_password_get_the_same_answer(anon, restore_sign_in):
    """The error never says whether the username exists (two made-up users, two wrong passwords)."""
    answers = []
    for _ in range(2):
        response = anon.post("/api/auth/login", data={"username": f"qa_nobody_{secrets.token_hex(4)}", "password": secrets.token_hex(8)})
        answers.append((response.status, response.json().get("error")))
    assert answers[0] == answers[1]
    assert answers[0][0] == 401
    assert "username or password" in answers[0][1].lower()


def test_login_rejects_an_empty_body(anon):
    """Missing fields are refused as a bad request (400), not a crash, and do not count as a guess."""
    for data in ({}, {"username": "", "password": ""}, {"username": 5, "password": ["x"]}):
        response = anon.post("/api/auth/login", data=data)
        assert response.status == 400, response.status


@pytest.mark.parametrize("target", EVIL_NEXT)
def test_sign_in_never_redirects_off_the_site(anon, target):
    """?next= is only followed to a path on this site, never to another host or a script URL."""
    response = anon.get("/signin", params={"next": target})
    location = response.headers.get("location", "")
    query = parse_qs(urlparse(location).query)
    kept = (query.get("next") or ["/console"])[0]
    # Where a browser would really land: still this site, whatever encoding tricks the value holds.
    landing = urlparse(urljoin("http://localhost:3000/", kept))
    assert landing.scheme == "http" and landing.hostname == "localhost", kept
    assert kept.startswith("/") and not kept.startswith("//"), kept


def test_there_is_no_sign_up(anon_page):
    """The sign-in screen only signs in: accounts come from the LGU administrator."""
    anon_page.goto("/?signin=1&next=/console")
    form = anon_page.locator("form").filter(has=anon_page.locator('input[autocomplete="current-password"]'))
    expect(form).to_be_visible()
    expect(anon_page.get_by_role("link", name="Sign up")).to_have_count(0)
    expect(anon_page.get_by_role("button", name="Sign up")).to_have_count(0)
    expect(anon_page.get_by_text("Create account", exact=False)).to_have_count(0)


def test_password_field_is_masked(anon_page):
    anon_page.goto("/?signin=1&next=/console")
    expect(anon_page.locator('input[autocomplete="current-password"]').first).to_have_attribute("type", "password")


def test_session_cookie_is_http_only_and_same_site(signed_in):
    """Scripts on the page cannot read the session, and other sites cannot send it."""
    cookies = [c for c in signed_in["cookies"] if "session" in c["name"]]
    assert cookies, [c["name"] for c in signed_in["cookies"]]
    for cookie in cookies:
        assert cookie["httpOnly"], cookie["name"]
        assert cookie["sameSite"] in ("Lax", "Strict"), cookie["sameSite"]


def test_page_scripts_cannot_see_the_session(console):
    console.open()
    assert "session" not in console.page.evaluate("document.cookie")


def test_signing_out_ends_the_session_on_the_server(playwright, pytestconfig, credentials):
    """After sign-out the old cookie is dead: replaying it gets 401, not data."""
    client = playwright.request.new_context(base_url=pytestconfig.getoption("base_url"))
    user, password = credentials
    # The call stays outside the assert, so a failure never prints the password.
    login = client.post("/api/auth/login", data={"username": user, "password": password})
    assert login.ok, login.status
    cookie = next(c for c in client.storage_state()["cookies"] if "session" in c["name"])
    assert client.get("/api/safenet").status == 200
    assert client.post("/api/auth/logout").ok
    client.dispose()
    replay = playwright.request.new_context(base_url=pytestconfig.getoption("base_url"), extra_http_headers={"cookie": f"{cookie['name']}={cookie['value']}"})
    assert replay.get("/api/safenet").status == 401
    replay.dispose()


def test_a_forged_session_cookie_is_refused(playwright, pytestconfig):
    client = playwright.request.new_context(base_url=pytestconfig.getoption("base_url"), extra_http_headers={"cookie": f"qc_gis_session={secrets.token_urlsafe(32)}"})
    assert client.get("/api/safenet").status == 401
    client.dispose()
