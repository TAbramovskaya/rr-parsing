
import json

from config import BOOKS_CONFIG_PATH


def load_books():
    """Load book configurations from JSON."""

    with BOOKS_CONFIG_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def save_books(books):
    """Save updated book configurations to JSON."""

    with BOOKS_CONFIG_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            books,
            file,
            ensure_ascii=False,
            indent=4,
        )
