import logging
import re

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from requests.exceptions import SSLError
from urllib3.util.retry import Retry

from urllib.parse import (
    urljoin,
    unquote,
    urlsplit,
    urlunsplit
)

try:
    from phase4_results_processing.company_agent import (
        extract_company_address,
        extract_company_phone
    )
    from phase4_results_processing.database_manager import save_matched_company
    from phase4_results_processing.company_website_finder import find_company_linkedin

except ModuleNotFoundError:
    from company_agent import extract_company_address, extract_company_phone
    from database_manager import save_matched_company
    from company_website_finder import find_company_linkedin

    
from utils import format_persian


def process_matched_jobs(companies):

    if not companies:
        return

    for company in companies:

        website = company["website_url"]

        if not website:
            continue

        try:
            company_soup = crawl_company_website(website)

            page_links = [
                {
                    "text": link.get_text(strip=True),
                    "url": urljoin(website, link.get("href"))
                }
                for link in company_soup.find_all("a", href=True)
            ]

            contact_page_url = find_contact_page(page_links)

            contact_info = extract_all_contact_info(
                company_soup,
                website
            )

            if contact_page_url:
                try:
                    contact_soup = crawl_company_website(contact_page_url)

                    contact_page_info = extract_all_contact_info(
                        contact_soup,
                        contact_page_url,
                        is_contact_page=True
                    )

                    for key, value in contact_page_info.items():
                        if not contact_info.get(key) and value:
                            contact_info[key] = value

                except requests.RequestException:
                    pass

            # اگر لینکدین در اطلاعات تماس وجود ندارد، جست‌وجو کن
            if not contact_info.get("linkedin_url"):

                linkedin_url = find_company_linkedin(
                    company["company"],
                    website
                )

                if linkedin_url:
                    contact_info["linkedin_url"] = linkedin_url

            save_matched_company(
                company["company"],
                company["company_page_url"],
                website,
                contact_info
            )

        except requests.RequestException as e:
            logging.warning(format_persian(
                f"خطا در دریافت وب‌سایت شرکت {company['company']}: {e}"
            ))


def extract_all_contact_info(soup, page_url, is_contact_page=False):

    page_text = soup.get_text(" ", strip=True)

    page_links = [
        {
            "text": link.get_text(strip=True),
            "url": urljoin(page_url, link.get("href"))
        }
        for link in soup.find_all("a", href=True)
    ]

    # استخراج اطلاعات مستقیم، از جمله لینک‌های tel
    contact_info = extract_contact_info(page_text, page_links)

    # اگر از tel شماره‌ای پیدا نشد، بررسی متن صفحه
    if not contact_info.get("phone"):

        phone_candidates = find_phone_candidates(page_text)

        if phone_candidates:
            phone_result = extract_company_phone(
                phone_tag_results=phone_candidates
            )

            if phone_result.get("phone"):
                contact_info["phone"] = ", ".join(
                    phone_result["phone"]
                )



    # استخراج آدرس از تگ address
    addresses = extract_address_from_tag(soup)

    if addresses:
        contact_info["address"] = ", ".join(addresses)

    else:
        # بررسی کاندیداهای آدرس
        address_candidates = find_address_tags(soup)

        if address_candidates:
            address_result = extract_company_address(
                address_tag_results=None,
                keyword_results=address_candidates
            )

        else:
            # انتخاب متن بر اساس نوع صفحه
            if is_contact_page:
                address_text = page_text
            else:
                address_text = page_text[-500:]

            address_result = extract_company_address(
                footer_text=address_text
            )

        contact_info["address"] = address_result["address"]

    return contact_info

def find_contact_page(page_links):

    for link in page_links:

        link_text = link["text"].strip().lower()
        link_url = link["url"].strip().lower()

        # حذف لینک‌های داخلی همان صفحه
        if "#" in link_url:
            continue

        if (
            link_text in ["تماس با ما", "ارتباط با ما"]
            or "contact" in link_url
        ):
            return link["url"]

    return None

