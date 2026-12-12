
import sqlite3
from pathlib import Path
import json
from datetime import datetime
from dateutil.relativedelta import relativedelta
import re


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "jobvision.db"





def get_crawled_jobs():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        rows = conn.execute("""
            SELECT
                job_link,
                company,
                job_details,
                skills_requirements
            FROM crawled_jobs
        """).fetchall()

        jobs = []

        cutoff_date = datetime.now() - relativedelta(months=2)

        for row in rows:

            job = dict(row)

            email_rows = conn.execute("""
                SELECT date, status
                FROM job_emails
                WHERE job_link = ?
                  AND company = ?
            """, (job["job_link"], job["company"])).fetchall()

            if not email_rows:
                continue

            # بررسی وجود ایمیل ردشده
            is_rejected = any(
                email["status"] == "rejected"
                for email in email_rows
            )

            # استخراج تاریخ ایمیل‌های تاریخ‌دار
            email_dates = [
                datetime.strptime(
                    email["date"],
                    "%a, %d %b %Y, %H:%M"
                )
                for email in email_rows
                if email["date"] is not None
            ]

            # اگر نه رد شده و نه تاریخ دوماهه دارد، رد شود
            if not is_rejected:
                if not email_dates:
                    continue

                last_email_date = max(email_dates)

                if last_email_date > cutoff_date:
                    continue

            job["skills_requirements"] = json.loads(
                job["skills_requirements"]
            )

            job["job_details"] = json.loads(
                job["job_details"]
            )

            jobs.append(job)

        return jobs

    finally:
        conn.close()



def extract_experience(key_indicators):
    for item in key_indicators:
        match = re.search(
            r"(\d+)\s*سال سابقه کار در گروه شغلی مشابه",
            item
        )

        if match:
            return int(match.group(1))

    return None


def extract_age(age_text):

    if not age_text:
        return {"min": None, "max": None}

    numbers = re.findall(r"\d+", age_text)

    if "-" in age_text and len(numbers) == 2:
        return {
            "min": int(numbers[0]),
            "max": int(numbers[1])
        }

    if "از" in age_text and numbers:
        return {
            "min": int(numbers[0]),
            "max": None
        }

    if "تا" in age_text and numbers:
        return {
            "min": None,
            "max": int(numbers[0])
        }

    return {"min": None, "max": None}

def extract_gender(gender_text):

    gender_mapping = {
        "تفاوتی ندارد": "any",
        "فقط خانم": "female",
        "ترجیحاً خانم": "preferred_female",
        "فقط آقا": "male",
        "ترجیحاً آقا": "preferred_male"
    }

    return gender_mapping.get(gender_text, None)

def normalize_job(job):
    """
    Normalize job information for resume matching.
    """

    job_details = job.get("job_details", {})

    normalized = {
        "job_link": job.get("job_link"),
        "company": job.get("company"),

        "experience": extract_experience(
            job_details.get("شاخص‌های کلیدی", [])
        ),

        "age": extract_age(
            job_details.get("شرایط احراز", {}).get("سن")
        ),

        "gender": extract_gender(
            job_details.get("شرایط احراز", {}).get("جنسیت")
        ),
        "education": job_details.get(
            "شرایط احراز", {}
        ).get("تحصیلات", {}),
        "languages": job_details.get(
            "شرایط احراز", {}
        ).get("زبان", {}),
        "software": job_details.get(
            "شرایط احراز", {}
        ).get("نرم افزارها", {}),
        "skills_requirements": job.get("skills_requirements", {}),
        "job_details": job_details,
    }

    return normalized
