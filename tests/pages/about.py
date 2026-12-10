"""The presentation page (``/``), the landing page."""

import re

from playwright.sync_api import Page, expect


class AboutPage:
    def __init__(self, page: Page):
        self.page = page
        self.title = page.get_by_role("heading", level=1)
        self.hero_image = page.locator(".about-shot img:visible")

    def open(self) -> "AboutPage":
        self.page.goto("/")
        expect(self.title).to_be_visible()
        return self

    def view_link(self, view: str):
        """The first link on the homepage that opens this view in the console."""
        key = {"Insights": "relationship"}.get(view, view.lower())
        return self.page.locator(f'a[href="/console?tab={key}"]').first
