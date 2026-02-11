# image-text-checker

A command-line tool for searching text inside images using OCR.

## What it asks for when you run it

If not provided as flags, the tool prompts for:
- folder path
- start date (`YYYY-MM-DD`)
- stop date (`YYYY-MM-DD`)
- search word or phrase

## How it works

1. It finds image files in your folder whose **modified date** is between the start and stop date.
2. It copies those files into a **temporary staging folder**.
3. It runs OCR against each staged image and checks for the search text.

This keeps OCR focused only on images from the requested date window.

## Usage

```bash
python3 image_text_checker.py
```

You can also provide everything as arguments:

```bash
python3 image_text_checker.py \
  --folder ./images \
  --start-date 2024-01-01 \
  --stop-date 2024-12-31 \
  --search-word invoice
```

Optional:
- `--case-sensitive` for case-sensitive matching.

## Requirements

```bash
pip install pillow pytesseract
```

> Note: Tesseract OCR engine must also be installed on your system.
