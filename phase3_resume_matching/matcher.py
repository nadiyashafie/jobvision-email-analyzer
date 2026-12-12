import re

def compare_experience(resume_experience, job_experience):

    if job_experience is None or resume_experience is None:
        return None

    if resume_experience >= job_experience:
        return "match"

    return "no_match"


def compare_age(resume_age, job_age):

    min_age = job_age.get("min")
    max_age = job_age.get("max")

    # اگر آگهی محدودیت سنی نداشته باشد
    if min_age is None and max_age is None:
        return None

    # بررسی حداقل سن
    if min_age is not None and resume_age < min_age:
        return "no_match"

    # بررسی حداکثر سن
    if max_age is not None and resume_age > max_age:
        return "no_match"

    return "match"


def compare_gender(resume_gender, job_gender):

    # اگر آگهی محدودیت جنسیتی نداشته باشد
    if job_gender == "any":
        return "match"

    # اگر جنسیت در آگهی مشخص نشده باشد
    if job_gender is None:
        return None

    # محدودیت قطعی جنسیت
    if job_gender == "female":
        return "match" if resume_gender == "زن" else "no_match"

    if job_gender == "male":
        return "match" if resume_gender == "مرد" else "no_match"

    # ترجیح کارفرما محدودیت قطعی نیست
    if job_gender in ["preferred_female", "preferred_male"]:
        return "match"

    return None


def compare_education(resume_education, job_education):

    if not job_education:
        return None

    degree_levels = {
        "کاردانی": 1,
        "کارشناسی": 2,
        "کارشناسی ارشد": 3,
        "دکترا": 4
    }

    level_mismatch = False

    for resume_degree in resume_education:

        resume_degree_name = resume_degree.get("degree")
        resume_field = resume_degree.get("field")
        resume_status = resume_degree.get("status")

        resume_level = degree_levels.get(resume_degree_name)

        if resume_level is None:
            continue

        for job_degree, job_fields in job_education.items():

            job_level = degree_levels.get(job_degree)

            if job_level is None:
                continue

            # تبدیل رشته تکی به لیست
            if isinstance(job_fields, str):
                job_fields = [job_fields]

            # مقایسه مستقیم عنوان رشته
            field_match = False

            for job_field in job_fields:
                if "/" in job_field:
                    job_field_parts = job_field.split("/")

                    if any(part.strip() in resume_field for part in job_field_parts):
                        field_match = True
                        break

                elif resume_field == job_field:
                    field_match = True
                    break

            if not field_match:
                continue

            # بررسی مقطع و وضعیت تحصیل
            if resume_level >= job_level:

                if resume_status == "پایان‌یافته":
                    return "match"

                if resume_status == "در حال تحصیل":
                    level_mismatch = True

    if level_mismatch:
        return "level_mismatch"

    return "no_match"


def compare_languages(resume_languages, job_languages):

    if not job_languages:
        return None

    language_levels = {
        "مقدماتی": 1,
        "پایین‌تر از متوسط": 2,
        "متوسط": 3,
        "بالاتر از متوسط": 4,
        "پیشرفته": 5,
        "در حد زبان مادری": 6
    }

    level_mismatch = False

    for job_language, job_level_text in job_languages.items():

        # حذف درصد از سطح زبان آگهی
        job_level_text = re.sub(
            r"\s*\d+\s*[%٪]?\s*$",
            "",
            job_level_text
        ).strip()

        job_level = language_levels.get(job_level_text)

        if job_level is None:
            continue

        for resume_language in resume_languages:

            resume_name = resume_language.get("name")
            resume_level = language_levels.get(
                resume_language.get("level")
            )

            # بررسی عنوان زبان
            if resume_name != job_language:
                continue

            if resume_level is None:
                continue

            # بررسی سطح زبان
            if resume_level >= job_level:
                return "match"

            level_mismatch = True

    if level_mismatch:
        return "level_mismatch"

    return "no_match"



def compare_software(resume_software, job_software):

    if not job_software:
        return None, []

    software_levels = {
        "مقدماتی": 1,
        "متوسط": 2,
        "پیشرفته": 3
    }

    level_mismatch = False
    missing_software = []
    unmatched_software = []

    for job_software_name, job_level_name in job_software.items():

        job_level = software_levels.get(job_level_name)

        if job_level is None:
            continue

        resume_software_level = None

        for resume_software_item in resume_software:

            if resume_software_item.get("name") == job_software_name:
                resume_software_level = software_levels.get(
                    resume_software_item.get("level")
                )
                break

        # نرم‌افزار در رزومه وجود ندارد
        if resume_software_level is None:
            missing_software.append(job_software_name)

            unmatched_software.append({
                "name": job_software_name,
                "required_level": job_level_name
            })
            continue

        # سطح رزومه پایین‌تر از نیاز آگهی است
        if resume_software_level < job_level:
            level_mismatch = True

            unmatched_software.append({
                "name": job_software_name,
                "required_level": job_level_name
            })

    if missing_software:
        result = "no_match"

    elif level_mismatch:
        result = "level_mismatch"

    else:
        result = "match"

    return result, unmatched_software


def match_resume_to_jobs(resume_data, normalized_jobs):

    results = []

    resume_experience = resume_data.get("total_experience")
    resume_age = resume_data.get("personal_info", {}).get("age")
    resume_gender = resume_data.get("personal_info", {}).get("gender")
    for job in normalized_jobs:

        # مقایسه سابقه کاری
        experience_result = compare_experience(
            resume_experience,
            job.get("experience")
        )

        # مقایسه سن
        age_result = compare_age(
            resume_age,
            job.get("age", {})
        )

        gender_result = compare_gender(
            resume_gender,
            job.get("gender")
        )

        education_result = compare_education(
            resume_data.get("education", []),
            job.get("education", {})
        )
        language_result = compare_languages(
            resume_data.get("languages", []),
            job.get("languages", {})
        )
        software_result, unmatched_software = compare_software(
            resume_data.get("software_skills", []),
            job.get("software", {})
        )

        rejection_details = []

        if education_result == "no_match":
            rejection_details.append("عدم تطابق تحصیلات")

        if education_result == "level_mismatch":
            rejection_details.append("سطح تحصیلات پایین‌تر از سطح موردنیاز آگهی")

        if language_result == "no_match":
            rejection_details.append("عدم تطابق زبان خارجی")

        elif language_result == "level_mismatch":
            rejection_details.append("سطح زبان پایین‌تر از سطح موردنیاز آگهی")

        if experience_result == "no_match":
            rejection_details.append("عدم تطابق سابقه کاری")

        if age_result == "no_match":
            rejection_details.append("عدم تطابق سن")

        if gender_result == "no_match":
            rejection_details.append("عدم تطابق جنسیت")

        rejection_details.extend(unmatched_software)


        results.append({
            "company": job.get("company"),
            "job_link": job.get("job_link"),
            "experience": experience_result,
            "age": age_result,
            "gender": gender_result,
            "education": education_result,
            "languages": language_result,
            "software": software_result,
            "unmatched_software": unmatched_software,
            "rejection_details": rejection_details
            })

    return results




