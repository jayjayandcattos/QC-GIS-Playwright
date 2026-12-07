"""#98: collapsible side bars lagging. Done when: a panel answers a click on the next frames, not after a stall."""

import time

from playwright.sync_api import expect


def test_right_panel_folds_quickly(console):
    console.open()
    start = time.perf_counter()
    console.toggle_right()
    expect(console.right_panel).to_have_attribute("data-collapsed", "true", timeout=1_000)
    assert time.perf_counter() - start < 1.0


def test_left_panel_folds_quickly(console):
    console.open()
    start = time.perf_counter()
    console.toggle_left()
    expect(console.left_panel).to_have_attribute("data-collapsed", "true", timeout=1_000)
    assert time.perf_counter() - start < 1.0


def test_no_long_task_when_folding(console):
    """No main-thread task over 200 ms while both panels fold and open again."""
    console.open()
    console.page.evaluate("""() => { window.__long = []; new PerformanceObserver(l => l.getEntries().forEach(e => window.__long.push(e.duration))).observe({type: 'longtask'}); }""")
    for _ in range(2):
        console.toggle_left()
        console.toggle_right()
        console.page.wait_for_timeout(350)
    assert max(console.page.evaluate("window.__long") or [0]) < 200
