
import json

from config import BOOKS_CONFIG_PATH, TEST_BOOKS_CONFIG_PATH, TEST_RUN


def load_books():
    """Load book configurations from JSON."""

    if TEST_RUN:
        path = TEST_BOOKS_CONFIG_PATH
    else:
        path = BOOKS_CONFIG_PATH

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def save_books(books):
    """Save updated book configurations to JSON."""

    if TEST_RUN:
        path = TEST_BOOKS_CONFIG_PATH
    else:
        path = BOOKS_CONFIG_PATH

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            books,
            file,
            ensure_ascii=False,
            indent=4,
        )
