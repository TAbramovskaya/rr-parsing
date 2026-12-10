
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
    RENTED_CHAPTER_OPEN_BUTTON,
    PAGE_TIMEOUT,
)


def find_chapter_block(page, href):
    """Find a chapter block by its reading URL."""

    chapter_blocks = page.locator(CHAPTER_BLOCK_SELECTOR)

    for index in range(chapter_blocks.count()):
        block = chapter_blocks.nth(index)

        links = block.locator("a[href]")

        for link_index in range(links.count()):
            link = links.nth(link_index)

            if link.get_attribute("href") == href:
                print(f"Reference chapter found at position {index}.")
                return index, chapter_blocks

    print(f"Reference chapter not found: {href}")
    print(f"Chapter blocks found: {chapter_blocks.count()}")

    return None, chapter_blocks


def find_next_chapter(page, href):
    """Find the chapter immediately following the reference chapter."""

    index, chapter_blocks = find_chapter_block(page, href)

    if index is None:
        return None

    next_index = index + 1

    if next_index >= chapter_blocks.count():
        print("Next chapter block not found.")
        return None

    next_block = chapter_blocks.nth(next_index)

    print(f"Next chapter found at position {next_index}.")

    return next_block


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


def wait_for_available_chapter(page, href, timeout):
    """Wait for the newly available chapter link."""

    block = find_next_chapter(page, href)

    if block is None:
        return None

    view_link = block.locator(
        f'{READ_LINK_SELECTOR}[href$="{CHAPTER_LINK_SUFFIX}"]'
    ).filter(has_text=READ_BUTTON_TEXT)

    try:
        view_link.first.wait_for(
            state="attached",
            timeout=timeout,
        )

        return view_link.first.get_attribute("href")

    except Exception:
        print("New chapter link was not found.")
        return None



def open_rented_chapter(page):
    """Open the newly rented chapter using the order link or reader button."""

    order_page = page
    context = page.context

    rented_link = page.locator(
        'a[href^="/books/"]'
    ).filter(
        has_text="(대여)"
    )

    if rented_link.count() == 1:
        href = rented_link.get_attribute("href")

        print(f"Rented chapter link found: {href}")
        print("Trying to open the chapter using the order link...")

        rented_url = urljoin(page.url, href)

        try:
            page.goto(
                rented_url,
                wait_until="domcontentloaded",
                timeout=PAGE_TIMEOUT,
            )

            if page.url.split("?")[0].endswith("/view"):
                print("Chapter opened using the rented chapter link.")
                return page

            print(f"Link did not open the reader: {page.url}")

        except Exception as error:
            print(f"Could not open rented chapter link: {error}")

        if page.url != order_page.url:
            page.goto(
                order_page.url,
                wait_until="domcontentloaded",
                timeout=PAGE_TIMEOUT,
            )

    else:
        print(
            f"Rented chapter link count: {rented_link.count()}. "
            "Using the reader button."
        )

    print("Trying the web reader button...")

    button = page.get_by_role(
        "button",
        name=RENTED_CHAPTER_OPEN_BUTTON,
        exact=True,
    )

    button.wait_for(
        state="visible",
        timeout=PAGE_TIMEOUT,
    )

    if button.count() != 1:
        raise RuntimeError(
            f"Expected exactly one web reader button, found {button.count()}."
        )

    existing_pages = list(context.pages)

    button.click()

    try:
        page.wait_for_url(
            lambda url: url.split("?")[0].endswith("/view"),
            timeout=5000,
        )

        print(f"Chapter opened in current tab: {page.url}")
        return page

    except PlaywrightTimeoutError:
        pass

    for candidate in context.pages:
        if candidate in existing_pages:
            continue

        try:
            candidate.wait_for_url(
                lambda url: url.split("?")[0].endswith("/view"),
                timeout=PAGE_TIMEOUT,
            )

            print(f"Chapter opened in new tab: {candidate.url}")
            return candidate

        except PlaywrightTimeoutError:
            continue

    raise RuntimeError(
        "Could not open the chapter using either navigation method."
    )


def find_rented_chapter_link(page):
    """Find the link to the newly rented chapter."""

    link = page.locator(
        'a[href^="/books/"]'
    ).filter(
        has_text="(대여)"
    )

    if link.count() != 1:
        raise RuntimeError(
            f"Expected one rented chapter link, found {link.count()}."
        )

    href = link.get_attribute("href")

    if not href:
        raise RuntimeError("Rented chapter link has no href.")

    print(f"Rented chapter link found: {href}")

    return href
