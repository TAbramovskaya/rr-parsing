
import time

from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from config import (
    BASE_URL,
    PAGE_LOAD_DELAY,
    PAGE_TIMEOUT,
    CHAPTER_LINK_SUFFIX,
    DRY_RUN,
    BOOK_PROCESS_DELAY,
)
from browser import start_browser, close_browser
from chapters import (
    find_next_chapter,
    inspect_next_chapter,
    rent_free_chapter,
    open_rented_chapter,
)
from downloader import save_page
from books_config import load_books, save_books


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

        chapter_block = find_next_chapter(
            page,
            book["last_available_href"],
        )

        if chapter_block is None:
            return

        rented = rent_free_chapter(
            page,
            chapter_block,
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

        print("Book configuration updated.")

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

    save_page(chapter_page, book)


def main():
    books = load_books()

    with sync_playwright() as playwright:
        context, page = start_browser(playwright)

        try:
            for book in books:
                try:
                    process_book(page, book, books)

                except Exception as error:
                    print(
                        f"Error processing {book['name']}: {error}"
                    )

                finally:
                    time.sleep(BOOK_PROCESS_DELAY)

        finally:
            input("\nPress Enter to close browser...")
            close_browser(context)


if __name__ == "__main__":
    main()
