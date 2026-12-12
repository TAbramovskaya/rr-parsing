
import time

from playwright.sync_api import sync_playwright

from config import BOOK_PROCESS_DELAY
from browser import start_browser, close_browser
from book_processor import check_availability
from books_config_utils import load_books


def main():
    print("=" * 60)
    print("TEST BOOK AVAILABILITY")
    print("=" * 60)
    books = load_books()

    with sync_playwright() as playwright:
        context, page = start_browser(playwright)

        try:
            for book in books:
                try:
                    is_available = check_availability(page, book)
                    print(f'Availability status: {is_available}')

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
