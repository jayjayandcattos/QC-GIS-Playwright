"""Shared fixtures for the GreenSpace-LST console suite.

The console (the Next.js app in the GIS repo) must be running; point the suite at it with
``--base-url`` (default in pyproject.toml: http://127.0.0.1:3000).

Data: the console's database is still experimental, so by default every ``/api`` read is answered
from the data files the app repo ships (``public/data``), which are byte-for-byte what the API
serves. Set ``QC_API=live`` to let requests reach the real API and database instead.
"""

import json
import os
from pathlib import Path

import pytest
from playwright.sync_api import BrowserContext, Page, Route

# The results table printed after each run (tests/summary.py); pytest finds hooks by name here.
from summary import SECRETS, pytest_collection_modifyitems, pytest_runtest_makereport, pytest_terminal_summary  # noqa: F401

# The app repo's data files, next to this repo by default.
DATA_DIR = Path(os.environ.get("QC_DATA_DIR", Path(__file__).resolve().parents[2] / "! QC - GIS" / "GIS" / "public" / "data"))
LIVE = os.environ.get("QC_API", "mock") == "live"

# The only hosts the console reaches outside its own server: the map background tiles.
TILE_HOSTS = ("arcgisonline.com", "openstreetmap.org")


def _credentials() -> tuple[str, str]:
    """QC_USERNAME / QC_PASSWORD, else the ADMIN_* pair in the GIS repo's .env (the last one wins)."""
    env = {}
    dotenv = DATA_DIR.parents[1] / ".env"
    if dotenv.exists():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and not line.lstrip().startswith("#"):
                env[key.strip()] = value.strip()
    user = os.environ.get("QC_USERNAME") or env.get("ADMIN_USERNAME")
    password = os.environ.get("QC_PASSWORD") or env.get("ADMIN_PASSWORD")
    if not (user and password):
        pytest.skip("no sign-in: set QC_USERNAME and QC_PASSWORD (or ADMIN_* in the GIS .env)")
    SECRETS.add(password)
    return user, password


@pytest.fixture(scope="session")
def signed_in(playwright, pytestconfig):
    """Sign in once through the real API (needs the database and `npm run db:admin`); the session
    cookie is reused by every test. Not a UI sign-in, so a wrong password can't lock the account out."""
    user, password = _credentials()
    api = playwright.request.new_context(base_url=pytestconfig.getoption("base_url"))
    response = api.post("/api/auth/login", data={"username": user, "password": password})
    assert response.ok, f"sign-in failed ({response.status}): {response.text()[:200]}; is the database up and db:admin run?"
    state = api.storage_state()
    yield state
    # Sign the suite's session out at the end, so no test session is left in the database.
    api.post("/api/auth/logout")
    api.dispose()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args, signed_in):
    # Reduced motion: tests never wait on transitions (the app turns animations off for it).
    return {**browser_context_args, "viewport": {"width": 1440, "height": 900}, "reduced_motion": "reduce", "storage_state": signed_in}


def _serve(route: Route, path: Path, content_type: str) -> None:
    route.fulfill(status=200, content_type=content_type, body=path.read_bytes())


def _mock_api(route: Route) -> None:
    """Answer /api reads from the app's data files; writes are refused so no test changes data."""
    request = route.request
    url = request.url.split("?")[0]
    if request.method != "GET":
        route.fulfill(status=503, json={"error": "writes are disabled in mock mode", "hint": "run with QC_API=live"})
    elif url.endswith("/api/safenet"):
        _serve(route, DATA_DIR / "safenet.json", "application/json")
    elif url.endswith("/api/osm"):
        _serve(route, DATA_DIR / "osm.json", "application/json")
    elif "/api/osm/" in url and "format=geojson" in request.url:
        # shortcut: the maps fetch each OSM layer as GeoJSON, and mock mode serves it empty (the map
        # draws no roads or water). Convert the .gsv.gz files here if a test needs the shapes.
        route.fulfill(json={"type": "FeatureCollection", "features": []})
    elif "/api/osm/" in url:
        # The API sends each layer gzipped without saying so; the .gsv.gz file is exactly that.
        layer = DATA_DIR / "osm" / (url.rsplit("/", 1)[1] + ".gsv.gz")
        if layer.exists():
            _serve(route, layer, "application/octet-stream")
        else:
            route.fulfill(status=404, json={"error": "unknown layer"})
    elif url.endswith("/api/facilities"):
        route.fulfill(json={"type": "FeatureCollection", "features": []})
    elif url.endswith("/api/uploads"):
        route.fulfill(json={"uploads": []})
    else:
        route.continue_()


