import os
import time
from datetime import datetime
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, expect

load_dotenv()

HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"
CONFIRM_SUBMIT = os.getenv("CONFIRM_SUBMIT", "false").lower() == "true"

# Address/Contact
def env(name, required=True, default=None):
    v = os.getenv(name, default)
    if required and (v is None or v.strip() == ""):
        raise SystemExit(f"Missing required env: {name}")
    return v

USPS = {
    "name": env("USPS_NAME"),
    "email": env("USPS_EMAIL"),
    "phone": env("USPS_PHONE"),
    "addr1": env("USPS_ADDRESS1"),
    "addr2": os.getenv("USPS_ADDRESS2", ""),
    "city": env("USPS_CITY"),
    "state": env("USPS_STATE"),
    "zip": env("USPS_ZIP"),
    "pickup_date": env("USPS_PICKUP_DATE"),
    "location": env("USPS_PACKAGE_LOCATION"),
    "count": env("USPS_PACKAGE_COUNT"),
    "weight": env("USPS_TOTAL_WEIGHT_LB"),
}

URL = "https://tools.usps.com/schedule-pickup-steps.htm"


def fill_address_form(page):
    # The USPS form fields usually have accessible labels. Prefer get_by_label.
    page.get_by_label("Street Address").fill(USPS["addr1"])
    if USPS["addr2"]:
        page.get_by_label("Apt/Suite").fill(USPS["addr2"])
    page.get_by_label("City").fill(USPS["city"])
    page.get_by_label("State").select_option(label=USPS["state"])
    page.get_by_label("ZIP Code").fill(USPS["zip"])
    page.get_by_role("button", name="Check Availability").click()


def proceed_if_available(page):
    try:
        expect(page.get_by_text("Pickup is available", exact=False)).to_be_visible(timeout=8000)
    except Exception:
        if not page.get_by_role("heading", name="Schedule a Pickup").is_visible():
            raise
    page.get_by_role("button", name="Continue").click()


def fill_contact_and_packages(page):
    page.get_by_label("First and Last Name").fill(USPS["name"])
    page.get_by_label("Email").fill(USPS["email"])
    page.get_by_label("Phone").fill(USPS["phone"])

    try:
        page.get_by_label("Where should we pick up your package?").select_option(label=USPS["location"])
    except Exception:
        page.get_by_role("radio", name=USPS["location"]).check()

    page.get_by_label("How many packages").fill(USPS["count"])
    page.get_by_label("Total weight").fill(USPS["weight"])

    try:
        page.get_by_label("Pickup Date").fill(USPS["pickup_date"])
    except Exception:
        page.get_by_role("button", name="Open calendar").click()
        page.keyboard.type(USPS["pickup_date"])
        page.keyboard.press("Enter")


def review_and_submit(page):
    page.get_by_role("button", name="Review").click()
    if CONFIRM_SUBMIT:
        page.get_by_role("button", name="Schedule Pickup").click()
    else:
        print("CONFIRM_SUBMIT is false — stopping before final submit.")


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS)
        context = browser.new_context()
        page = context.new_page()
        page.goto(URL, wait_until="domcontentloaded")

        fill_address_form(page)
        proceed_if_available(page)
        fill_contact_and_packages(page)
        review_and_submit(page)

        if not HEADLESS:
            print("Keeping browser open for 5s to review…")
            time.sleep(5)

        context.close()
        browser.close()