
import sqlite3
from pathlib import Path
import json


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "jobvision.db"


def save_match_results(results):

    with sqlite3.connect(DB_PATH) as conn:

        # ایجاد جدول نتایج تطبیق در صورت عدم وجود
        conn.execute("""
            CREATE TABLE IF NOT EXISTS job_match_results (
                job_link TEXT PRIMARY KEY,
                company TEXT,
                final_result TEXT NOT NULL,
                rejection_details TEXT
            )
        """)

        for result in results:

            conn.execute("""
                INSERT INTO job_match_results (
                    job_link,
                    company,
                    final_result,
                    rejection_details
                )
                VALUES (?, ?, ?, ?)

                ON CONFLICT(job_link) DO UPDATE SET
                    company = excluded.company,
                    final_result = excluded.final_result,
                    rejection_details = excluded.rejection_details
            """, (
                result["job_link"],
                result.get("company"),
                result["final_result"],
                json.dumps(
                    result.get("rejection_details", []),
                    ensure_ascii=False
                )
            ))
