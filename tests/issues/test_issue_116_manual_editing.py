"""#116: manual editing of a selected barangay's data. Opened and cancelled only: nothing is saved."""

from playwright.sync_api import expect


def test_edit_form_opens_for_a_selected_barangay_and_cancels(console):
    console.open("tab=barangays")
    console.page.locator("#tb-body tr").first.click()
    console.page.locator("#tb-edit-open").click()
    form = console.page.locator("form[aria-label^='Edit ']")
    expect(form).to_be_visible()
    expect(form.get_by_role("button", name="Save Changes")).to_be_visible()
    form.get_by_role("button", name="Cancel").click()
    expect(form).to_have_count(0)
