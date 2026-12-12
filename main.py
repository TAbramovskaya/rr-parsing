
import time

from playwright.sync_api import sync_playwright

from config import BOOK_PROCESS_DELAY
from browser import start_browser, close_browser
from book_processor import (
    process_book,
    parse_book_chapter,
    upload_book_chapter,
)
from books_config_utils import load_books


def main():
    books = load_books()

    with sync_playwright() as playwright:
        context, page = start_browser(playwright)

        try:
            for book in books:
                try:
                    html_file = process_book(page, book, books)

                    if html_file is None:
                        continue

                    chapter_text = parse_book_chapter(html_file)

                    upload_book_chapter(chapter_text, book, books)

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
