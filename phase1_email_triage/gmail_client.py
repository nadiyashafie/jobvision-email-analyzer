import subprocess
import time
import requests

from pathlib import Path
from urllib.parse import quote, urlparse
from playwright.sync_api import sync_playwright

try:
    from phase1_email_triage.job_extractor import (
        is_from_jobvision,
        is_job_application_related
    )
except ModuleNotFoundError as e:
    if e.name not in {
        "phase1_email_triage",
        "phase1_email_triage.job_extractor",
    }:
        raise

    from job_extractor import (
        is_from_jobvision,
        is_job_application_related
    )

from path_helpers import CHROME_PATH, CHROME_PROFILE_DIR

PROFILE_DIR = Path(CHROME_PROFILE_DIR)
PROFILE_DIR.mkdir(parents=True, exist_ok=True)

SEARCH_QUERY = "from:(job@mail.jobvision.io OR job@mail2.jobvision.ir)"
SEARCH_URL = f"https://mail.google.com/mail/u/0/#search/{quote(SEARCH_QUERY)}"
DEBUG_URL = "http://127.0.0.1:9222"

SIGNIN_URL = "https://accounts.google.com/signin/v2/identifier?service=mail&continue=https://mail.google.com/mail/"

def connect_to_gmail():

    # بررسی فعال بودن Chrome
    try:
        requests.get(f"{DEBUG_URL}/json/version", timeout=2)
    except requests.RequestException:

        subprocess.Popen([
            CHROME_PATH,
            "--remote-debugging-port=9222",
            f"--user-data-dir={PROFILE_DIR}",
            "--no-first-run"
        ])

        for _ in range(30):
            try:
                requests.get(f"{DEBUG_URL}/json/version", timeout=1)
                break
            except requests.RequestException:
                time.sleep(1)
        else:
            raise RuntimeError("Chrome debugging port is not available.")

    playwright = sync_playwright().start()
    browser = playwright.chromium.connect_over_cdp(DEBUG_URL)

    context = browser.contexts[0]

    page = next(
        (p for p in context.pages if urlparse(p.url).netloc == "mail.google.com"),
        None
    )

    if page is None:
        page = context.new_page()

    return playwright, browser, page

def go_to_search(page):

    page.goto(
        SIGNIN_URL,
        wait_until="domcontentloaded",
        timeout=60000
    )

    needs_login = urlparse(page.url).netloc == "accounts.google.com"

    if needs_login:

        page.wait_for_url(
            lambda url: urlparse(url).netloc == "mail.google.com",
            timeout=300000
        )

    page.goto(
        SEARCH_URL,
        wait_until="domcontentloaded",
        timeout=60000
    )

    page.locator("tr.zA:visible").first.wait_for(
        state="visible",
        timeout=60000
    )

    return needs_login

def get_email_body(page, row):
    row.click()
    page.wait_for_timeout(2000)
    message = page.locator("div.a3s").last
    message.wait_for(state="visible", timeout=15000)
    return message.inner_html()


def collect_email_metadata(page):
    """از همه‌ی صفحه‌های نتایج، فقط متادیتای ایمیل‌های مرتبط رو جمع می‌کنه."""
    emails = []
    seen = set()
    page_number = 1

    while True:
        rows = page.locator("tr.zA:visible")

        for i in range(rows.count()):
            row = rows.nth(i)

            sender_element = row.locator("span[email]").first
            subject_element = row.locator("span.bog").first
            date_element = row.locator("td.xW span").first

            if sender_element.count() == 0 or subject_element.count() == 0:
                continue

            sender = sender_element.get_attribute("email") or ""
            subject = subject_element.inner_text().strip()
            date = (
                date_element.get_attribute("title")
                if date_element.count() > 0 else ""
            )

            if not (is_from_jobvision(sender) and is_job_application_related(subject)):
                continue

            key = (subject, date)
            if key in seen:
                continue

            seen.add(key)

            emails.append({
                "sender": sender,
                "subject": subject,
                "date": date,
                "page_number": page_number,
            })

        next_button = page.locator('div[aria-label="Next results"]').first

        if next_button.count() == 0 or next_button.get_attribute("aria-disabled") == "true":
            break

        first_text = rows.first.inner_text()
        next_button.click()

        page.wait_for_function(
            "old => { const r = document.querySelector('tr.zA'); return r && r.innerText !== old; }",
            arg=first_text,
            timeout=15000
        )
        page.wait_for_timeout(1500)

        page_number += 1

    return emails


def open_single_email(page, email):
    """جست‌وجو رو دوباره باز می‌کنه و ردیفی رو برمی‌گردونه که تاریخش با ایمیل یکی باشه."""
    page.goto(SEARCH_URL, wait_until="domcontentloaded", timeout=60000)
    page.locator("tr.zA:visible").first.wait_for(state="visible", timeout=15000)
    page.wait_for_timeout(1000)

    # رفتن به صفحه‌ی مربوط به ایمیل
    for _ in range(email["page_number"] - 1):
        next_button = page.locator('div[aria-label="Next results"]').first
        first_text = page.locator("tr.zA:visible").first.inner_text()
        next_button.click()
        page.wait_for_function(
            "old => { const r = document.querySelector('tr.zA'); return r && r.innerText !== old; }",
            arg=first_text,
            timeout=15000
        )
        page.wait_for_timeout(1500)

    rows = page.locator("tr.zA:visible")

    for i in range(rows.count()):
        row = rows.nth(i)
        subject = row.locator("span.bog").first.inner_text()
        date = row.locator("td.xW span").first.get_attribute("title")

        if subject == email["subject"] and date == email["date"]:
            return row

    raise Exception("ردیف ایمیل پیدا نشد.")