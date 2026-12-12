
import re


def normalize_text(text):
    """Normalize extracted PDF text."""
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = re.sub(r"\u200c", "‌", text)
    text = text.replace("ب التر", "بالاتر")
    return text

def to_en_digits(s):
    return s.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))

def extract_personal_info(text):
    """Extract personal information."""

    info = {}

    patterns = {
        "email": r"[\w.-]+@[\w.-]+\.\w+",
        "phone": r"تلفن\s*[:：]?\s*([0-9۰-۹]+)",
        "mobile": r"موبایل\s*[:：]?\s*([0-9۰-۹]+)",
        "age": r"سن\s*[:：]?\s*سال?\s*([0-9۰-۹]+)",
        "gender": r"جنسیت\s*[:：]?\s*(زن|مرد)",
        "province": r"استان محل سکونت\s*[:：]?\s*(.+)",
        "city": r"شهر محل سکونت\s*[:：]?\s*(.+)",
        "marital_status": r"وضعیت تاهل\s*[:：]?\s*(.+)",
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, text)

        if match:
            value = match.group(1) if match.lastindex else match.group(0)

            if key in ["age", "phone", "mobile"]:
                value = to_en_digits(value)

            if key == "age":
                value = int(value)
            else:
                value = value.strip()

            info[key] = value

    return info


def extract_total_experience(text):
    """Extract total work experience."""

    pattern = (
        r"میزان سابقه کاری\s*[:：]?\s*"
        r"(?:([0-9۰-۹٠-٩]+(?:[.٫][0-9۰-۹٠-٩]+)?)\s*سال|"
        r"سال\s*([0-9۰-۹٠-٩]+(?:[.٫][0-9۰-۹٠-٩]+)?))"
    )

    match = re.search(pattern, text)

    if match:
        experience = match.group(1) or match.group(2)
        experience = to_en_digits(experience).replace("٫", ".")

        return float(experience) if "." in experience else int(experience)

    return None

SECTION_TITLES = {
    "work_experience": "سوابق شغلی",
    "education": "سوابق تحصیلی",
    "courses": "دوره‌های آموزشی",
    "languages": "زبان‌های خارجی",
    "software_skills": "نرم افزارها",
    "technical_skills": "مهارت‌های تکمیلی",
    "projects": "پروژه‌ها و تجربیات آکادمیک",
    "summary": "درباره‌ی من",
    "awards" : "جوایز و افتخارات",
    "books": "کتاب‌ها و مق الت",
    "volunteer": "فعالیت های داوطلبانه"
}
def extract_sections(text):
    """Split resume text into separate sections."""

    sections = {
        key: ""
        for key in SECTION_TITLES
    }

    found_sections = []

    # پیدا کردن موقعیت تیترها
    for key, title in SECTION_TITLES.items():
        position = text.find(title)

        if position != -1:
            found_sections.append({
                "key": key,
                "start": position,
                "end": position + len(title)
            })

    # مرتب‌سازی براساس موقعیت در متن
    found_sections.sort(key=lambda x: x["start"])

    # استخراج متن زیر هر تیتر تا تیتر بعدی
    for i, section in enumerate(found_sections):

        start = section["end"]

        end = (
            found_sections[i + 1]["start"]
            if i + 1 < len(found_sections)
            else len(text)
        )

        sections[section["key"]] = text[start:end].strip()

    return sections


def extract_education(text):
    """Extract education records from the education section."""

    education = []

    pattern = (
        r"(.+?)\s*-\s*"
        r"(کاردانی|کارشناسی\s+ارشد|کارشناسی|دکترا)"
        r"\s*([0-9۰-۹]{4})\s*-\s*"
        r"([0-9۰-۹]{4}|در حال تحصیل)"
    )

    matches = list(re.finditer(pattern, text))

    for match in matches:

        field, degree, start, end = match.groups()

        # اصلاح ترتیب رشته و گرایش
        field_parts = [
            part.strip()
            for part in field.split("-")
            if part.strip()
        ]

        field = " - ".join(reversed(field_parts))

        item = {
            "degree": degree.strip(),
            "field": field,
            "status": "در حال تحصیل" if "در حال تحصیل" in end else "پایان‌یافته"
        }

        # استخراج معدل همان مقطع
        block_start = match.end()

        next_match = next(
            (
                m for m in matches
                if m.start() > match.start()
            ),
            None
        )

        block_end = next_match.start() if next_match else len(text)

        education_block = text[block_start:block_end]

        gpa_match = re.search(
            r"([0-9۰-۹]+(?:[.٫][0-9۰-۹]+)?)\s*[:：]?\s*معدل",
            education_block
        )

        if gpa_match:
            gpa = to_en_digits(gpa_match.group(1))
            item["gpa"] = float(gpa.replace("٫", "."))

        education.append(item)

    return education



