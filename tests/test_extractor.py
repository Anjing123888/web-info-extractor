
import unittest
from unittest.mock import Mock, patch

import requests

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
        result = parse_html("<html><body>Hello</body></html>", "https://example.com")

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


if __name__ == "__main__":
    unittest.main()
