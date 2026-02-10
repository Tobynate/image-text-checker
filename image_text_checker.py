#!/usr/bin/env python3
"""Search text in image files using OCR with optional date filtering."""

from __future__ import annotations

import argparse
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".tiff", ".webp"}
DATE_FORMAT = "%Y-%m-%d"


def parse_date(value: str) -> date:
    """Parse YYYY-MM-DD into a date."""
    try:
        return datetime.strptime(value, DATE_FORMAT).date()
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            f"Invalid date '{value}'. Use YYYY-MM-DD."
        ) from error


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Search images in a folder for a target word/phrase using OCR and "
            "filter by modified date range."
        )
    )
    parser.add_argument("--folder", type=Path, help="Folder containing images")
    parser.add_argument("--start-date", type=parse_date, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--stop-date", type=parse_date, help="Stop date (YYYY-MM-DD)")
    parser.add_argument("--search-word", help="Word/phrase to search for in image text")
    parser.add_argument(
        "--case-sensitive",
        action="store_true",
        help="Use case-sensitive matching (default: case-insensitive)",
    )
    return parser


def prompt_if_missing(args: argparse.Namespace) -> argparse.Namespace:
    """Prompt user for required values when they are missing."""
    if args.folder is None:
        args.folder = Path(input("Folder path: ").strip())
    if args.start_date is None:
        args.start_date = parse_date(input("Start date (YYYY-MM-DD): ").strip())
    if args.stop_date is None:
        args.stop_date = parse_date(input("Stop date (YYYY-MM-DD): ").strip())
    if args.search_word is None:
        args.search_word = input("Search word/phrase: ").strip()
    return args


def iter_images(folder: Path) -> Iterable[Path]:
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
            yield path


def file_modified_date(path: Path) -> date:
    return datetime.fromtimestamp(path.stat().st_mtime).date()


def text_matches(content: str, needle: str, case_sensitive: bool) -> bool:
    if case_sensitive:
        return needle in content
    return needle.lower() in content.lower()


def search_images(
    folder: Path,
    start_date: date,
    stop_date: date,
    search_word: str,
    case_sensitive: bool,
) -> list[Path]:
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("Pillow is required. Install with: pip install pillow") from exc

    try:
        import pytesseract
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("pytesseract is required. Install with: pip install pytesseract") from exc

    matches: list[Path] = []
    for image_path in iter_images(folder):
        modified = file_modified_date(image_path)
        if not (start_date <= modified <= stop_date):
            continue

        with Image.open(image_path) as image:
            extracted_text = pytesseract.image_to_string(image)

        if text_matches(extracted_text, search_word, case_sensitive):
            matches.append(image_path)

    return matches


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    args = prompt_if_missing(args)

    if not args.folder.exists() or not args.folder.is_dir():
        parser.error(f"Folder does not exist or is not a directory: {args.folder}")

    if args.start_date > args.stop_date:
        parser.error("start-date cannot be later than stop-date")

    if not args.search_word:
        parser.error("search-word cannot be empty")

    matches = search_images(
        folder=args.folder,
        start_date=args.start_date,
        stop_date=args.stop_date,
        search_word=args.search_word,
        case_sensitive=args.case_sensitive,
    )

    if not matches:
        print("No matching images found.")
        return 0

    print("Matching images:")
    for path in matches:
        print(path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