@pytest.fixture
def api(context: BrowserContext) -> str:
    """Route the console's API to the shipped data files (default) or leave it live."""
    if not LIVE:
        if not (DATA_DIR / "safenet.json").exists():
            pytest.skip(f"no data files at {DATA_DIR}; set QC_DATA_DIR or run with QC_API=live")
        context.route("**/api/**", _mock_api)
    return "live" if LIVE else "mock"


@pytest.fixture
def page_errors(page: Page) -> list[str]:
    """Uncaught page errors; every test that uses ``console`` fails if one happens."""
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    return errors


@pytest.fixture
def offline(context: BrowserContext):
    """Simulate a laptop with no internet: tile servers unreachable, navigator.onLine false.

    context.set_offline() would also cut the console's own server (localhost), so the outside
    world is blocked by host instead. Call ``reconnect()`` on the result to bring it back.
    """

    def outside(url: str) -> bool:
        return any(host in url for host in TILE_HOSTS)

    def block(route: Route) -> None:
        route.abort("internetdisconnected")

    context.route(outside, block)
    context.add_init_script("Object.defineProperty(Navigator.prototype, 'onLine', { configurable: true, get: () => window.__online ?? false });")

    class Switch:
        def reconnect(self, page: Page) -> None:
            context.unroute(outside, block)
            page.evaluate("window.__online = true; window.dispatchEvent(new Event('online'))")

    return Switch()


@pytest.fixture
def console(page: Page, api: str, page_errors: list[str]):
    """The console, opened and painted, as a page object. Fails the test on any page error."""
    from pages.console import ConsolePage

    yield ConsolePage(page)
    assert page_errors == [], f"page errors: {json.dumps(page_errors, indent=1)}"


# ---- signed out, for the smoke and security tests

@pytest.fixture
def anon(playwright, pytestconfig):
    """An HTTP client with no session cookie and no redirects followed: what a stranger's browser sends."""
    client = playwright.request.new_context(base_url=pytestconfig.getoption("base_url"), max_redirects=0)
    yield client
    client.dispose()


@pytest.fixture
def member(playwright, pytestconfig, signed_in):
    """An HTTP client with the suite's signed-in session (an admin)."""
    client = playwright.request.new_context(base_url=pytestconfig.getoption("base_url"), storage_state=signed_in)
    yield client
    client.dispose()


@pytest.fixture
def anon_page(browser, pytestconfig):
    """A browser tab with no session: the sign-in screen and the public homepage."""
    context = browser.new_context(base_url=pytestconfig.getoption("base_url"), viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    page = context.new_page()
    yield page
    # A test may have signed in on this tab: sign it out so its session does not linger.
    page.request.post("/api/auth/logout")
    context.close()


@pytest.fixture
def restore_sign_in(playwright, pytestconfig):
    """After a test that fails a sign-in on purpose, sign in properly: that clears this address's
    failure count, so the suite never trips the lockout for whoever else uses this machine."""
    yield
    user, password = _credentials()
    client = playwright.request.new_context(base_url=pytestconfig.getoption("base_url"))
    response = client.post("/api/auth/login", data={"username": user, "password": password})
    status = response.status
    if response.ok:
        client.post("/api/auth/logout")
    client.dispose()
    assert status == 200, f"could not clear the failed sign-ins ({status})"


@pytest.fixture(scope="session")
def credentials() -> tuple[str, str]:
    """The suite's sign-in (QC_USERNAME / QC_PASSWORD or the GIS .env): only for tests of the sign-in form itself."""
    return _credentials()
