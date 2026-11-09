
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "jobvision.db"


# ایجاد و آماده‌سازی دیتابیس برای ذخیره اطلاعات ایمیل‌ها
def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS job_emails (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            date        TEXT,
            company     TEXT NOT NULL,
            job_title   TEXT NOT NULL,
            status      TEXT NOT NULL,
            reason      TEXT,
            job_link    TEXT,
            UNIQUE(date, company, job_title)
        )
    """)

    conn.commit()
    return conn


# ذخیره اطلاعات یک ایمیل و جلوگیری از ثبت رکورد تکراری
# خروجی True یعنی رکورد جدید ذخیره شد و False یعنی تکراری بود.
# ذخیره اطلاعات ایمیل؛ ثبت رکورد جدید یا به‌روزرسانی رکورد موجود
def save_record(conn, record):
    existing = conn.execute("""
        SELECT id, status, reason, job_link
        FROM job_emails
        WHERE date = :date
          AND company = :company
          AND job_title = :job_title
    """, record).fetchone()

    if existing:
        record_id, status, reason, job_link = existing

        # بررسی تغییر اطلاعات
        if (
            status == record["status"]
            and reason == record["reason"]
            and job_link == record["job_link"]
        ):
            return "duplicate"

        # به‌روزرسانی اطلاعات رکورد موجود
        conn.execute("""
            UPDATE job_emails
            SET status = :status,
                reason = :reason,
                job_link = :job_link
            WHERE id = :id
        """, {**record, "id": record_id})

        conn.commit()
        return "updated"

    # ثبت رکورد جدید
    conn.execute("""
        INSERT INTO job_emails
        (date, company, job_title, status, reason, job_link)
        VALUES (:date, :company, :job_title, :status, :reason, :job_link)
    """, record)

    conn.commit()
    return "inserted"
