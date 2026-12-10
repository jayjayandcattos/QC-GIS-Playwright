"""Security: response headers. Hardening the GIS repo does not do yet is marked xfail with what is
missing, so the report lists it as a KNOWN problem; once fixed, the test passes and the mark goes."""

import pytest

PAGES = ["/", "/console"]


@pytest.mark.xfail(reason="Known (GIS repo): no X-Frame-Options or CSP frame-ancestors, so the console can be framed (clickjacking). Add them in next.config.ts headers().", strict=True)
@pytest.mark.parametrize("path", PAGES)
def test_pages_cannot_be_framed_by_other_sites(member, path):
    headers = member.get(path).headers
    assert headers.get("x-frame-options", "").upper() in ("DENY", "SAMEORIGIN") or "frame-ancestors" in headers.get("content-security-policy", "")


@pytest.mark.xfail(reason="Known (GIS repo): no X-Content-Type-Options: nosniff.", strict=True)
@pytest.mark.parametrize("path", PAGES)
def test_browsers_do_not_guess_content_types(member, path):
    assert member.get(path).headers.get("x-content-type-options", "").lower() == "nosniff"


@pytest.mark.xfail(reason="Known (GIS repo): X-Powered-By: Next.js names the framework. Set poweredByHeader: false in next.config.ts.", strict=True)
def test_server_does_not_announce_its_framework(member):
    assert "x-powered-by" not in member.get("/").headers


def test_api_errors_do_not_leak_internals(anon):
    """A 401 body is a short message, not a stack trace or SQL."""
    text = anon.get("/api/safenet").text()
    for leak in ("at ", "Error:", "SELECT", "postgres", "node_modules"):
        assert leak not in text, text[:200]
