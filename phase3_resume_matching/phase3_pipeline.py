
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(PROJECT_DIR))

from utils import format_persian

import logging
import pymupdf
import json

try:
    from phase3_resume_matching.pdf_extractor import extract_ordered_text
    from phase3_resume_matching.resume_parser import parse_resume
    from phase3_resume_matching.job_reader import get_crawled_jobs, normalize_job
    from phase3_resume_matching.matcher import match_resume_to_jobs
    from phase3_resume_matching.llm_matcher import match_skills
    from phase3_resume_matching.result_saver import save_match_results

except ModuleNotFoundError:
    from pdf_extractor import extract_ordered_text
    from resume_parser import parse_resume
    from job_reader import get_crawled_jobs, normalize_job
    from matcher import match_resume_to_jobs
    from llm_matcher import match_skills
    from result_saver import save_match_results

import tkinter as tk
from tkinter import filedialog

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S"
)


def load_resume(uploaded_file):

    logging.info(format_persian("شروع استخراج اطلاعات رزومه"))

    doc = pymupdf.open(stream=uploaded_file.read(), filetype="pdf")
    text = extract_ordered_text(doc)

    logging.info(format_persian("متن رزومه با موفقیت استخراج شد."))

    resume_data = parse_resume(text)

    with open("resume.json", "w", encoding="utf-8") as file:
        json.dump(
            resume_data,
            file,
            ensure_ascii=False,
            indent=4
        )

    logging.info(format_persian("اطلاعات رزومه با موفقیت استخراج و ذخیره شد."))

    return resume_data


def load_jobs():

    logging.info(format_persian("دریافت آگهی‌ها از دیتابیس"))

    jobs = get_crawled_jobs()
    logging.info(format_persian(
        f"{len(jobs)} آگهی از دیتابیس دریافت شد."
    ))

    normalized_jobs = [
        normalize_job(job)
        for job in jobs
    ]

    logging.info(format_persian("نرمال‌سازی آگهی‌ها انجام شد."))

    return normalized_jobs


def main(resume_file=None, jobs=None):

    logging.info(format_persian("=" * 40))
    logging.info(format_persian("شروع اجرای فاز ۳: تطبیق رزومه با آگهی‌ها"))

    try:

        # دریافت و پردازش رزومه
        if resume_file is None:

            logging.info(format_persian("در انتظار انتخاب فایل رزومه"))

            root = tk.Tk()
            root.withdraw()

            resume_path = filedialog.askopenfilename(
                title="انتخاب فایل رزومه",
                filetypes=[("PDF files", "*.pdf")]
            )

            root.destroy()

            if not resume_path:
                logging.warning(format_persian("فایلی برای رزومه انتخاب نشد."))
                return []

            with open(resume_path, "rb") as file:
                resume_data = load_resume(file)
        else:
            logging.info(format_persian("دریافت فایل رزومه از رابط کاربری"))
            resume_data = load_resume(resume_file)

        # دریافت و آماده‌سازی آگهی‌ها
        if jobs is None:

            logging.info(format_persian("آگهی‌ها از دیتابیس دریافت می‌شوند."))
            normalized_jobs = load_jobs()

        else:

            logging.info(format_persian(
                f"{len(jobs)} آگهی از خروجی فاز ۲ دریافت شد."
            ))

            normalized_jobs = [
                normalize_job(job)
                for job in jobs
            ]

            logging.info(format_persian("نرمال‌سازی آگهی‌ها انجام شد."))

        if not normalized_jobs:
            logging.warning(format_persian("آگهی‌ای برای تطبیق وجود ندارد."))
            return []

        # تطبیق رزومه با آگهی‌ها
        logging.info(format_persian(
            f"شروع تطبیق رزومه با {len(normalized_jobs)} آگهی"
        ))

        results = match_resume_to_jobs(
            resume_data,
            normalized_jobs
        )

        # بررسی نتایج تطبیق ساختاری
        structural_fields = [
            "experience", "age", "gender",
            "education", "languages", "software"
        ]

            
        for result, job in zip(results, normalized_jobs):

            structural_no_match = any(
                result.get(field) == "no_match"
                for field in structural_fields
            )

            structural_partial = any(
                result.get(field) == "level_mismatch"
                for field in structural_fields
            )

            # بررسی با مدل زبانی
            try:
                llm_result = match_skills(resume_data, job)

            except Exception as e:
                logging.warning(
                    f"خطا در ارزیابی LLM برای شرکت {result.get('company')}: {e}"
                )

                result["llm_result"] = "error"
                result["unmatched_skills"] = []
                result["final_result"] = (
                    "no_match" if structural_no_match
                    else "partial_match" if structural_partial
                    else "match"
                )
                continue

            if llm_result is None or llm_result["result"] == "error":
                logging.warning(
                    f"پاسخ معتبر LLM برای شرکت {result.get('company')} دریافت نشد."
                )

                result["llm_result"] = "error"
                result["unmatched_skills"] = []
                result["final_result"] = (
                    "no_match" if structural_no_match
                    else "partial_match" if structural_partial
                    else "match"
                )
                continue

            result["llm_result"] = llm_result["result"]
            result["unmatched_skills"] = llm_result["unmatched_skills"]
            structural_skill_names = {
                item["name"].strip().lower()
                for item in result["rejection_details"]
                if isinstance(item, dict) and item.get("name")
            }

            for skill in llm_result["unmatched_skills"]:
                if skill.strip().lower() not in structural_skill_names:
                    result["rejection_details"].append(skill)


            # تعیین نتیجه نهایی
            if structural_no_match:
                result["final_result"] = "no_match"

            elif llm_result["result"] == "no_match":
                result["final_result"] = "no_match"

            elif structural_partial or llm_result["result"] == "partial_match":
                result["final_result"] = "partial_match"

            else:
                result["final_result"] = "match"



        logging.info(format_persian(
            f"تطبیق به پایان رسید. تعداد نتایج: {len(results)}"
        ))

        logging.info(format_persian("اجرای فاز ۳ با موفقیت به پایان رسید."))
        logging.info(format_persian("=" * 40))

        save_match_results(results)

        return results

    except Exception:
        logging.exception(format_persian("خطا در اجرای فاز ۳"))
        raise


if __name__ == "__main__":

    results = main()
