import sqlite3
from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "jobvision.db"


# Read job application links saved by Phase 1
def get_job_links(only_pending=False):
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}"
        )

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        query = """
            SELECT
                company,
                job_title,
                job_link
            FROM job_emails
            WHERE job_link IS NOT NULL
            AND TRIM(job_link) != ''
        """

        # اگر جدول آگهی‌های کراول‌شده وجود داشته باشد،
        # فقط لینک‌هایی برگردانده می‌شوند که هنوز کراول نشده‌اند.
        if only_pending:
            crawled_table_exists = conn.execute("""
                SELECT 1
                FROM sqlite_master
                WHERE type = 'table' AND name = 'crawled_jobs'
            """).fetchone()

            if crawled_table_exists:
                query += """
                    AND job_link NOT IN (
                        SELECT job_link FROM crawled_jobs
                    )
                """

        query += """
            GROUP BY job_link
            ORDER BY job_link
        """

        rows = conn.execute(query).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# لینک‌هایی که در فاز ۱ ذخیره شده‌اند اما هنوز در فاز ۲ کراول نشده‌اند
def get_pending_job_links():
    return get_job_links(only_pending=True)


def save_job(data):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS crawled_jobs (
            job_link TEXT PRIMARY KEY,
            company TEXT,
            company_page_url TEXT,
            company_metadata TEXT,
            job_description TEXT,
            job_details TEXT,
            education TEXT,
            skills_requirements TEXT
        )
        """)

        conn.execute("""
            INSERT INTO crawled_jobs (
                job_link,
                company,
                company_page_url,
                company_metadata,
                job_description,
                job_details,
                education,
                skills_requirements
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(job_link) DO UPDATE SET
                company = excluded.company,
                company_page_url = excluded.company_page_url,
                company_metadata = excluded.company_metadata,
                job_description = excluded.job_description,
                job_details = excluded.job_details,
                education = excluded.education,
                skills_requirements = excluded.skills_requirements
        """, (
            data["job_link"],
            data["company"],
            data["company_page_url"],
            json.dumps(data["company_metadata"], ensure_ascii=False),
            data["job_description"],
            json.dumps(data["job_details"], ensure_ascii=False),
            json.dumps(data["education"], ensure_ascii=False),
            json.dumps(data["skills_requirements"], ensure_ascii=False)
        ))


if __name__ == "__main__":
    jobs = get_job_links()

    print(f"Found {len(jobs)} job links.\n")

    for job in jobs:
        print(f"Company: {job['company']}")
        print(f"Job title: {job['job_title']}")
        print(f"Job link: {job['job_link']}")
        print("-" * 50)
