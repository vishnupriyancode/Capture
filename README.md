# Screen Capture Tool

A Python tool using Playwright to record user clicks on web pages and generate Word document reports with screenshots.

## Features

- Records clicks with timestamps, URLs, and element text
- Captures screenshots of each click
- Generates formatted Word reports with embedded images
- Records element bounding box coordinates

## Installation

```bash
pip install -r requirements.txt
playwright install
```

## Usage

```bash
python screen_capture.py
```

The tool will:
1. Launch a browser (Chromium)
2. Navigate to the target URL
3. Record all clicks with screenshots
4. Generate a `click_report.docx` file

## Output Files

- `click_*.png` - Individual click screenshots
- `click_report.docx` - Compiled report with all clicks

## Requirements

- Python 3.8+
- Playwright
- python-docx
