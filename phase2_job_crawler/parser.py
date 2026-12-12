from bs4 import NavigableString, Tag
from urllib.parse import urljoin


LONG_TEXT_START = "خدمات و محصولات"


def extract_company_metadata(soup):
    company_section = soup.select_one("app-job-detail-about-company")

    if not company_section:
        return {}, {}

    short_metadata = {}
    long_metadata = {}
    reached_long_section = False

    for label in company_section.select("label"):
        key = label.get_text(" ", strip=True)
        value_element = label.find_next_sibling("div")

        if not value_element:
            continue

        value = value_element.get_text(" ", strip=True)

        if key == LONG_TEXT_START:
            reached_long_section = True

        if reached_long_section:
            long_metadata[key] = value
        else:
            short_metadata[key] = value

    return short_metadata, long_metadata

def extract_company_page_url(soup):

    company_link = soup.select_one("a.yn_brand")

    if not company_link:
        return None

    return urljoin("https://jobvision.ir", company_link.get("href"))



def extract_job_description(soup):
    specification = soup.select_one("app-job-specification")

    if not specification:
        return ""

    for heading in specification.select("h2"):
        title = heading.get_text(" ", strip=True)

        if title == "شرح شغل و وظایف":
            content = heading.parent
            full_text = content.get_text("\n", strip=True)
            heading_text = heading.get_text(" ", strip=True)

            return full_text.replace(heading_text, "", 1).strip()

    return ""





def extract_job_requirements(soup):
    result = {
        "شاخص‌های کلیدی": [],
        "شرایط احراز": {}
    }

    # 1. Extract key employer indicators
    title = "شاخص های کلیدی از نظر کارفرما"

    heading = next(
        (
            h for h in soup.select("h2")
            if h.get_text(" ", strip=True) == title
        ),
        None
    )

    if heading:
        section = heading.find_parent("div", class_="jvt-w-full")

        if section:
            indicators = []

            for span in section.select("span"):
                text = span.get_text(" ", strip=True)

                if text and text not in indicators:
                    indicators.append(text)

            result["شاخص‌های کلیدی"] = indicators

    # 2. Extract structured job requirements
    heading = next(
        (
            h for h in soup.select("h2")
            if h.get_text(" ", strip=True) == "شرایط احراز شغل"
        ),
        None
    )

    if heading:
        section = heading.find_parent(
            lambda tag: tag.name == "div"
            and tag.select_one(".requirement-title")
        )

        if section:
            requirements = {}

            for title_element in section.select(".requirement-title"):
                title = title_element.get_text(" ", strip=True)

                row = title_element.find_parent(
                    lambda tag: tag.name == "div"
                    and tag.select_one(".requirement-value")
                )

                if not row:
                    continue

                value_element = row.select_one(".requirement-value")

                if not value_element:
                    continue

                tags = value_element.select("app-tag")

                if tags:
                    values = {}

                    for tag in tags:
                        name_element = tag.select_one(".tag-title")
                        value_tag = tag.select_one(".tag-value")

                        if name_element:
                            name = name_element.get_text(" ", strip=True)
                            value = (
                                value_tag.get_text(" ", strip=True)
                                if value_tag else ""
                            )

                            if name in values:
                                # این کلید قبلاً دیده شده - تبدیلش کن به لیست (یا بهش اضافه کن اگه قبلاً لیست بود)
                                if isinstance(values[name], list):
                                    values[name].append(value)
                                else:
                                    values[name] = [values[name], value]
                            else:
                                values[name] = value

                    requirements[title] = values

                else:
                    requirements[title] = value_element.get_text(
                        " ", strip=True
                    )

            result["شرایط احراز"] = requirements

    return result



