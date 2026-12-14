"""Command-line interface for web-info-extractor."""

import argparse

from .extractor import WebExtractor


def main() -> None:
    """Run the web information extractor from the command line."""
    parser = argparse.ArgumentParser(
        description="Extract a web page title and its links."
    )
    parser.add_argument("url", help="URL of the web page to extract")
    args = parser.parse_args()

    result = WebExtractor().extract(args.url)

    print(f"Title: {result.title}")
    print(f"Links found: {len(result.links)}")

    for link in result.links:
        print(link)
