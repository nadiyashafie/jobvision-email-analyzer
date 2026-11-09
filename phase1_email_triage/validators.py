
# بررسی کامل بودن و معتبر بودن اطلاعات استخراج‌شده از ایمیل
def validate_job_record(record: dict) -> tuple[bool, str]:

    # بررسی نام شرکت
    if not record.get("company") or not record["company"].strip():
        return False, "نام شرکت خالیه"

    # بررسی عنوان شغل
    if not record.get("job_title") or not record["job_title"].strip():
        return False, "عنوان شغل خالیه"

    # بررسی معتبر بودن وضعیت درخواست
    valid_statuses = {"rejected", "seen", "prioritized", "initial_review", "preliminary_approved"}
    
    if record.get("status") not in valid_statuses:
        return False, f"وضعیت نامعتبر: {record.get('status')}"

    # بررسی معتبر بودن لینک آگهی در صورت وجود
    job_link = record.get("job_link")

    if job_link is not None:
        if not job_link.startswith("https://jobvision.ir/jobs/"):
            return False, f"لینک آگهی نامعتبر: {job_link}"

    return True, ""
