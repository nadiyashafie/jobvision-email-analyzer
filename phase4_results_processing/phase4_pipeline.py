
import logging

try:
    from phase4_results_processing.company_website_finder import find_company_websites
    from phase4_results_processing.matched_jobs import process_matched_jobs
    from phase4_results_processing.rejection_analyzer import analyze_rejection_reasons

except ModuleNotFoundError:
    from company_website_finder import find_company_websites
    from matched_jobs import process_matched_jobs
    from rejection_analyzer import analyze_rejection_reasons


import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from utils import format_persian


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S"
)


def run_phase4(results=None, processed_jobs=None):

    logging.info(format_persian("=" * 40))
    logging.info(format_persian("شروع اجرای فاز ۴"))

    try:

        # شاخه اول: تحلیل دلایل عدم تطبیق
        logging.info(format_persian("شروع تحلیل دلایل عدم تطبیق"))

        reason_counts, report_path = analyze_rejection_reasons(results)

        if not reason_counts:
            logging.info(format_persian("هیچ دلیل عدم تطبیقی ثبت نشده است."))
        else:
            logging.info(format_persian(
                f"تعداد دلایل شناسایی‌شده: {len(reason_counts)}"
            ))

            for reason, count in reason_counts.most_common():
                logging.info(format_persian(f"{reason}: {count} بار"))

        logging.info(format_persian(
            f"گزارش تحلیل دلایل عدم تطبیق: {report_path}"
        ))

        logging.info(format_persian("پایان تحلیل دلایل عدم تطبیق"))

        # شاخه دوم: استخراج اطلاعات شرکت‌های Match شده
        logging.info(format_persian("شروع استخراج اطلاعات شرکت‌ها"))

        companies = find_company_websites(results, processed_jobs)

        if companies:
            logging.info(format_persian(
                f"{len(companies)} شرکت برای پردازش دریافت شد."
            ))

            process_matched_jobs(companies)

        else:
            logging.info(format_persian(
                "شرکت Match شده‌ای برای پردازش وجود ندارد."
            ))

        logging.info(format_persian("پایان استخراج اطلاعات شرکت‌ها"))

        logging.info(format_persian("اجرای فاز ۴ با موفقیت به پایان رسید."))
        logging.info(format_persian("=" * 40))

    except Exception:
        logging.exception(format_persian("خطا در اجرای فاز ۴"))
        raise


if __name__ == "__main__":
    run_phase4()