def extract_work_experience(text):
    """Extract work experience records from the work experience section."""

    work_experience = []

    # پیدا کردن شروع هر سابقه شغلی
    pattern = r"(?m)^(.+?)\s*\)\s*.*?[0-9۰-۹]{4}"
    matches = list(re.finditer(pattern, text))

    for i, match in enumerate(matches):

        # تعیین محدوده اطلاعات همین سابقه
        block_start = match.start()

        if i + 1 < len(matches):
            block_end = matches[i + 1].start()
        else:
            block_end = len(text)

        job_block = text[block_start:block_end]

        job_lines = [
            line.strip()
            for line in job_block.splitlines()
            if line.strip()
        ]

        if len(job_lines) < 2:
            continue

        # عنوان شغلی
        job_title = re.split(r"\)", job_lines[0], maxsplit=1)[0].strip()

        # نام شرکت
        organization_parts = job_lines[1].split()

        if organization_parts[0] == "شرکت":
            organization = " ".join(organization_parts[:2])
        else:
            organization = organization_parts[0]

        # شرح شغل
        job_description = " ".join(job_lines[2:])

        item = {
            "job_title": job_title,
            "organization": organization,
            "job_description": job_description
        }

        work_experience.append(item)

    return work_experience


def extract_levels(text):
    """Extract names and levels from a section."""

    pattern = (
        r"(?m)^(مقدماتی|پایین\s*تر از متوسط|متوسط|"
        r"بالاتر از متوسط|پیشرفته|در حد زبان مادری)"
        r"\s*\|\s*(.+)$"
    )

    return [
        {
            "name": name.strip(),
            "level": re.sub(r"\s+", " ", level).strip()
        }
        for level, name in re.findall(pattern, text)
    ]



def extract_courses(text):
    """Extract courses from the courses section."""

    courses = []

    lines = text.splitlines()

    for line in lines:

        line = line.strip()

        # حذف خطوط مربوط به سال و مدت دوره
        if not line or re.search(r"[0-9۰-۹]{4}", line):
            continue

        courses.append(line)

    return courses

def extract_technical_skills(text):
    """Extract technical skills from the technical skills section."""
    return re.sub(r"\s+", " ", text).strip()

def extract_awards(text):
    """Extract awards from the awards section."""

    awards = []

    for line in text.splitlines():
        award = line.strip()

        if not award:
            continue

        # حذف سال ابتدای عنوان جایزه
        award = re.sub(r"^[0-9۰-۹]{4}\s*", "", award)

        if award:
            awards.append(award)

    return awards


def extract_projects(text):
    """Extract raw projects section."""
    return re.sub(r"\s+", " ", text).strip()


def extract_summary(text):
    """Extract summary from the resume."""
    summary = re.sub(r"\s+", " ", text).strip()
    return summary


def parse_resume(text):
    """Convert raw resume text into structured data."""

    text = normalize_text(text)
    sections = extract_sections(text)
    resume = {
        "personal_info": extract_personal_info(text),
        "total_experience": extract_total_experience(text),
        "education": extract_education(sections["education"]),
        "courses": extract_courses(sections["courses"]),
        "languages": extract_levels(sections["languages"]),
        "software_skills": extract_levels(sections["software_skills"]),
        "technical_skills": extract_technical_skills(sections["technical_skills"]),
        "work_experience": extract_work_experience(sections["work_experience"]),
        "awards": extract_awards(sections["awards"]),
        "projects": extract_projects(sections["projects"]),
        "summary": extract_summary(sections["summary"])
    }
    return resume