import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "jobvision.db"

def get_report_directory():

    report_dir = BASE_DIR / "reports"
    report_dir.mkdir(exist_ok=True)

    return report_dir

def get_rejection_details():

    with sqlite3.connect(DB_PATH) as conn:

        rows = conn.execute("""
            SELECT rejection_details
            FROM job_match_results
            WHERE final_result IN ('no_match', 'partial_match')
        """).fetchall()

    return rows


def save_rejection_reasons(reason_counts):

    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS resume_skill_gaps (
                reason TEXT NOT NULL,
                required_level TEXT,
                occurrence_count INTEGER NOT NULL,
                PRIMARY KEY (reason, required_level)
            )
        """)

        conn.execute("DELETE FROM resume_skill_gaps")

        rows = []

        for reason, count in reason_counts.items():

            if isinstance(reason, tuple):
                skill_name, required_level = reason
            else:
                skill_name = reason
                required_level = None

            rows.append((
                skill_name,
                required_level,
                count
            ))

        conn.executemany("""
            INSERT INTO resume_skill_gaps (
                reason,
                required_level,
                occurrence_count
            )
            VALUES (?, ?, ?)
        """, rows)


'''def get_matched_companies():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("""
            SELECT DISTINCT
                jr.company,
                cj.company_page_url
            FROM job_match_results AS jr
            JOIN crawled_jobs AS cj
                ON jr.job_link = cj.job_link
            WHERE jr.final_result = 'match'
              AND jr.company IS NOT NULL
              AND jr.company != ''
        """).fetchall()

    return [
        {
            "company": row[0],
            "company_page_url": row[1]
        }
        for row in rows
    ]'''


def get_matched_companies():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("""
            SELECT DISTINCT
                jr.company,
                cj.company_page_url
            FROM job_match_results AS jr
            JOIN crawled_jobs AS cj
                ON jr.job_link = cj.job_link
            WHERE jr.company IS NOT NULL
              AND jr.company != ''
        """).fetchall()

    return [
        {
            "company": row[0],
            "company_page_url": row[1]
        }
        for row in rows
    ]

def save_matched_company(company_name, company_page_url, website_url, contact_info):
    
    with sqlite3.connect(DB_PATH) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                company_name TEXT,
                company_page_url TEXT PRIMARY KEY,
                website_url TEXT,
                phone TEXT,
                email TEXT,
                address TEXT,
                instagram_url TEXT,
                telegram_url TEXT,
                whatsapp_url TEXT,
                bale_url TEXT,
                linkedin_url TEXT
            )
        """)
        columns = {
            "phone": "TEXT",
            "email": "TEXT",
            "address": "TEXT",
            "instagram_url": "TEXT",
            "telegram_url": "TEXT",
            "whatsapp_url": "TEXT",
            "bale_url": "TEXT",
            "linkedin_url": "TEXT"
        }

        existing_columns = [
            row[1] for row in conn.execute(
                "PRAGMA table_info(companies)"
            ).fetchall()
        ]

        for column_name, column_type in columns.items():
            if column_name not in existing_columns:
                conn.execute(
                    f"ALTER TABLE companies ADD COLUMN {column_name} {column_type}"
                )
        conn.execute("""
            INSERT INTO companies (
                company_name,
                company_page_url,
                website_url,
                phone,
                email,
                address,
                instagram_url,
                telegram_url,
                whatsapp_url,
                bale_url,
                linkedin_url
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(company_page_url) DO UPDATE SET
                company_name = COALESCE(NULLIF(excluded.company_name, ''), companies.company_name),
                website_url = COALESCE(NULLIF(excluded.website_url, ''), companies.website_url),
                phone = COALESCE(NULLIF(excluded.phone, ''), companies.phone),
                email = COALESCE(NULLIF(excluded.email, ''), companies.email),
                address = COALESCE(NULLIF(excluded.address, ''), companies.address),
                instagram_url = COALESCE(NULLIF(excluded.instagram_url, ''), companies.instagram_url),
                telegram_url = COALESCE(NULLIF(excluded.telegram_url, ''), companies.telegram_url),
                whatsapp_url = COALESCE(NULLIF(excluded.whatsapp_url, ''), companies.whatsapp_url),
                bale_url = COALESCE(NULLIF(excluded.bale_url, ''), companies.bale_url),
                linkedin_url = COALESCE(NULLIF(excluded.linkedin_url, ''), companies.linkedin_url)
        """, (
            company_name,
            company_page_url,
            website_url,
            contact_info.get("phone"),
            contact_info.get("email"),
            ", ".join(contact_info["address"]) if contact_info.get("address") else None,
            contact_info.get("instagram_url"),
            contact_info.get("telegram_url"),
            contact_info.get("whatsapp_url"),
            contact_info.get("bale_url"),
            contact_info.get("linkedin_url")
        ))