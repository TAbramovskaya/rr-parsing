
import re

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from urllib.parse import urljoin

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
    BASE_URL,
    RENTAL_STATUS_ROW_HEADER,
    RENTAL_STATUS_AVAILABLE_MARKER,
    RENTAL_STATUS_WAIT_MARKER,
    HOURS_MARKER,
    MINUTES_MARKER,
    SECONDS_MARKER,
)


def inspect_next_chapter(page, href):
    """Find and inspect the next chapter."""

    chapter_blocks = page.locator(CHAPTER_BLOCK_SELECTOR)

    for index in range(chapter_blocks.count()):
        block = chapter_blocks.nth(index)

        read_button = block.locator("a").filter(
            has_text=READ_BUTTON_TEXT
        )

        if read_button.count() > 0:
            continue

        view_link = block.locator(
            f'{READ_LINK_SELECTOR}[href$="{CHAPTER_LINK_SUFFIX}"]'
        ).filter(has_text=READ_BUTTON_TEXT)

        if view_link.count() > 0:
            return {
                "status": "available",
                "href": view_link.first.get_attribute("href"),
                "block": block,
            }

        rental_button = block.get_by_role(
            "button",
            name=RENT_BUTTON_NAME,
            exact=True,
        )

        if rental_button.count() > 0:
            print(f"First rentable chapter found at position {index}.")

            return {
                "status": "action_required",
                "href": None,
                "block": block,
            }

    print("No suitable chapter found.")
    print(f"Chapter blocks found: {chapter_blocks.count()}")

    return None



def rent_free_chapter(page, chapter_block):
    """Rent a chapter only when the free waiting option is available."""

    rental_button = chapter_block.get_by_role(
        "button",
        name=RENT_BUTTON_NAME,
        exact=True,
    )

    if rental_button.count() == 0:
        print("Rental button not found.")
        return False

    rental_button.click()

    page.wait_for_timeout(1000)

    free_option = page.locator(
        f'{RENTAL_SELECT_SELECTOR} option[value="{FREE_RENTAL_OPTION_VALUE}"]'
    )

    if free_option.count() == 0:
        print("Free rental option not found. Skipping.")
        return False

    free_button = page.get_by_role(
        "button",
        name=FREE_RENTAL_BUTTON,
        exact=True,
    )

    if free_button.count() == 0:
        print("Free rental button not found.")
        return False

    free_button.click()

    print("Free rental confirmed.")

    return True


def open_rented_chapter(page):
    """Open the rented chapter using the payment history link."""

    print("Waiting for the payment confirmation page...")

    payment_row = page.locator("tr").filter(
        has=page.locator("th", has_text=PAYMENT_HISTORY_TEXT)
    )

    payment_row.wait_for(
        state="visible",
        timeout=PAGE_TIMEOUT,
    )

    chapter_link = payment_row.locator("td a")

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

    chapter_url = urljoin(page.url, href).rstrip("/") + "/view"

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
        '[role="row"]'
    ).filter(
        has=page.locator('[role="rowheader"]', has_text=RENTAL_STATUS_ROW_HEADER)
    )

    if book_status.count() == 0:
        print("Book availability status not found.")
        return False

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
        + (int(minutes.group(1)) * 60 if minutes else 0)
        + (int(seconds.group(1)) if seconds else 0)
    )

    return total_seconds