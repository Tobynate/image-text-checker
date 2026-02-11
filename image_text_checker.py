#!/usr/bin/env python3
"""Search text in image files using OCR with optional date filtering."""

from __future__ import annotations

import argparse
import shutil
from datetime import date, datetime
from difflib import SequenceMatcher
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
        "--output-folder",
        type=Path,
        help="Folder where matching image copies are saved (default: ./matches)",
    )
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
    if args.output_folder is None:
        response = input("Output folder for copied matches (default: ./matches): ").strip()
        args.output_folder = Path(response) if response else Path("matches")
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
) -> list[tuple[Path, str]]:
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("Pillow is required. Install with: pip install pillow") from exc

    try:
        import pytesseract
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("pytesseract is required. Install with: pip install pytesseract") from exc

    matches: list[tuple[Path, str]] = []
    for image_path in iter_images(folder):
        modified = file_modified_date(image_path)
        if not (start_date <= modified <= stop_date):
            continue

        with Image.open(image_path) as image:
            extracted_text = pytesseract.image_to_string(image)

        if text_matches(extracted_text, search_word, case_sensitive):
            matches.append((image_path, extracted_text))

    return matches


def score_similarity(extracted_text: str, search_word: str, case_sensitive: bool) -> float:
    """Return best similarity score between search word and OCR text (0.0 - 1.0)."""
    if not case_sensitive:
        extracted_text = extracted_text.lower()
        search_word = search_word.lower()

    score = SequenceMatcher(None, search_word, extracted_text).ratio()
    for token in extracted_text.split():
        score = max(score, SequenceMatcher(None, search_word, token).ratio())
    return score


def similarity_bucket(score: float) -> str:
    if score >= 0.95:
        return "exact_match"
    if score >= 0.75:
        return "high_similarity"
    if score >= 0.5:
        return "medium_similarity"
    return "low_similarity"


def unique_destination(base_dir: Path, source_name: str) -> Path:
    candidate = base_dir / source_name
    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while candidate.exists():
        candidate = base_dir / f"{stem}_{counter}{suffix}"
        counter += 1
    return candidate


def copy_and_sort_matches(
    matches: list[tuple[Path, str]],
    output_folder: Path,
    search_word: str,
    case_sensitive: bool,
) -> list[Path]:
    """Copy matched images and group them by similarity buckets."""
    copied_files: list[Path] = []
    for image_path, extracted_text in matches:
        score = score_similarity(extracted_text, search_word, case_sensitive)
        bucket = similarity_bucket(score)
        bucket_dir = output_folder / bucket
        bucket_dir.mkdir(parents=True, exist_ok=True)
        prefixed_name = f"{int(score * 100):03d}_{image_path.name}"
        destination = unique_destination(bucket_dir, prefixed_name)
        shutil.copy2(image_path, destination)
        copied_files.append(destination)
    return copied_files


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

    args.output_folder.mkdir(parents=True, exist_ok=True)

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

    copied = copy_and_sort_matches(
        matches=matches,
        output_folder=args.output_folder,
        search_word=args.search_word,
        case_sensitive=args.case_sensitive,
    )

    print("Matching images:")
    for path, _ in matches:
        print(path)

    print(f"\nCopied and sorted matches in: {args.output_folder}")
    for path in copied:
        print(path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
