
import os
import json
import time
import logging
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from utils import format_persian


env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(env_path)

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    max_retries=0
)


def match_skills(resume_data, job):

    # استخراج بخش‌های موردنیاز از رزومه
    resume_skills = {
        "courses": resume_data.get("courses"),
        "technical_skills": resume_data.get("technical_skills"),
        "work_experience": resume_data.get("work_experience"),
        "projects": resume_data.get("projects"),
        "summary": resume_data.get("summary")
    }

    job_skills = job["skills_requirements"]
    job_details = job["job_details"]
    job_responsibilities = None

    if len(job_details) >= 3:
        job_responsibilities = list(job_details.values())[2]

    # تبدیل اطلاعات به متن JSON برای ارسال به مدل
    resume_text = json.dumps(
        resume_skills,
        ensure_ascii=False
    )

    job_text = json.dumps(
        {
            "skills_requirements": job_skills,
            "job_responsibilities": job_responsibilities
        },
        ensure_ascii=False
    )

    prompt_path = Path(__file__).with_name("prompt.txt")
    prompt_template = prompt_path.read_text(encoding="utf-8")

    prompt = f"""
    {prompt_template}

    ### اطلاعات مهارتی رزومه:
    {resume_text}

    ### مهارت‌ها و توانمندی‌های موردنیاز آگهی:
    {job_text}
    """

    response = None

    for attempt in range(4):
        try:
            response = client.chat.completions.create(
                model="baidu/ernie-5.5-flash-preview",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=1000,
                timeout=60
            )
            break

        except Exception as error:
            logging.warning(format_persian(
                f"تلاش {attempt + 1} برای دریافت پاسخ از مدل ناموفق بود: "
                f"{type(error).__name__}: {error}"
            ))

            if attempt < 3:
                time.sleep(15 * (attempt + 1))

    if response is None:
        logging.error(format_persian("دریافت پاسخ از مدل پس از ۴ تلاش ناموفق بود."))
        return {"result": "error", "unmatched_skills": []}

    message = response.choices[0].message

    if not message or not message.content:
        logging.warning(format_persian(
            f"پاسخ مدل خالی است. "
            f"Finish reason: {response.choices[0].finish_reason}"
        ))
        return None

    result = message.content.strip()

    # حذف احتمالی کدبلاک Markdown
    if result.startswith("```"):
        result = result.replace("```json", "")
        result = result.replace("```", "").strip()

    try:
        result = json.loads(result)

    except json.JSONDecodeError as error:
        logging.warning(format_persian(f"پاسخ مدل JSON معتبر نیست: {error}"))
        return {"result": "error", "unmatched_skills": []}

    if result.get("result") not in ["match", "partial_match", "no_match"]:
        logging.warning(format_persian(
            f"مقدار result در پاسخ مدل نامعتبر است: {result.get('result')}"
        ))
        return {"result": "error", "unmatched_skills": []}

    return {
        "result": result["result"],
        "unmatched_skills": result.get("unmatched_skills", [])
    }
