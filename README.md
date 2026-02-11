# image-text-checker

A command-line tool for searching text inside images using OCR.

## What it asks for when you run it

If not provided as flags, the tool prompts for:
- folder path
- start date (`YYYY-MM-DD`)
- stop date (`YYYY-MM-DD`)
- search word or phrase
- output folder for copied results (defaults to `./matches`)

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
  --search-word invoice \
  --output-folder ./matches
```

Optional:
- `--case-sensitive` for case-sensitive matching.

## Result copies and sorting

All matching images are copied to the output folder and sorted into similarity buckets:
- `exact_match`
- `high_similarity`
- `medium_similarity`
- `low_similarity`

Copied files are renamed with a similarity score prefix (for example `087_my_image.png`) so items are naturally sorted by match strength inside each bucket.

## Requirements

```bash
pip install pillow pytesseract
```

> Note: Tesseract OCR engine must also be installed on your system.
