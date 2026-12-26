import sys
import logging
import requests

from pathlib import Path
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(PROJECT_DIR))

from utils import format_persian

try:
    from phase1_email_triage.gmail_client import (
        get_email_body,
        go_to_search,
        connect_to_gmail,
        collect_email_metadata,
        open_single_email
    )
    from phase1_email_triage.email_parser import (
        html_to_text,
        extract_links,
    )
    from phase1_email_triage.job_extractor import (
        extract_job_info,
        extract_job_link,
        normalize_company
    )
    from phase1_email_triage.session_manager import (
        is_session_expired,
        save_session,
        update_last_used
    )
    from phase1_email_triage.validators import validate_job_record
    from phase1_email_triage.database import init_db, save_record

except ModuleNotFoundError as e:
    if e.name not in {
        "phase1_email_triage",
        "phase1_email_triage.gmail_client",
        "phase1_email_triage.email_parser",
        "phase1_email_triage.job_extractor",
        "phase1_email_triage.session_manager",
        "phase1_email_triage.validators",
        "phase1_email_triage.database",
    }:
        raise

    from gmail_client import (
        get_email_body,
        go_to_search,
        connect_to_gmail,
        collect_email_metadata,
        open_single_email
    )
    from email_parser import (
        html_to_text,
        extract_links,
    )
    from job_extractor import (
        extract_job_info,
        extract_job_link,
        normalize_company
    )
    from session_manager import (
        is_session_expired,
        save_session,
        update_last_used
    )
    from validators import validate_job_record
    from database import init_db, save_record

# تنظیمات گزارش اجرای برنامه
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S"
)


def process_email(page, email, row):

    body_html = get_email_body(page, row)
    clean_text = html_to_text(body_html)
    links = extract_links(body_html)

    info = extract_job_info(clean_text)

    if not info:
        return {"email": email, "info": None, "job_link": None}

    info["company"] = normalize_company(info["company"])

    job_link = extract_job_link(links, info["job_title"], page)

    return {"email": email, "info": info, "job_link": job_link}


# اجرای فرآیند دریافت، پردازش و ذخیره ایمیل‌های JobVision

def main():
    playwright = None
    conn = None

    processed_count = 0
    saved_count = 0
    duplicate_count = 0
    invalid_count = 0
    failed_count = 0
    no_info_count = 0
    missing_link_count = 0
    updated_count = 0

    logging.info(format_persian("شروع اجرای JobVision Email Analyzer"))
    new_jobs = []
    try:
        # بررسی اعتبار سشن
        session_expired = is_session_expired()

        # اتصال به Gmail و دیتابیس
        playwright, browser, page = connect_to_gmail()

        logging.info(format_persian("اتصال به Gmail برقرار شد."))

        # در صورت انقضای سشن، پاک کردن کوکی‌ها
        if session_expired:
            browser.contexts[0].clear_cookies()
            logging.info(format_persian("سشن منقضی شده؛ ورود مجدد لازم است."))

        conn = init_db()

        # دریافت ایمیل‌های مرتبط
        logged_in_now = go_to_search(page)


        emails = collect_email_metadata(page)

        total_emails = len(emails)
        logging.info(format_persian(f"{total_emails} ایمیل مرتبط پیدا شد."))

        # به‌روزرسانی اطلاعات سشن
        if session_expired or logged_in_now:
            save_session()
        else:
            update_last_used()

        seen_links = set()
        # پردازش ایمیل‌ها
        for index, email in enumerate(emails, start=1):
            try:
                processed_count += 1

                logging.info(format_persian(
                    f"[{index}/{total_emails}] {email['subject']}"
                ))

                row = open_single_email(page, email)
                result = process_email(page, email, row)

                info = result["info"]

                if not info:
                    no_info_count += 1
                    logging.warning(format_persian("اطلاعات شغلی استخراج نشد."))
                    continue

                if not result["job_link"]:
                    missing_link_count += 1

                # ساخت رکورد دیتابیس
                record = {
                    "date": email["date"],
                    "company": info["company"],
                    "job_title": info["job_title"],
                    "status": info["status"],
                    "reason": info["reason"],
                    "job_link": result["job_link"]
                }

                # اعتبارسنجی رکورد
                is_valid, error_message = validate_job_record(record)

                if not is_valid:
                    invalid_count += 1
                    logging.warning(format_persian(f"رکورد نامعتبر: {error_message}"))
                    continue

                if record["job_link"]:
                    job_link = record["job_link"].strip()

                    if job_link not in seen_links:
                        seen_links.add(job_link)

                        new_jobs.append({
                            "company": record["company"],
                            "job_title": record["job_title"],
                            "job_link": job_link
                        })

                # ذخیره رکورد
                result = save_record(conn, record)

                if result == "inserted":
                    saved_count += 1

                elif result == "updated":
                    updated_count += 1

                else:
                    duplicate_count += 1

            except Exception:
                failed_count += 1
                logging.exception(format_persian(f"خطا در پردازش ایمیل {index}"))


        # گزارش نهایی
        count = conn.execute(
            "SELECT COUNT(*) FROM job_emails"
        ).fetchone()[0]

        logging.info(format_persian("=" * 40))
        logging.info(format_persian("گزارش نهایی اجرای برنامه"))
        logging.info(format_persian(f"ایمیل‌های بررسی‌شده: {processed_count}"))
        logging.info(format_persian(f"رکوردهای جدید: {saved_count}"))
        logging.info(format_persian(f"رکوردهای تکراری: {duplicate_count}"))
        logging.info(format_persian(f"رکوردهای به‌روزرسانی‌شده: {updated_count}"))
        logging.info(format_persian(f"رکوردهای نامعتبر: {invalid_count}"))
        logging.info(format_persian(f"ایمیل‌های بدون اطلاعات شغلی: {no_info_count}"))
        logging.info(format_persian(f"لینک‌های استخراج‌نشده: {missing_link_count}"))
        logging.info(format_persian(f"ایمیل‌های دارای خطا: {failed_count}"))
        logging.info(format_persian(f"کل رکوردهای دیتابیس: {count}"))
        logging.info(format_persian("=" * 40))


    except Exception:
        logging.exception(format_persian("خطا در اجرای برنامه"))

    finally:
        if conn:
            conn.close()

        if playwright:
            playwright.stop()

    return new_jobs


if __name__ == "__main__":
    main()
