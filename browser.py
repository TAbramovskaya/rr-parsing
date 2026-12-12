
import subprocess
import time

from config import (
    PROFILE_DIR,
    LOCALE,
    PAGE_TIMEOUT,
)


def start_browser(playwright, headless=True):
    """Launch a persistent Chrome browser."""

    context = playwright.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE_DIR),
        channel="chrome",
        headless=headless,
        locale=LOCALE,
        args=[
            "--disable-blink-features=AutomationControlled",
        ],
    )

    context.set_default_timeout(PAGE_TIMEOUT)

    page = (
        context.pages[0]
        if context.pages
        else context.new_page()
    )

    return context, page


def close_browser(context):
    """Close the browser context."""

    context.close()
