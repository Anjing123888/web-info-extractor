"""Tests for the web information extractor."""

import importlib
import runpy
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import Mock, patch

import requests

from web_info_extractor import main
from web_info_extractor.extractor import WebExtractor, parse_html


class ExtractorTests(unittest.TestCase):
    def test_parse_html_resolves_and_deduplicates_links(self) -> None:
        html = """
        <html>
            <head><title>Example Page</title></head>
            <body>
                <a href="/about">About</a>
                <a href="https://example.org/page">External</a>
                <a href="/about">Duplicate</a>
                <a href="mailto:test@example.com">Email</a>
                <a href="javascript:void(0)">JavaScript</a>
            </body>
        </html>
        """
        result = parse_html(html, "https://example.com")
        self.assertEqual(result.title, "Example Page")
        self.assertEqual(
            result.links,
            [
                "https://example.com/about",
                "https://example.org/page",
            ],
        )

    def test_parse_html_without_title_or_links(self) -> None:
        result = parse_html(
            "<html><body>Hello</body></html>",
            "https://example.com",
        )
        self.assertEqual(result.title, "")
        self.assertEqual(result.links, [])

    @patch("web_info_extractor.extractor.requests.get")
    def test_extract_success(self, mock_get: Mock) -> None:
        response = Mock()
        response.url = "https://example.com/"
        response.text = "<title>Example</title><a href='/about'>About</a>"
        mock_get.return_value = response

        result = WebExtractor().extract("https://example.com")

        mock_get.assert_called_once_with("https://example.com", timeout=10.0)
        response.raise_for_status.assert_called_once()
        self.assertEqual(result.title, "Example")
        self.assertEqual(result.links, ["https://example.com/about"])

    @patch("web_info_extractor.extractor.requests.get")
    def test_extract_uses_custom_timeout(self, mock_get: Mock) -> None:
        response = Mock()
        response.url = "https://example.com/"
        response.text = "<title>Custom timeout</title>"
        mock_get.return_value = response

        result = WebExtractor(timeout=3.5).extract("https://example.com")

        mock_get.assert_called_once_with("https://example.com", timeout=3.5)
        self.assertEqual(result.title, "Custom timeout")

    @patch("web_info_extractor.extractor.requests.get")
    def test_extract_handles_request_error(self, mock_get: Mock) -> None:
        mock_get.side_effect = requests.Timeout("timed out")
        result = WebExtractor().extract("https://example.com")
        self.assertEqual(result.title, "")
        self.assertEqual(result.links, [])

    @patch("web_info_extractor.extractor.requests.get")
    def test_extract_handles_http_error(self, mock_get: Mock) -> None:
        response = Mock()
        response.raise_for_status.side_effect = requests.HTTPError("404")
        mock_get.return_value = response

        result = WebExtractor().extract("https://example.com/missing")
        self.assertEqual(result.title, "")
        self.assertEqual(result.links, [])

    @patch("web_info_extractor.WebExtractor")
    @patch("sys.argv", ["web-info-extractor", "https://example.com"])
    def test_main_prints_title_and_links(self, mock_extractor: Mock) -> None:
        mock_extractor.return_value.extract.return_value = Mock(
            title="Example Page",
            links=["https://example.com/about", "https://example.com/contact"],
        )

        output = StringIO()
        with redirect_stdout(output):
            main()

        self.assertEqual(
            output.getvalue(),
            "Title: Example Page\n"
            "Links found: 2\n"
            "https://example.com/about\n"
            "https://example.com/contact\n",
        )

    @patch("web_info_extractor.WebExtractor")
    @patch("sys.argv", ["web-info-extractor", "https://example.com"])
    def test_main_without_links(self, mock_extractor: Mock) -> None:
        mock_extractor.return_value.extract.return_value = Mock(
            title="Empty Page",
            links=[],
        )

        output = StringIO()
        with redirect_stdout(output):
            main()

        self.assertEqual(
            output.getvalue(),
            "Title: Empty Page\nLinks found: 0\n",
        )

    @patch("web_info_extractor.WebExtractor")
    @patch("sys.argv", ["web-info-extractor", "https://example.com"])
    def test_package_entry_point(self, mock_extractor: Mock) -> None:
        mock_extractor.return_value.extract.return_value = Mock(
            title="Entry Point",
            links=[],
        )

        output = StringIO()
        with redirect_stdout(output):
            runpy.run_module(
                "web_info_extractor.__main__",
                run_name="__main__",
            )

        self.assertIn("Title: Entry Point", output.getvalue())

    def test_import_main_module(self) -> None:
        module = importlib.import_module("web_info_extractor.__main__")
        self.assertTrue(callable(module.main))

    @patch("web_info_extractor.extractor.BeautifulSoup")
    def test_parse_html_skips_non_string_href(self, mock_soup: Mock) -> None:
        tag = Mock()
        tag.get.return_value = ["invalid", "href"]

        mock_soup.return_value.find.return_value = None
        mock_soup.return_value.find_all.return_value = [tag]

        result = parse_html("<html></html>", "https://example.com")

        self.assertEqual(result.title, "")
        self.assertEqual(result.links, [])


if __name__ == "__main__":
    unittest.main()
