import logging

from phase1_email_triage.phase1_pipeline import main as run_phase1
from phase2_job_crawler.phase2_pipeline import main as run_phase2


def main():
    logging.info("شروع اجرای کلی پروژه")

    new_jobs = run_phase1()

    if new_jobs:
        run_phase2(new_jobs)
    else:
        logging.info("آگهی معتبری برای پردازش وجود ندارد.")

    logging.info("پایان اجرای کلی پروژه")


if __name__ == "__main__":
    main()