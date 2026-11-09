import time
import requests


def fetch_job_page(url: str) -> str:
    """Fetch a job page and return its HTML content."""

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    for attempt in range(3):
        try:
            response = requests.get(
                url,
                headers=headers,
                timeout=(10, 60)
            )
            response.raise_for_status()
            return response.text

        except requests.RequestException:
            if attempt == 2:
                raise

            time.sleep(2 * (attempt + 1))