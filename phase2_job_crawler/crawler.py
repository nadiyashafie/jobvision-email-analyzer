
import requests
from bs4 import BeautifulSoup
from database_reader import get_job_links

def fetch_job_page(url: str) -> str:
    """Fetch a job page and return its HTML content."""

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36"
        )
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=30
    )
    response.raise_for_status()

    return response.text


def extract_page_text(html: str) -> str:
    """Extract readable text from HTML."""

    soup = BeautifulSoup(html, "html.parser")

    for element in soup(["script", "style", "noscript", "svg"]):
        element.decompose()

    return soup.get_text(separator="\n", strip=True)






def extract_education_requirements(soup):
    specification = soup.select_one("app-job-specification")

    if not specification:
        return []

    requirements = []

    for item in specification.find_all("li"):
        text = item.get_text(" ", strip=True)

        if "مدرک تحصیلی" in text:
            requirements.append(text)

    return requirements

def extract_skills(soup):
    specification = soup.select_one("app-job-specification")

    if not specification:
        return []

    for strong in specification.select("strong"):
        title = strong.get_text(" ", strip=True)

        if "مهارت‌ها و توانمندی‌های مورد نیاز" in title:
            skills_list = strong.find_next("ul")

            if not skills_list:
                return []

            return [
                item.get_text(" ", strip=True)
                for item in skills_list.find_all("li", recursive=False)
            ]

    return []


if __name__ == "__main__":
    test_url = "https://jobvision.ir/jobs/1196108"

    try:
        html = fetch_job_page(test_url)
        soup = BeautifulSoup(html, "html.parser")

        # Extract company metadata
        metadata = extract_company_metadata(soup)

        for key, value in metadata.items():
            print(f"{key}: {value}\n")

        
        # Extract job description
        job_description = extract_job_description(soup)

        if job_description:
            print("\nJob Description / Responsibilities:\n")
            print(job_description)
        else:
            print("Job description not found.")

        
        # Extract education requirements
        education_requirements = extract_education_requirements(soup)

        print("\nEducation Requirements:\n")

        if education_requirements:
            for requirement in education_requirements:
                print(requirement)
        else:
            print("Education requirements not found.")

        
        # Extract skills
        skills = extract_skills(soup)

        print("\nRequired Skills:\n")

        if skills:
            for skill in skills:
                print(f"- {skill}")
        else:
            print("Skills not found.")


    except requests.RequestException as error:
        print(f"Failed to fetch page: {error}")
    