def extract_contact_info(page_text, page_links):
    contact_info = {
        "email": None,
        "address": None,
        "phone": None,
        "instagram_url": None,
        "telegram_url": None,
        "whatsapp_url": None, 
        "bale_url": None,
        "linkedin_url": None
    }
    emails = [
        link["url"].replace("mailto:", "").split("?")[0]
        for link in page_links
        if link["url"].lower().startswith("mailto:")
    ]
    emails = [
        email for email in emails
        if email.lower() not in ["your@email", "example@example.com"]
    ]
    emails = list(set(emails))

    if emails:
        contact_info["email"] = ", ".join(emails)


    phones = [
        unquote(link["url"].replace("tel:", "")).strip()
        for link in page_links
        if link["url"].lower().startswith("tel:")
    ]

    phones = [
        phone for phone in phones
        if phone and phone != "#" and phone.startswith(("+", "0"))
    ]

    phones = list(set(phones))

    if phones:
        contact_info["phone"] = ", ".join(phones)
    social_platforms = {
        "instagram_url": ["instagram.com"],
        "telegram_url": ["t.me", "telegram.me"],
        "whatsapp_url": ["wa.me", "whatsapp.com"],
        "bale_url": ["ble.ir", "bale.ai"],
        "linkedin_url": ["linkedin.com"]
    }

    for field, domains in social_platforms.items():
        urls = [
            link["url"]
            for link in page_links
            if any(domain in link["url"].lower() for domain in domains)
        ]

        if field == "instagram_url":
            normalized_urls = []

            for url in urls:
                parsed_url = urlsplit(url)

                normalized_url = urlunsplit((
                    parsed_url.scheme,
                    parsed_url.netloc.lower().removeprefix("www."),
                    parsed_url.path.rstrip("/"),
                    "",
                    ""
                ))

                normalized_urls.append(normalized_url)

            urls = normalized_urls

        urls = list(dict.fromkeys(urls))
        if urls:
            contact_info[field] = ", ".join(urls)

    return contact_info

def extract_address_from_tag(soup):
    address_tags = soup.find_all("address")

    addresses = []

    for tag in address_tags:
        address = tag.get_text(" ", strip=True)

        if address:
            addresses.append(address)

    return list(dict.fromkeys(addresses))

def find_address_tags(soup):

    address_keywords = [
        "آدرس",
        "آدرس ما",
        "نشانی",
        "نشانی ما"
    ]

    collected_texts = []

    for tag in soup.find_all(True):

        tag_text = tag.get_text(" ", strip=True)

        if tag.name in ["script", "style", "a"]:
            continue

        if not any(
            keyword in tag_text
            for keyword in address_keywords
        ) or tag_text.strip() == "آدرس ایمیل":
            continue

        child_has_keyword = any(
            keyword in child.get_text(" ", strip=True)
            for child in tag.find_all(True)
            for keyword in address_keywords
        )

        if child_has_keyword:
            continue

        # حذف کلمات کلیدی برای بررسی محتوای باقی‌مانده
        remaining_text = tag_text

        for keyword in address_keywords:
            remaining_text = remaining_text.replace(keyword, "")

        remaining_text = remaining_text.replace(":", "").strip()

        if len(remaining_text) < 15:

            # عنوان آدرس: استخراج متن والد مستقیم
            parent_text = tag.parent.get_text(" ", strip=True)

            if parent_text:
                collected_texts.append(parent_text)

        else:

            # احتمال وجود آدرس در خود تگ
            collected_texts.append(tag_text)

    # حذف متن‌های تکراری با حفظ ترتیب
    collected_texts = list(dict.fromkeys(collected_texts))

    return collected_texts

def find_phone_candidates(page_text):

    candidates = []

    for match in re.finditer(r"\d{8,}", page_text):

        start = max(0, match.start() - 50)
        end = min(len(page_text), match.end() + 50)

        candidates.append(page_text[start:end])

    return list(dict.fromkeys(candidates))



def crawl_company_website(url):

    session = requests.Session()

    retry_strategy = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)

    session.mount("https://", adapter)
    session.mount("http://", adapter)

    try:
        try:
            response = session.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=60
            )

        except SSLError:
            response = session.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=60,
                verify=False
            )

        response.raise_for_status()

        response.encoding = response.apparent_encoding

        return BeautifulSoup(response.text, "html.parser")

    finally:
        session.close()