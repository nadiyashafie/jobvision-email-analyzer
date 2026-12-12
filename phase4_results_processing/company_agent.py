
import os
import json
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(env_path)

PROMPTS_DIR = Path(__file__).parent / "prompts"


client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    max_retries=0
)


def find_official_website(company_name, search_results):

    if not search_results:
        return {"website_url": None}

    search_text = json.dumps(
        search_results,
        ensure_ascii=False
    )

    prompt_path = PROMPTS_DIR / "website_prompt.txt"
    prompt_template = prompt_path.read_text(encoding="utf-8")

    prompt = f"""
    {prompt_template}

    ### نام شرکت:
    {company_name}

    ### نتایج جست‌وجو:
    {search_text}
    """

    response = None

    for attempt in range(4):
        try:
            response = client.chat.completions.create(
                model="baidu/ernie-5.5-flash-preview",
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=300,
                timeout=60
            )
            break

        except Exception:
            if attempt < 3:
                time.sleep(15 * (attempt + 1))

    if response is None:
        return {"website_url": None}

    message = response.choices[0].message

    if not message or not message.content:
        return {"website_url": None}

    result = message.content.strip()

    if result.startswith("```"):
        result = result.replace("```json", "")
        result = result.replace("```", "").strip()

    try:
        result = json.loads(result)

    except json.JSONDecodeError:
        return {"website_url": None}

    if not isinstance(result, dict):
        return {"website_url": None}

    website_url = result.get("website_url")

    if website_url is not None and not isinstance(website_url, str):
        return {"website_url": None}

    return {
        "website_url": website_url
    }



def find_official_linkedin(company_name, website_url, search_results):

    if not search_results:
        return {"linkedin_url": None}

    search_text = json.dumps(
        search_results,
        ensure_ascii=False
    )

    prompt_path = PROMPTS_DIR / "linkedin_prompt.txt"
    prompt_template = prompt_path.read_text(encoding="utf-8")

    prompt = f"""
    {prompt_template}

    ### نام شرکت:
    {company_name}

    ### وب‌سایت رسمی شرکت:
    {website_url}

    ### نتایج جست‌وجو:
    {search_text}
    """

    response = None

    for attempt in range(4):
        try:
            response = client.chat.completions.create(
                model="baidu/ernie-5.5-flash-preview",
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=300,
                timeout=60
            )
            break

        except Exception:
            if attempt < 3:
                time.sleep(15 * (attempt + 1))

    if response is None:
        return {"linkedin_url": None}

    message = response.choices[0].message

    if not message or not message.content:
        return {"linkedin_url": None}

    result = message.content.strip()

    if result.startswith("```"):
        result = result.replace("```json", "")
        result = result.replace("```", "").strip()

    try:
        result = json.loads(result)

    except json.JSONDecodeError:
        return {"linkedin_url": None}

    if not isinstance(result, dict):
        return {"linkedin_url": None}

    linkedin_url = result.get("linkedin_url")

    if linkedin_url is not None and not isinstance(linkedin_url, str):
        return {"linkedin_url": None}

    return {
        "linkedin_url": linkedin_url
    }



def extract_company_address(
    address_tag_results=None,
    keyword_results=None,
    footer_text=None
):

    if footer_text is not None:
        address_text = footer_text
        prompt_filename = "footer_address_prompt.txt"

    else:
        address_text = json.dumps(
            {
                "address_tag_results": address_tag_results,
                "keyword_results": keyword_results
            },
            ensure_ascii=False
        )
        prompt_filename = "address_prompt.txt"

    prompt_path = PROMPTS_DIR / prompt_filename
    prompt_template = prompt_path.read_text(encoding="utf-8")

    prompt = f"""
    {prompt_template}

    ### متن‌های استخراج‌شده از وب‌سایت شرکت:
    {address_text}
    """

    response = None

    for attempt in range(4):
        try:
            response = client.chat.completions.create(
                model="baidu/ernie-5.5-flash-preview",
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500,
                timeout=60
            )
            break

        except Exception:
            if attempt < 3:
                time.sleep(15 * (attempt + 1))

    if response is None:
        return {"address": None}

    message = response.choices[0].message

    if not message or not message.content:
        return {"address": None}

    result = message.content.strip()

    if result.startswith("```"):
        result = result.replace("```json", "")
        result = result.replace("```", "").strip()

    try:
        result = json.loads(result)

    except json.JSONDecodeError:
        return {"address": None}

    if not isinstance(result, dict):
        return {"address": None}

    address = result.get("address")

    if address is not None and not isinstance(address, list):
        return {"address": None}

    return {
        "address": address
    }


def extract_company_phone(phone_tag_results=None):

    phone_text = json.dumps(
        {
            "phone_tag_results": phone_tag_results
        },
        ensure_ascii=False
    )

    prompt_path = PROMPTS_DIR / "phone_prompt.txt"
    prompt_template = prompt_path.read_text(encoding="utf-8")

    prompt = f"""
    {prompt_template}

    ### متن‌های استخراج‌شده از وب‌سایت شرکت:
    {phone_text}
    """

    response = None

    for attempt in range(4):
        try:
            response = client.chat.completions.create(
                model="baidu/ernie-5.5-flash-preview",
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=500,
                timeout=60
            )
            break

        except Exception:
            if attempt < 3:
                time.sleep(15 * (attempt + 1))

    if response is None:
        return {"phone": None}

    message = response.choices[0].message

    if not message or not message.content:
        return {"phone": None}

    result = message.content.strip()

    if result.startswith("```"):
        result = result.replace("```json", "")
        result = result.replace("```", "").strip()

    try:
        result = json.loads(result)

    except json.JSONDecodeError:
        return {"phone": None}

    if not isinstance(result, dict):
        return {"phone": None}

    phone = result.get("phone")

    if phone is not None and not isinstance(phone, list):
        return {"phone": None}

    return {
        "phone": phone
    }
