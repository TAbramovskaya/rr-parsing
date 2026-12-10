TEST_BOOK_NAME = "Test"
TEST_CHAPTER_NUMBER = 1

TEST_TEXT_FILE = (
    "Desktop/Novel/Test/Test_20261211_000555.txt"
)


from pathlib import Path

from google_docs import save_chapter_to_google_docs


def main():
    print("=" * 60)
    print("GOOGLE DOCS TEST")
    print("=" * 60)

    text_file = Path.home() / TEST_TEXT_FILE

    if not text_file.is_file():
        raise FileNotFoundError(
            f"Text file not found: {text_file}"
        )

    chapter_text = text_file.read_text(
        encoding="utf-8"
    )

    if not chapter_text.strip():
        raise ValueError("Text file is empty.")

    print(f"Book: {TEST_BOOK_NAME}")
    print(f"Chapter: {TEST_CHAPTER_NUMBER}")
    print(f"Characters: {len(chapter_text)}")

    try:
        save_chapter_to_google_docs(
            book_name=TEST_BOOK_NAME,
            chapter_number=TEST_CHAPTER_NUMBER,
            chapter_text=chapter_text,
        )

        print("\nGoogle Docs test completed successfully.")

    except Exception as error:
        print(f"\nGoogle Docs test failed: {error}")
        raise


if __name__ == "__main__":
    main()
