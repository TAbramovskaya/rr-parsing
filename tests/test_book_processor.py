import unittest
from unittest.mock import patch, MagicMock, call

from book_processor import process_book


class TestProcessBook(unittest.TestCase):

    def setUp(self):
        self.book = {
            "name": "Test",
            "short_name": "T",
            "url": "http://test.page",
            "last_available_href": "/test_chapter",
            "chapter_number": 1,
            "docs_document_number": 1,
        }

        self.books = [self.book]
        self.page = MagicMock()


    def test_unknown_wait_time(self):
        with (
            patch("book_processor.get_chapter_wait_time", return_value=None),
            patch("book_processor.inspect_next_chapter") as mock_inspect
        ):
            result = process_book(
                self.page,
                self.book,
                self.books,
            )

        self.assertIsNone(result)
        mock_inspect.assert_not_called()


    def test_wait_time_too_long(self):
        with (
            patch("book_processor.get_chapter_wait_time", return_value=121),
            patch("book_processor.time.sleep") as mock_sleep,
            patch("book_processor.inspect_next_chapter") as mock_inspect,
        ):
            result = process_book(
                self.page,
                self.book,
                self.books,
            )

        self.assertIsNone(result)
        mock_sleep.assert_not_called()
        self.page.reload.assert_not_called()
        mock_inspect.assert_not_called()


    def test_wait_and_recheck(self):
        with (
            patch("book_processor.get_chapter_wait_time", side_effect=[60, 30, 0]) as mock_wait_time,
            patch(
                "book_processor.inspect_next_chapter",
                return_value={
                    "status": "rental_button_not_found"
                }
            ) as mock_inspect,
            patch("book_processor.time.sleep") as mock_sleep,
            patch("book_processor.WAITING_TIME_REFRESH", 10),
        ):
            result = process_book(
                self.page,
                self.book,
                self.books,
            )

        self.assertIsNone(result)

        self.assertEqual(mock_wait_time.call_count, 3)
        self.assertEqual(mock_sleep.call_count, 2)
        mock_sleep.assert_has_calls([call(10), call(10)])

        self.assertEqual(self.page.reload.call_count, 2)
        mock_inspect.assert_called_once_with(self.page)



    def test_dry_run(self):
        with (
            patch("book_processor.get_chapter_wait_time", return_value=0),
            patch("book_processor.inspect_next_chapter",
                return_value={
                    "status": "action_required",
                    "block": MagicMock(),
                    "chapter_title": "Test chapter",
                },
            ),
            patch("book_processor.rent_free_chapter") as mock_rent,
            patch("book_processor.DRY_RUN", True),
        ):
            result = process_book(
                self.page,
                self.book,
                self.books,
            )

        self.assertIsNone(result)
        mock_rent.assert_not_called()


    def test_success(self):
        with (
            patch("book_processor.get_chapter_wait_time", return_value=0),
            patch(
                "book_processor.inspect_next_chapter",
                return_value={
                    "status": "action_required",
                    "block": MagicMock(),
                    "chapter_title": "Test chapter",
                },
            ),
            patch("book_processor.DRY_RUN", False),
            patch("book_processor.rent_free_chapter", return_value=True),
            patch("book_processor.open_rented_chapter") as mock_open_chapter,
            patch("book_processor.save_books") as mock_save_books,
            patch("book_processor.save_page", return_value="chapter.html") as mock_save_page,
            patch("book_processor.urlsplit") as mock_urlsplit,
        ):
            chapter_page = MagicMock()
            chapter_page.url = "https://test.page/next_chapter"

            mock_open_chapter.return_value = chapter_page
            mock_urlsplit.return_value.path = "/next_chapter"

            result = process_book(
                self.page,
                self.book,
                self.books,
            )

        self.assertEqual(result, "chapter.html")

        self.assertEqual(
            self.book["last_available_href"],
            "/next_chapter",
        )

        mock_save_books.assert_called_once_with(self.books)
        mock_save_page.assert_called_once_with(chapter_page, self.book)
