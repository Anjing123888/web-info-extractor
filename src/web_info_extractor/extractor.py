
"""Core functionality for extracting information from web pages."""

from dataclasses import dataclass
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


@dataclass
class ExtractionResult:
    """Store the extracted page title and unique links."""

    title: str
    links: list[str]


def parse_html(html: str, base_url: str) -> ExtractionResult:
    """Extract the title and unique HTTP(S) links from HTML."""
    soup = BeautifulSoup(html, "html.parser")

    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""

    links: list[str] = []
    seen: set[str] = set()

    for tag in soup.find_all("a", href=True):
        href = tag.get("href")
        if not isinstance(href, str):
            continue

        absolute_url = urljoin(base_url, href.strip())

        if not absolute_url.startswith(("http://", "https://")):
            continue

        if absolute_url not in seen:
            seen.add(absolute_url)
            links.append(absolute_url)

    return ExtractionResult(title=title, links=links)


class WebExtractor:
    """Retrieve web pages and extract their information."""

    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout

    def extract(self, url: str) -> ExtractionResult:
        """Fetch a URL and return its extracted information."""
        try:
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException:
            return ExtractionResult(title="", links=[])

        base_url = response.url or url
        return parse_html(response.text, base_url)
