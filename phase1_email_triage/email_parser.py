import base64
from bs4 import BeautifulSoup
import re



# تبدیل محتوای HTML ایمیل به متن ساده برای پردازش
def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator="\n", strip=True)



# استخراج متن و آدرس تمام لینک‌های موجود در HTML ایمیل
def extract_links(html: str):

    soup = BeautifulSoup(html, "html.parser")
    links = []

    # پیدا کردن تگ‌های لینک و استخراج متن و آدرس آن‌ها
    for a_tag in soup.find_all("a", href=True):
        text = a_tag.get_text(strip=True)
        href = a_tag["href"]

        links.append({"text": text, "href": href})

    return links

# یکسان‌سازی متن برای مقایسه دقیق‌تر رشته‌ها
def normalize_text(text: str) -> str:
    text = text.replace("ي", "ی").replace("ك", "ک")
    text = re.sub(r"\s+", " ", text)
    return text.strip()