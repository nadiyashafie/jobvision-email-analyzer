import os
import logging
import requests

from pathlib import Path
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from exa_py import Exa
from tavily import TavilyClient

try:
    from phase4_results_processing.database_manager import get_matched_companies
    from phase4_results_processing.company_agent import find_official_website, find_official_linkedin

except ModuleNotFoundError:
    from database_manager import get_matched_companies
    from company_agent import find_official_website, find_official_linkedin


import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from utils import format_persian


# بارگذاری کلیدهای API
env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(env_path)

EXA_API_KEY = os.getenv("EXA_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

exa = Exa(api_key=EXA_API_KEY)
tavily = TavilyClient(api_key=TAVILY_API_KEY)


BLOCKED_DOMAINS = (
    "jobvision.ir",
    "kardix.com",
    "e-estekhdam.com",
    "adapto.ir",
    "vista.ir",
    "wikipedia.org",
    "jobinja.ir",
    "rasmio.com",
    "neshan.org",
    "daneshkar.net",
    "youtube.com",
    "quera.org",
    "iscanews.ir",
    "balad.ir",
)


def get_company_page(url):

    response = requests.get(
        url,
        headers={
            "User-Agent": "Mozilla/5.0"
        },
        timeout=60
    )

    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")


def extract_company_website(soup):

    website_label = soup.find(
        "span",
        string=lambda text: text and "آدرس وبسایت" in text
    )

    if not website_label:
        return None

    website_container = website_label.find_parent("div")

    if not website_container:
        return None

    website_link = website_container.find("a", href=True)

    if not website_link:
        return None

    return website_link["href"].strip()



def find_company_websites(results=None, processed_jobs=None):

    if results is None:
        companies = get_matched_companies()

    else:
        if not processed_jobs:
            return []

        # ساخت نگاشت لینک آگهی به صفحه شرکت
        jobs_by_link = {
            job.get("job_link"): job
            for job in processed_jobs
            if job.get("job_link")
        }

        companies = []
        seen_companies = set()

        for result in results:

            job_link = result.get("job_link")
            job = jobs_by_link.get(job_link)

            if not job:
                continue

            company_name = result.get("company")
            company_page_url = job.get("company_page_url")

            if not company_name or not company_page_url:
                continue

            # جلوگیری از پردازش تکراری یک شرکت
            if company_page_url in seen_companies:
                continue

            seen_companies.add(company_page_url)

            companies.append({
                "company": company_name,
                "company_page_url": company_page_url
            })

    if not companies:
        return []

    results = []

    for company in companies:

        company_name = company["company"]
        website = None

        try:
            soup = get_company_page(company["company_page_url"])
            website = extract_company_website(soup)

            if not website:

                search_results = search_company_website(company_name)

                agent_result = find_official_website(
                    company_name,
                    search_results
                )

                website = agent_result["website_url"]

        except requests.RequestException as error:

            logging.warning(format_persian(
                f"خطا در دریافت صفحه جاب‌ویژن شرکت {company_name}: {error}"
            ))

        except Exception:
            logging.exception(format_persian(
                f"خطا در پردازش شرکت {company_name}"
            ))

        results.append({
            "company": company_name,
            "company_page_url": company["company_page_url"],
            "website_url": website
        })

    return results

def find_company_linkedin(company_name, website_url):

    search_results = search_company_linkedin(company_name)

    if not search_results:
        return None

    result = find_official_linkedin(
        company_name=company_name,
        website_url=website_url,
        search_results=search_results
    )

    return result.get("linkedin_url")

def normalize(text):

    text = text.replace("ي", "ی").replace("ك", "ک")
    text = text.replace("\u200c", "").replace(" ", "")

    return text.strip().lower()


def is_blocked(domain):

    return any(
        domain == blocked or domain.endswith("." + blocked)
        for blocked in BLOCKED_DOMAINS
    )


def search_with_exa(name, queries):

    results_list = []

    for query in queries:
        try:
            results = exa.search(
                query,
                type="auto",
                num_results=10,
                contents=False
            )

            for result in results.results:

                url = result.url or ""

                if not url:
                    continue

                domain = urlparse(url).netloc.lower()

                if domain.startswith("www."):
                    domain = domain[4:]

                if is_blocked(domain):
                    continue

                results_list.append({
                    "title": result.title,
                    "url": url,
                    "domain": domain,
                    "description": None
                })

        except Exception as error:
            logging.warning(format_persian(
                f"خطای Exa در جست‌وجوی شرکت {name}: "
                f"{type(error).__name__}: {error}"
            ))

    return results_list


def search_with_tavily(name, queries):

    results_list = []

    for query in queries:
        try:
            response = tavily.search(
                query=query,
                search_depth="basic",
                max_results=10
            )

            for result in response.get("results", []):

                url = result.get("url", "")

                if not url:
                    continue

                domain = urlparse(url).netloc.lower()

                if domain.startswith("www."):
                    domain = domain[4:]

                if is_blocked(domain):
                    continue

                results_list.append({
                    "title": result.get("title"),
                    "url": url,
                    "domain": domain,
                    "description": None
                })

        except Exception as error:
            logging.warning(format_persian(
                f"خطای Tavily در جست‌وجوی شرکت {name}: "
                f"{type(error).__name__}: {error}"
            ))

    return results_list


def search_company_website(name):

    queries = [
        f"{name} وب سایت رسمی شرکت",
        f'"{name}"'
    ]

    # جست‌وجو با هر دو موتور
    exa_results = search_with_exa(name, queries)
    tavily_results = search_with_tavily(name, queries)

    # ترکیب نتایج
    all_results = exa_results + tavily_results

    # حذف دامنه‌های تکراری
    unique_results = []
    seen_domains = set()

    for result in all_results:
        domain = result["domain"]

        if domain not in seen_domains:
            seen_domains.add(domain)
            unique_results.append(result)

    # نگه داشتن حداکثر ۱۰ نتیجه
    return unique_results[:10]


def search_company_linkedin(name):

    query = f"لینکدین شرکت {name}"

    exa_results = search_with_exa(name, [query])
    tavily_results = search_with_tavily(name, [query])

    all_results = exa_results + tavily_results

    linkedin_results = []
    seen_urls = set()

    for result in all_results:

        url = result.get("url", "").strip()
        parsed_url = urlparse(url)
        if parsed_url.scheme not in ("http", "https"):
            continue

        domain = parsed_url.netloc.lower()

        if domain.startswith("www."):
            domain = domain[4:]

        # فقط صفحات شرکتی لینکدین
        if domain != "linkedin.com":
            continue

        if not parsed_url.path.startswith("/company/"):
            continue

        normalized_url = url.split("?")[0].rstrip("/")

        if normalized_url in seen_urls:
            continue

        seen_urls.add(normalized_url)

        linkedin_results.append({
            "title": result.get("title"),
            "url": normalized_url,
            "description": result.get("description")
        })

    return linkedin_results

if __name__ == "__main__":


    company_names = [
        "نرودا ژورنال",
        "توسن سیستم",
        "ستاپ ترک",
        "سبزینه نگار",
        "لطافت",
        "سایا",
        "مراقب من",
        "آسان آموز",
        "آرون صنعت شیمی",
        "آکو کنام",
        "آموزشگاه مدرسان پیشتاز",
        "گروه وایا",
        "مرکز پژوهش کیفیت و بهره وری پارسیان",
        "راهکارهای فناوری اطلاعات آوینا"
    ]

    for name in company_names:

        print(f"\nشرکت: {name}")

        results = search_company_linkedin(name)

        if not results:
            print("لینکی پیدا نشد.")
            continue

        for result in results:
            print(f"عنوان: {result['title']}")
            print(f"لینک: {result['url']}")
