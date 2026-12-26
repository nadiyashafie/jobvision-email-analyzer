from email.utils import parseaddr
import re
from urllib.parse import urlparse, parse_qs, unquote
import base64
import requests

try:
    from phase1_email_triage.email_parser import normalize_text
except ModuleNotFoundError as e:
    if e.name not in {
        "phase1_email_triage",
        "phase1_email_triage.email_parser",
    }:
        raise

    from email_parser import normalize_text


# بررسی اینکه ایمیل از دامنه JobVision ارسال شده است
def is_from_jobvision(sender: str) -> bool:

    # استخراج آدرس ایمیل از نام و آدرس فرستنده
    _, email_address = parseaddr(sender)

    if "@" not in email_address:
        return False
    # استخراج دامنه فرستنده
    domain = email_address.split("@", 1)[1].lower()

    return "jobvision" in domain



# کلمات کلیدی مورد استفاده برای شناسایی ایمیل‌های مرتبط با درخواست‌های شغلی
JOB_APPLICATION_KEYWORDS = [
    "نتیجه درخواست شما",
    "مشاهده شد",
    "در اولویت بررسی قرار داد",
    "در لیست ارزیابی اولیه قرار داد",
    "تایید اولیه کرد",
    "بازخورد",
]

# بررسی اینکه موضوع ایمیل با درخواست شغلی مرتبط است یا خیر
def is_job_application_related(subject: str) -> bool:
    # نادیده گرفتن ایمیل‌های مشاهده رزومه در بانک رزومه
    if "بانک رزومه" in subject:
        return False

    return any(
        keyword in subject
        for keyword in JOB_APPLICATION_KEYWORDS
    )


# استخراج اطلاعات شرکت، عنوان شغل و وضعیت درخواست از متن ایمیل
def extract_job_info(text: str):
    
    # حالت ۱: رد شدن درخواست
    rejected_pattern = (
        r"(?:^|\n)([^،\n]+?)\s*،?\s*"
        r"رزومه شما را برای موقعیت شغلی\s*"
        r"(.+?)\s*"
        r"(?:،\s*به دلیل\s*(.+?)\s*،)?\s*"
        r"انتخاب نکرد"
    )

    match = re.search(rejected_pattern, text, re.DOTALL)

    if match:
        return {
            "company": match.group(1).strip(),
            "job_title": match.group(2).strip(),
            "status": "rejected",
            "reason": match.group(3).strip() if match.group(3) else None
        }

    # حالت ۲: مشاهده رزومه توسط شرکت
    seen_pattern = (
        r"(?:^|\n)([^\n]+?)\s+رزومه(?:\s+ارسالی)?\s+شما(?:\s+را)?\s+برای\s+(?:موقعیت|فرصت)\s+شغلی\s+"
        r"(.+?)\s*(?:،\s*)?(?:را\s+)?(?:باز کرده و\s+)?مشاهده\s+(?:کرد|نمود)"
    )

    match = re.search(seen_pattern, text, re.DOTALL)

    if match:
        return {
            "company": match.group(1).strip(),
            "job_title": match.group(2).strip(),
            "status": "seen",
            "reason": None
        }

    # حالت ۳: قرار گرفتن درخواست در اولویت بررسی
    prioritized_pattern = (
        r"(?:^|\n)([^\n]+?)\s*،\s*درخواست شما برای آگهی\s+"
        r"(.+?)\s+را در اولویت بررسی قرار داد"
    )

    match = re.search(prioritized_pattern, text, re.DOTALL)

    if match:
        return {
            "company": match.group(1).strip(),
            "job_title": match.group(2).strip(),
            "status": "prioritized",
            "reason": None
        }

    # حالت ۴: قرار گرفتن درخواست در لیست ارزیابی اولیه
    initial_review_pattern = (
        r"(?:^|\n)([^،\n]+)،\s*درخواست شما برای موقعیت شغلی\s*"
        r"(.+?)\s+را در\s*«?لیست ارزیابی اولیه»?\s+قرار داد"
    )

    match = re.search(initial_review_pattern, text, re.DOTALL)
    
    if match:
        return {
            "company": match.group(1).strip(),
            "job_title": match.group(2).strip(),
            "status": "initial_review",
            "reason": None
        }

    # حالت ۵: موفقیت در بررسی اولیه
    preliminary_approved_pattern = r"شما برای فرصت شغلی\s+(.+?)\s+در شرکت\s+(.+?)\s*،\s*مراحل بررسی اولیه را با موفقیت پشت سر گذاشتید"
    
    match = re.search(preliminary_approved_pattern, text, re.DOTALL)
    
    if match:
        return {
            "company": match.group(2).strip(),
            "job_title": match.group(1).strip(),
            "status": "preliminary_approved",
            "reason": None
        }

    # حالت ۶: دریافت بازخورد از سازمان
    feedback_pattern = r"بازخورد\s+سازمان\s+(.+?)\s+بابت فرصت شغلی\s+(.+?)\s*\n"
    
    match = re.search(feedback_pattern, text, re.DOTALL)
    
    if match:
        return {
            "company": match.group(1).strip(),
            "job_title": match.group(2).strip(),
            "status": "rejected",
            "reason": None
        }

    return None



def resolve_redirect(url: str) -> str | None:
    """با دنبال کردن ریدایرکت‌های HTTP، آدرس نهایی لینک رو برمی‌گردونه."""
    try:
        response = requests.get(url, allow_redirects=True, timeout=30)
        return response.url
    except requests.RequestException:
        return None



def extract_job_link(links, job_title, page=None):
    normalized_title = normalize_text(job_title)

    job_link = next(
        (link for link in links if normalize_text(link["text"]) == normalized_title),
        None
    )

    if not job_link:
        return None

    parsed_url = urlparse(job_link["href"])
    params = parse_qs(parsed_url.query)
    lu = params.get("lu")

    try:
        if lu:
            decoded_url = base64.urlsafe_b64decode(
                lu[0]
            ).decode("utf-8", errors="replace")

            decoded_url = unquote(unquote(decoded_url))

        else:
            decoded_url = resolve_redirect(job_link["href"])

        match = re.search(r"/jobs/(\d+)", decoded_url or "")

        if match:
            return f"https://jobvision.ir/jobs/{match.group(1)}"

    except Exception as error:
        pass

    # روش جایگزین با Playwright
    if page:
        try:
            response = page.context.request.get(
                job_link["href"],
                timeout=30000
            )

            match = re.search(r"/jobs/(\d+)", response.url)

            if match:
                return f"https://jobvision.ir/jobs/{match.group(1)}"

        except Exception as error:
            pass

    return None


# یکسان‌سازی و پاک‌سازی نام شرکت برای ذخیره‌سازی
def normalize_company(name: str) -> str:

    # یکسان‌سازی حروف و فاصله‌ها
    name = normalize_text(name)
    name = name.replace("\u200c", " ")
    name = re.sub(r"\s+", " ", name).strip()

    # حذف عبارت «شرکت» از ابتدای نام
    name = re.sub(r"^شرکت\s+", "", name)

    return name