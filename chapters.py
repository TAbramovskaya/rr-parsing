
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
)


def find_next_chapter(page, href):
    """Find and return the first rentable chapter block and its index."""
    chapter_blocks = page.locator(CHAPTER_BLOCK_SELECTOR)

    for index in range(chapter_blocks.count()):
        block = chapter_blocks.nth(index)

        read_button = block.locator("a").filter(
            has_text=READ_BUTTON_TEXT
        )

        if read_button.count() > 0:
            continue

        rent_button = block.get_by_role(
            "button",
            name=RENT_BUTTON_NAME,
            exact=True,
        )

        if rent_button.count() > 0:
            print(f"First rentable chapter found at position {index}.")
            return block

    print("No rentable chapter found.")
    print(f"Chapter blocks found: {chapter_blocks.count()}")

    return None


def inspect_next_chapter(page, href):
    """Inspect the next chapter availability."""

    block = find_next_chapter(page, href)

    if block is None:
        return None

    view_link = block.locator(
        f'{READ_LINK_SELECTOR}[href$="{CHAPTER_LINK_SUFFIX}"]'
    ).filter(has_text=READ_BUTTON_TEXT)

    if view_link.count() > 0:
        return {
            "status": "available",
            "href": view_link.first.get_attribute("href"),
        }

    rental_button = block.get_by_role(
        "button",
        name=RENT_BUTTON_NAME,
        exact=True,
    )

    if rental_button.count() > 0:
        return {
            "status": "action_required",
            "href": None,
        }

    return {
        "status": "unknown",
        "href": None,
    }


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
