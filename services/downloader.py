
import re
from datetime import datetime

from config import (
    DOWNLOAD_DIR,
    DOWNLOAD_FORMAT,
    DOWNLOAD_FILENAME_TEMPLATE,
    DOWNLOAD_TIMESTAMP_FORMAT,
)


def save_page(page, book):
    """Save the current page as an HTML file in the book directory."""

    safe_name = re.sub(
        r'[\\/*?:"<>|]',
        "_",
        book["name"],
    )

    book_dir = DOWNLOAD_DIR / safe_name

    if not book_dir.is_dir():
        raise FileNotFoundError(
            f"Book directory does not exist: {book_dir}"
        )

    timestamp = datetime.now().strftime(
        DOWNLOAD_TIMESTAMP_FORMAT
    )

    filename = DOWNLOAD_FILENAME_TEMPLATE.format(
        name=safe_name,
        timestamp=timestamp,
        extension=DOWNLOAD_FORMAT,
    )

    file_path = book_dir / filename

    if DOWNLOAD_FORMAT != "html":
        raise ValueError(
            f"Unsupported download format: {DOWNLOAD_FORMAT}"
        )

    html_content = page.content()

    file_path.write_text(
        html_content,
        encoding="utf-8",
    )

    print(f"Saved: {file_path}")

    return file_path