def extract_sections_by_keywords(soup, keywords):
    keywords = keywords
    results = {}

    # Find a container that contains the job-description content.
    content = None

    for div in soup.select("div[dir='rtl']"):
        if any(
            keyword in div.get_text(" ", strip=True)
            for keyword in keywords
        ):
            content = div
            break

    if content is None:
        for div in soup.select("div.jvt-flex-1"):
            if any(
                keyword in div.get_text(" ", strip=True)
                for keyword in keywords
            ):
                content = div
                break

    if content is None:
        return results

    current_title = None
    current_items = []

    def save_section():
        if current_title and current_items:
            results[current_title] = current_items.copy()

    def is_structural_heading(text, require_colon=True):
        text = " ".join(text.split()).strip()
        if not text:
            return False
        if require_colon:
            return len(text) < 80 and text.endswith((":", "："))
        return len(text) < 80  # برای <strong> مستقل، همین که کوتاهه کافیه

    def start_section(text):
        nonlocal current_title, current_items

        save_section()
        text = " ".join(text.split()).strip(" :：")
        current_title = text if text else None
        current_items = []

    def add_item(text):
        text = " ".join(text.split()).strip()
        if current_title and text and text not in current_items:
            current_items.append(text)

    def process_children(parent):
        for child in parent.children:
            if isinstance(child, Tag):
                process(child)
            elif isinstance(child, NavigableString):
                text = str(child).strip()
                if text:
                    add_item(text)

    def process_br_separated_paragraph(p_tag):
        for br in p_tag.find_all("br"):
            br.replace_with("\n")
        text = p_tag.get_text()
        lines = [line.strip() for line in text.split("\n")]
        return [line for line in lines if line]

    def process(node):
        if not isinstance(node, Tag):
            return

        # A list item can itself be a section heading.
        if node.name == "li":
            strong = node.find("strong", recursive=False)

            if strong and is_structural_heading(strong.get_text(" ", strip=True)):
                start_section(strong.get_text(" ", strip=True))

                for child in node.children:
                    if child is strong:
                        continue
                    if isinstance(child, NavigableString):
                        add_item(str(child))
                    elif isinstance(child, Tag):
                        if child.name not in ("ul", "ol"):
                            add_item(child.get_text(" ", strip=True))
                return

            text = node.get_text(" ", strip=True)
            if is_structural_heading(text):
                start_section(text)
            else:
                add_item(text)
            return

        # Paragraph headings or regular paragraphs.
        if node.name == "p":
            if node.find("br"):
                lines = process_br_separated_paragraph(node)
                for line in lines:
                    if is_structural_heading(line):
                        start_section(line)
                    else:
                        add_item(line)
            else:
                strong = node.find("strong")
                full_text = node.get_text(" ", strip=True)
                strong_text = strong.get_text(" ", strip=True) if strong else ""

                # اگه <strong> کل محتوای <p> رو تشکیل میده (مثل <p><strong>شرح وظایف</strong></p>)
                if strong and strong_text == full_text:
                    if is_structural_heading(strong_text, require_colon=False):
                        start_section(strong_text)
                elif strong and is_structural_heading(strong_text):
                    start_section(strong_text)
                else:
                    if is_structural_heading(full_text):
                        start_section(full_text)
                    else:
                        add_item(full_text)
            return

        # Strong headings separated by <br>.
        if node.name == "strong":
            text = node.get_text(" ", strip=True)
            if is_structural_heading(text, require_colon=False):
                start_section(text)
            return

        # Process list items without duplicating their parent list text.
        if node.name in ("ul", "ol"):
            for child in node.children:
                if isinstance(child, Tag) and child.name == "li":
                    process(child)
            return

        # Fallback: recurse into children (tags and plain text both).
        process_children(node)

    process_children(content)
    save_section()

    # فیلتر نهایی: فقط section هایی که کلیدواژه‌ی مدنظرمون رو دارن نگه دار
    filtered_results = {
        title: items
        for title, items in results.items()
        if any(keyword in title for keyword in keywords)
    }

    return filtered_results


def extract_education(requirements: dict):
    return requirements.get("شرایط احراز", {}).get("تحصیلات", {})