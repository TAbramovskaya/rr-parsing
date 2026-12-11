
from pathlib import Path
from bs4 import BeautifulSoup
from config import CHAPTER_END_MARKER


def extract_chapter_text(html_path):
    """Extract chapter paragraphs marked with user-select: none."""

    html_path = Path(html_path)

    if not html_path.is_file():
        raise FileNotFoundError(
            f"HTML file not found: {html_path}"
        )

    html_content = html_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html_content, "html.parser")

    paragraphs = []

    for paragraph in soup.find_all("p"):
        style = paragraph.get("style", "")

        style_properties = {}

        for declaration in style.split(";"):
            if ":" not in declaration:
                continue

            key, value = declaration.split(":", 1)
            style_properties[key.strip().lower()] = value.strip().lower()

        if style_properties.get("user-select") != "none":
            continue

        text = paragraph.get_text(separator="", strip=False).strip()

        if text:
            paragraphs.append(text)

    if not paragraphs:
        raise ValueError(
            f"No chapter paragraphs found in {html_path}"
        )

    chapter_text = "\n".join(paragraphs)

    chapter_text = chapter_text.strip(CHAPTER_END_MARKER).strip()

    print(f"Extracted paragraphs: {len(paragraphs)}")
    print(f"Extracted characters: {len(chapter_text)}")

    return chapter_text
