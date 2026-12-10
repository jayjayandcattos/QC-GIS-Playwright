"""Security: nothing is readable or writable without an account (issue #96 on the GIS repo).

Every request here is sent with no session cookie, as a stranger on the LGU network would.
"""

import re

import pytest

READS = [
    "/api/safenet",
    "/api/osm",
    "/api/osm/roads",
    "/api/barangays",
    "/api/historical",
    "/api/facilities",
    "/api/uploads",
    "/api/audit",
    "/api/admin/users",
    "/api/admin/overview",
    "/api/admin/activity",
    "/api/facilities/deletions",
]

WRITES = [
    ("POST", "/api/facilities"),
    ("PATCH", "/api/facilities/1"),
    ("POST", "/api/facilities/deletions/restore"),
    ("PUT", "/api/barangays"),
    ("DELETE", "/api/barangays"),
    ("POST", "/api/uploads"),
    ("POST", "/api/uploads/1/commit"),
    ("DELETE", "/api/uploads/1"),
    ("PATCH", "/api/admin/users/1"),
    ("DELETE", "/api/admin/users/1"),
    ("DELETE", "/api/admin/users/1/sessions"),
    ("POST", "/api/auth/password"),
]

RAW_FILES = ["/data/safenet.json", "/data/osm.json", "/data/osm/roads.gsv.gz", "/tiles/12/3420/1903.png"]

PAGES = ["/console", "/console?tab=compare", "/admin", "/upload", "/account/password"]


@pytest.mark.parametrize("path", READS)
def test_reads_need_an_account(anon, path):
    """Signed out, every data read answers 401 and no data."""
    response = anon.get(path)
    assert response.status == 401, (path, response.status)
    assert "features" not in response.text() and "grid" not in response.text()


@pytest.mark.parametrize("method,path", WRITES)
def test_writes_need_an_account(anon, method, path):
    """Signed out, every change (add, edit, delete, restore, accounts) is refused before it runs."""
    # A well-formed body, so a refusal is about the missing account and not about the input.
    body = {"current": "not-it-1", "next": "not-it-either-2"} if path == "/api/auth/password" else {"name": "probe"}
    response = anon.fetch(path, method=method, data=body)
    assert response.status in (401, 403), (method, path, response.status)


@pytest.mark.parametrize("path", RAW_FILES)
def test_raw_data_files_are_not_served(anon, path):
    """The data files behind the API are not downloadable directly (proxy.ts answers 404)."""
    assert anon.get(path).status == 404


@pytest.mark.parametrize("path", PAGES)
def test_pages_send_strangers_to_sign_in(anon, path):
    """A signed-out visit is redirected to the sign-in screen, remembering where it was going."""
    response = anon.get(path)
    assert response.status in (302, 303, 307, 308), response.status
    location = response.headers["location"]
    assert "signin" in location, location
    assert "next=" in location


def test_session_endpoint_names_nobody_when_signed_out(anon):
    body = anon.get("/api/auth/session").json()
    assert not body.get("user"), body


def test_data_answers_are_not_cached_by_shared_caches(member):
    """Signed-in data is marked private, so a proxy cannot hand it to someone signed out."""
    cache = member.get("/api/safenet").headers.get("cache-control", "")
    assert re.search(r"\b(private|no-store)\b", cache), cache
