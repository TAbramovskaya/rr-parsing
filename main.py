
import time
from datetime import datetime
import argparse

from playwright.sync_api import sync_playwright

from config import BOOK_PROCESS_DELAY
from services.browser import start_browser, close_browser
from book_processor import (
    process_book,
    parse_book_chapter,
    upload_book_chapter,
)
from books_config_utils import load_books


def main():
    print(f"\n{'=' * 50}")
    print(f"Script started: {datetime.now():%d.%m.%Y %H:%M:%S}")
    print(f"{'=' * 50}")

    books = load_books()

    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in background"
    )
    args = arg_parser.parse_args()


    with sync_playwright() as playwright:
        context, page = start_browser(playwright, headless=args.headless)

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
            close_browser(context)


if __name__ == "__main__":
    main()
