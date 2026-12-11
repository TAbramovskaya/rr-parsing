
from urllib.parse import urlsplit
from html_parser import extract_chapter_text
from google_docs import save_chapter_to_google_docs
from pathlib import Path

from config import (
    BASE_URL,
    PAGE_LOAD_DELAY,
    PAGE_TIMEOUT,
    CHAPTER_LINK_SUFFIX,
    DRY_RUN,
)
from chapters import (
    inspect_next_chapter,
    rent_free_chapter,
    open_rented_chapter,
)
from downloader import save_page
from books_config import save_books


def process_book(page, book, books):
    """Process a single book."""

    print("\n" + "=" * 50)
    print(f"Book: {book['name']}")
    print("=" * 50)

    page.goto(
        book["url"],
        wait_until="domcontentloaded",
    )

    page.wait_for_timeout(PAGE_LOAD_DELAY)

    result = inspect_next_chapter(
        page,
        book["last_available_href"],
    )

    if result is None:
        print("Could not identify the next chapter.")
        return

    chapter_page = page

    if result["status"] == "action_required":

        if DRY_RUN:
            print("DRY RUN: Rental skipped.")
            return

        rented = rent_free_chapter(
            page,
            result["block"],
        )

        if not rented:
            print("Free rental unavailable.")
            return

        print("Waiting for the chapter opening page...")

        chapter_page = open_rented_chapter(page)

        page.wait_for_timeout(PAGE_LOAD_DELAY)

        new_href = urlsplit(chapter_page.url).path

        if not new_href.endswith(CHAPTER_LINK_SUFFIX):
            print("Unexpected chapter URL.")
            print(f"Current URL: {chapter_page.url}")
            return

        print(f"New chapter URL: {new_href}")

        book["last_available_href"] = new_href
        save_books(books)

        print(f"Book configuration updated: new chapter href {book["last_available_href"]}.")

    elif result["status"] == "available":

        chapter_url = BASE_URL.rstrip("/") + result["href"]

        print("Opening available chapter.")

        page.goto(
            chapter_url,
            wait_until="domcontentloaded",
            timeout=PAGE_TIMEOUT,
        )

        page.wait_for_timeout(PAGE_LOAD_DELAY)

    else:
        print("Chapter is not available.")
        return

    html_file = save_page(chapter_page, book)

    return html_file


def parse_book_chapter(html_file):
    """Parse saved HTML chapter and save extracted text."""

    if html_file is None:
        return None

    html_file = Path(html_file)

    print("\nParsing saved chapter...")

    chapter_text = extract_chapter_text(html_file)

    if not chapter_text.strip():
        raise ValueError("Extracted chapter text is empty.")

    return chapter_text


def upload_book_chapter(book, chapter_text):
    """Upload parsed chapter to Google Docs."""

    if not chapter_text or not chapter_text.strip():
        raise ValueError("Chapter text is empty.")

    new_chapter_number = book["chapter_number"] + 1

    chapter_text = str(new_chapter_number) + "\n\n" + chapter_text

    print("\nUploading chapter to Google Docs...")

    save_chapter_to_google_docs(
        book_name=book["name"],
        short_name=book["short_name"],
        chapter_number=new_chapter_number,
        chapter_text=chapter_text,
    )

    print("Chapter uploaded successfully.")

    book["chapter_number"] = new_chapter_number

    print(f"Book configuration updated: new chapter number {book["chapter_number"]}.")
