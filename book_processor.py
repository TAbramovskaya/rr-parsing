
import time

from urllib.parse import urlsplit
from html_parser import extract_chapter_text
from services.google_docs import save_chapter_to_google_docs
from pathlib import Path
from datetime import datetime

from config import (
    PAGE_LOAD_DELAY,
    WAITING_TIME_REFRESH,
    PAGE_TIMEOUT,
    DRY_RUN,
)

from chapters import (
    inspect_next_chapter,
    rent_free_chapter,
    open_rented_chapter,
    get_chapter_wait_time,
)
from services.downloader import save_page
from books_config_utils import save_books


def process_book(page, book, books):
    """Process a single book."""

    print("\n" + "=" * 50)
    print(f"Book: {book['name']} at {datetime.now():%H:%M:%S}")
    print("=" * 50)

    page.goto(
        book["url"],
        wait_until="domcontentloaded",
    )

    page.wait_for_timeout(PAGE_LOAD_DELAY)

    while True:
        wait_time = get_chapter_wait_time(page)

        if wait_time is None:
            print("Could not proceed with unknown availability status.")
            return None

        if wait_time == 0:
            print("Free chapter is available.")
            break

        if wait_time > 120:
            print(
                f"Waiting time is too long: {wait_time} seconds. "
                "Adjust the script start time."
            )
            return None

        print(
            f"Chapter is not available yet.\n"
            f"Waiting {WAITING_TIME_REFRESH} seconds before checking again."
        )

        time.sleep(WAITING_TIME_REFRESH)

        page.reload(
            wait_until="domcontentloaded",
            timeout=PAGE_TIMEOUT,
        )

        page.wait_for_timeout(PAGE_LOAD_DELAY)

    result = inspect_next_chapter(page)

    if result["status"] == "action_required":

        if DRY_RUN:
            print("DRY RUN: Rental skipped.")
            return None

        rented = rent_free_chapter(
            page,
            result["block"],
            result["chapter_title"],
        )

        if not rented:
            print("Free rental unavailable.")
            return None

        print("Waiting for the chapter opening page...")

        chapter_page = open_rented_chapter(page)

        page.wait_for_timeout(PAGE_LOAD_DELAY)

        new_href = urlsplit(chapter_page.url).path

        book["last_available_href"] = new_href
        save_books(books)

        print(f"Book configuration updated: new chapter href {book["last_available_href"]}.")

    elif result["status"] == 'rental_button_not_found':
        print("Rental button not found.")
        return None

    else:
        print("Page inspection failed to identify the available chapter.")
        return None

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

    text_file = html_file.with_suffix(".txt")

    text_file.write_text(
        chapter_text,
        encoding="utf-8",
    )

    return chapter_text


def upload_book_chapter(chapter_text, book, books):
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
        document_number=book["docs_document_number"]
    )

    print("Chapter uploaded successfully.")

    book["chapter_number"] = new_chapter_number

    save_books(books)
    print(f"Book configuration updated: new chapter number {book["chapter_number"]}.")


def check_availability(page, book):
    """Check the book rental status."""

    print("\n" + "=" * 50)
    print(f"Book: {book['name']}")
    print("=" * 50)

    page.goto(
        book["url"],
        wait_until="domcontentloaded",
    )

    page.wait_for_timeout(PAGE_LOAD_DELAY)

    return get_chapter_wait_time(page)

