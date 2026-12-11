
from pathlib import Path

from html_parser import extract_chapter_text


HTML_FILE = (
    Path.home()
    / "Desktop"
    / "Novel"
    / "The Cunning Fish in the Forest"
    / "교활한 숲속의 물고기 87화 - 리디.html"
)


def main():
    print("=" * 60)
    print("HTML PARSER TEST")
    print("=" * 60)

    print(f"Input file: {HTML_FILE}")

    try:
        chapter_text = extract_chapter_text(HTML_FILE)

        print("\nExtracted chapter text:")
        print("-" * 60)
        print(chapter_text)
        print("-" * 60)

        print(f"\nTotal characters: {len(chapter_text)}")

        output_file = HTML_FILE.with_suffix(".txt")
        output_file.write_text(
            chapter_text,
            encoding="utf-8",
        )

        print(f"\nExtracted text saved to: {output_file}")

    except Exception as error:
        print(f"\nError: {error}")


if __name__ == "__main__":
    main()
