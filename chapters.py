
import re

from urllib.parse import urljoin
from datetime import datetime
from playwright.sync_api import TimeoutError

from config import (
    CHAPTER_BLOCK_SELECTOR,
    READ_LINK_SELECTOR,
    RENT_BUTTON_NAME,
    READ_BUTTON_TEXT,
    CHAPTER_LINK_SUFFIX,
    RENTAL_SELECT_SELECTOR,
    FREE_RENTAL_OPTION_VALUE,
    FREE_RENTAL_BUTTON,
    PAGE_TIMEOUT,
    PAYMENT_HISTORY_TEXT,
    RENTAL_STATUS_ROW_HEADER,
    RENTAL_STATUS_AVAILABLE_MARKER,
    RENTAL_STATUS_WAIT_MARKER,
    HOURS_MARKER,
    MINUTES_MARKER,
    SECONDS_MARKER,
    TABLE_ROW_SELECTOR,
    TABLE_CELL_SELECTOR,
    TABLE_LINK_SELECTOR,
    ROW_ROLE_SELECTOR,
    ROWHEADER_ROLE_SELECTOR,
    CHAPTER_TITLE_SELECTOR,
    PROCESSED_CHAPTERS_FILE,
    EXPAND_MORE_BUTTON_TEXT,
    EXPAND_MORE_BUTTON_LOCATOR,
    PAGE_LOAD_DELAY,
)


def inspect_next_chapter(page):
    """Find and inspect the next chapter."""

    for attempt in range(2):
        chapter_blocks = page.locator(CHAPTER_BLOCK_SELECTOR)

        result = find_next_chapter(chapter_blocks)

        if result is not None:
            return result

        # Don't try to expand again after the second search.
        if attempt == 1:
            break

        print(f"Trying to find the expand button {datetime.now().strftime('%H:%M:%S')}.")

        more_button = page.locator(
            EXPAND_MORE_BUTTON_LOCATOR
        ).get_by_role(
            "button",
            name=EXPAND_MORE_BUTTON_TEXT,
            exact=True,
        )

        if more_button.count() == 0:
            break

        print("Loading more chapters...")
        more_button.click()

        page.wait_for_load_state("domcontentloaded")
        page.wait_for_timeout(PAGE_LOAD_DELAY)

    print("No suitable chapter found.")

    return {
        "status": "rental_button_not_found",
        "block": None,
        "chapter_title": None,
    }


def find_next_chapter(chapter_blocks):
    """Find the first suitable chapter in the given blocks."""

    print(f"Chapter blocks found: {chapter_blocks.count()}")

    for index in range(chapter_blocks.count()):
        block = chapter_blocks.nth(index)

        read_button = block.locator(READ_LINK_SELECTOR).filter(
            has_text=READ_BUTTON_TEXT
        )

        if read_button.count() > 0:
            continue

        rental_button = block.get_by_role(
            "button",
            name=RENT_BUTTON_NAME,
            exact=True,
        )

        chapter_title = (
            block.locator(CHAPTER_TITLE_SELECTOR)
            .text_content()
            .strip()
        )

        if is_chapter_processed(chapter_title):
            continue

        if rental_button.count() > 0:
            print(f"First rentable chapter found at position {index}.")

            return {
                "status": "action_required",
                "block": block,
                "chapter_title": chapter_title,
            }

    return None


def rent_free_chapter(page, chapter_block, chapter_title):
    """Rent a chapter only when the free waiting option is available."""

    rental_button = chapter_block.get_by_role(
        "button",
        name=RENT_BUTTON_NAME,
        exact=True,
    )

    rental_button.click()

    free_option = page.locator(
        f'{RENTAL_SELECT_SELECTOR} option[value="{FREE_RENTAL_OPTION_VALUE}"]'
    )

    try:
        free_option.wait_for(
            state="attached",
            timeout=PAGE_TIMEOUT,
        )
    except TimeoutError:
        print("Free rental option not found. Skipping.")
        return False

    free_button = page.get_by_role(
        "button",
        name=FREE_RENTAL_BUTTON,
        exact=True,
    )

    try:
        free_button.wait_for(
            state="visible",
            timeout=PAGE_TIMEOUT,
        )
    except TimeoutError:
        print("Free rental button not found.")
        return False

    free_button.click()

    print("Free rental confirmed.")
    write_processed_chapter(chapter_title)

    return True


def open_rented_chapter(page):
    """Open the rented chapter using the payment history link."""

    print("Waiting for the payment confirmation page...")

    payment_row = page.locator(TABLE_ROW_SELECTOR).filter(
        has=page.locator(TABLE_CELL_SELECTOR, has_text=PAYMENT_HISTORY_TEXT)
    )

    payment_row.wait_for(
        state="visible",
        timeout=PAGE_TIMEOUT,
    )

    chapter_link = payment_row.locator(TABLE_LINK_SELECTOR)

    chapter_link.wait_for(
        state="visible",
        timeout=PAGE_TIMEOUT,
    )

    if chapter_link.count() != 1:
        raise RuntimeError(
            f"Expected exactly one chapter link, "
            f"found {chapter_link.count()}."
        )

    href = chapter_link.get_attribute("href")

    if not href:
        raise RuntimeError("Chapter link has no href.")

    chapter_url = urljoin(page.url, href).rstrip("/") + CHAPTER_LINK_SUFFIX

    print(f"Rented chapter link found: {href}")
    print(f"Opening rented chapter: {chapter_url}")

    page.goto(
        chapter_url,
        wait_until="domcontentloaded",
        timeout=PAGE_TIMEOUT,
    )

    return page


def get_chapter_wait_time(page):
    """Check whether the book has a free chapter available."""

    book_status = page.locator(
        ROW_ROLE_SELECTOR
    ).filter(
        has=page.locator(ROWHEADER_ROLE_SELECTOR, has_text=RENTAL_STATUS_ROW_HEADER)
    )

    if book_status.count() == 0:
        print("Book availability status not found.")
        return None

    status_text = book_status.first.inner_text()

    if RENTAL_STATUS_AVAILABLE_MARKER in status_text:
        return 0

    if RENTAL_STATUS_WAIT_MARKER in status_text:
        return get_waiting_time(status_text)

    print(f"Unknown availability status: {status_text}")
    return None


def get_waiting_time(text):
    """Extract waiting time and return it in seconds."""

    hours = re.search(rf"(\d+){re.escape(HOURS_MARKER)}", text)
    minutes = re.search(rf"(\d+){re.escape(MINUTES_MARKER)}", text)
    seconds = re.search(rf"(\d+){re.escape(SECONDS_MARKER)}", text)

    total_seconds = (
        (int(hours.group(1)) * 3600 if hours else 0)
        + (int(minutes.group(1)) * 59 if minutes else 0)
        + (int(seconds.group(1)) if seconds else 0)
    )

    return total_seconds


def is_chapter_processed(chapter_title):
    if not PROCESSED_CHAPTERS_FILE.exists():
        return False

    processed_chapters = PROCESSED_CHAPTERS_FILE.read_text(
        encoding="utf-8"
    ).splitlines()

    return chapter_title in processed_chapters


def write_processed_chapter(chapter_title):
    with PROCESSED_CHAPTERS_FILE.open("a", encoding="utf-8") as file:
        file.write(f"{chapter_title}\n")
