
import sys
import logging
import requests

from pathlib import Path
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from utils import format_persian

try:
    # اجرای پروژه از طریق main.py
    from phase2_job_crawler.database_reader_writer import get_job_links, save_job
    from phase2_job_crawler.fetcher import fetch_job_page
    from phase2_job_crawler.parser import (
        extract_company_metadata,
        extract_job_description,
        extract_job_requirements,
        extract_sections_by_keywords,
        extract_education,
        extract_company_page_url
    )

except ModuleNotFoundError as e:
    if not (
        e.name == "phase2_job_crawler"
        or (e.name and e.name.startswith("phase2_job_crawler."))
    ):
        raise

    # اجرای مستقیم فایل فاز ۲
    from database_reader_writer import get_job_links, save_job
    from fetcher import fetch_job_page
    from parser import (
        extract_company_metadata,
        extract_job_description,
        extract_job_requirements,
        extract_sections_by_keywords,
        extract_education,
        extract_company_page_url
    )


# تنظیمات گزارش اجرای برنامه
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S"
)


def main(jobs=None):


    processed_count = 0
    saved_count = 0
    failed_count = 0
    processed_jobs = []

    logging.info(format_persian("شروع استخراج اطلاعات آگهی ها"))

    try:
        if jobs is None:
            jobs = get_job_links()

        total_jobs = len(jobs)

        if not jobs:
            logging.info(format_persian("آگهی‌ای برای پردازش وجود ندارد."))
            return[]
        
        logging.info(format_persian(f"{total_jobs} لینک آگهی پیدا شد."))

        # پردازش آگهی‌ها
        for index, job in enumerate(jobs, start=1):

            processed_count += 1

            logging.info(format_persian(
                f"[{index}/{total_jobs}] شرکت: {job['company']}"
            ))

            try:
                # دریافت صفحه آگهی
                html = fetch_job_page(job["job_link"])
                soup = BeautifulSoup(html, "html.parser")

                # استخراج اطلاعات شرکت
                short_metadata, long_metadata = extract_company_metadata(soup)
                company_page_url = extract_company_page_url(soup)

                company_metadata = {
                    "short": short_metadata,
                    "long": long_metadata
                }

                # استخراج شرح شغل
                job_description = extract_job_description(soup)

                # استخراج شرایط و الزامات
                job_requirements = extract_job_requirements(soup)

                # استخراج وظایف و مسئولیت‌ها
                responsibilities = extract_sections_by_keywords(
                    soup,
                    ("وظایف", "مسئولیت", "مسئولیت‌ها", "الزامات")
                )

                job_details = {
                    **job_requirements,
                    **responsibilities
                }

                # استخراج تحصیلات
                education = extract_education(job_requirements)

                # استخراج مهارت‌ها و توانمندی‌ها
                skills_requirements = extract_sections_by_keywords(
                    soup,
                    (
                        "مهارت",
                        "مهارت‌ها",
                        "مهارت‌های",
                        "توانمندی",
                        "توانمندی‌ها",
                        "توانمندی‌های",
                        "شاخص",
                        "شرایط احراز",
                        "مزیت",
                    )
                )

                # آماده‌سازی اطلاعات آگهی
                job_data = {
                    "job_link": job["job_link"],
                    "company": job["company"],
                    "company_metadata": company_metadata,
                    "company_page_url": company_page_url,
                    "job_description": job_description,
                    "job_details": job_details,
                    "education": education,
                    "skills_requirements": skills_requirements
                }

                # ذخیره یا به‌روزرسانی اطلاعات
                save_job(job_data)
                processed_jobs.append(job_data)
                saved_count += 1

            except requests.RequestException:
                failed_count += 1
                logging.warning(format_persian(
                    f"خطا در دریافت صفحه آگهی: {job['job_link']}"
                ))

            except Exception:
                failed_count += 1
                logging.exception(format_persian(
                    f"خطا در پردازش آگهی شرکت {job['company']}"
                ))

        # گزارش نهایی
        logging.info(format_persian("=" * 40))
        logging.info(format_persian("گزارش نهایی اجرای برنامه"))
        logging.info(format_persian(f"آگهی‌های بررسی‌شده: {processed_count}"))
        logging.info(format_persian(f"آگهی‌های ذخیره یا به‌روزرسانی‌شده: {saved_count}"))
        logging.info(format_persian(f"آگهی‌های دارای خطا: {failed_count}"))
        logging.info(format_persian("=" * 40))

        return processed_jobs

    except Exception:
        logging.warning("خطا در اجرای برنامه")


if __name__ == "__main__":
    main()