
import logging

from phase1_email_triage.phase1_pipeline import main as run_phase1
from phase2_job_crawler.phase2_pipeline import main as run_phase2
from phase3_resume_matching.phase3_pipeline import main as run_phase3
from phase4_results_processing.phase4_pipeline import run_phase4


def run_pipeline(resume_path):

    if not resume_path:
        logging.warning("فایلی برای رزومه انتخاب نشد.")
        return []

    # Phase 1: دریافت آگهی‌های جدید
    new_jobs = run_phase1()

    if new_jobs:
        # Phase 2: پردازش آگهی‌ها
        processed_jobs = run_phase2(new_jobs)
    else:
        logging.info("آگهی معتبری برای پردازش وجود ندارد.")
        processed_jobs = []

    # Phase 3: تطبیق رزومه با آگهی‌ها
    with open(resume_path, "rb") as file:
        results = run_phase3(
            resume_file=file,
            jobs=processed_jobs
        )

    # Phase 4: پردازش نتایج
    run_phase4(results, processed_jobs)

    return results


def main():

    from gui.app import JobVisionApp

    app = JobVisionApp()
    app.run()


if __name__ == "__main__":
    main()
