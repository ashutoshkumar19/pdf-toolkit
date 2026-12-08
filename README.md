# PDF Editor Toolkit

A collection of Python scripts for compressing, analyzing, and enhancing PDF files.

**Author:** [Ashutosh Kumar](https://github.com/ashutoshkumar19)

Originally developed for personal use to compress PDFs, this toolkit is now open source and freely available for anyone to use.

## Scripts

| Script | Description |
|--------|-------------|
| `scripts/analyze.py` | Basic PDF statistics: pages, images, fonts, and text characters per page. |
| `scripts/analyze_2.py` | Deep image analysis: largest unique images, format distribution, duplicate XREF counts. |
| `scripts/smart_compress.py` | Multiprocess JPEG-image compressor inside PDFs using PyMuPDF + Pillow. |
| `scripts/compress.py` | Ghostscript-based compressor that downsamples images to a target DPI while preserving fonts and vector text. |
| `scripts/optimize_scanned_pdf.py` | Enhances scanned book PDFs: whitens interior pages, removes scan casts/shadows, sharpens text, keeps cover in color. |
| `scripts/ocr_scanned_pdf.py` | Multiprocess searchable PDF OCR using OCRmyPDF. |

## Setup

### Python environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### System-wide dependencies

Some scripts require external system tools. Install them for your OS before running the scripts that need them.

| Tool | Needed by | Purpose |
|------|-----------|---------|
| Ghostscript (`gs`) | `scripts/compress.py` | PDF compression / downsampling |
| OCRmyPDF (`ocrmypdf`) | `scripts/ocr.py` | Searchable PDF OCR |
| Tesseract (`tesseract`) | `scripts/ocr.py` | OCR engine (used by OCRmyPDF) |

#### macOS (Homebrew)

```bash
brew install ghostscript ocrmypdf tesseract
```

#### Ubuntu / Debian

```bash
sudo apt-get update
sudo apt-get install -y ghostscript ocrmypdf tesseract-ocr poppler-utils
```

#### Windows

- **Ghostscript:** download from https://ghostscript.com/releases/gsdnld.html or install via Chocolatey: `choco install ghostscript`
- **OCRmyPDF + Tesseract:** install Tesseract from https://github.com/UB-Mannheim/tesseract/wiki, then `pip install ocrmypdf` (ensure `tesseract` and `gs` are on your `PATH`)

Verify the tools are available:

```bash
gs --version
ocrmypdf --version
tesseract --version
```

Note: `opencv-python` in `requirements.txt` ships its own native binaries, so OpenCV needs no separate system install.

## analyze.py

Prints per-page and overall PDF statistics: image/font/text counts, unique fonts, and total embedded image bytes.

```bash
python scripts/analyze.py "input.pdf"
```

**Arguments:**
- `input` — Input PDF path (passed as `sys.argv[1]`)

## analyze_2.py

Deep unique-image analysis: lists the top 30 largest images with dimensions, format, size, and occurrence count, plus image format distribution.

```bash
python scripts/analyze_2.py "input.pdf"
```

**Arguments:**
- `input` — Input PDF path (passed as `sys.argv[1]`)

## smart_compress.py

Compresses embedded JPEG images inside a PDF using parallel worker processes. Only the main process modifies the PDF. Skips images with soft masks and non-JPEG images.

```bash
# Basic usage (auto output name: input_optimized.pdf)
python scripts/smart_compress.py "input.pdf"

# Custom output path and JPEG quality
python scripts/smart_compress.py "input.pdf" -o "output_compressed.pdf" --quality 75

# Set number of worker processes (0 = automatic, based on CPU count)
python scripts/smart_compress.py "input.pdf" --workers 4
```

**Arguments:**
- `input` — Input PDF path (required)
- `-o, --output` — Output PDF path (default: `<input_stem>_optimized.pdf`)
- `--quality` — JPEG quality 1-100 (default: 85)
- `--workers` — Worker process count, 0 = auto (default: 0)

## compress.py

Compresses a PDF via Ghostscript (`gs`). Downsamples color/gray images to a target DPI, recompresses as JPEG, preserves fonts and vector text. Requires Ghostscript installed (`brew install ghostscript`).

```bash
# Basic usage (default DPI 150, quality 85)
python scripts/compress.py "input.pdf"

# Custom DPI and JPEG quality
python scripts/compress.py "input.pdf" -o "output_compressed.pdf" --dpi 100 --quality 70
```

**Arguments:**
- `input` — Input PDF path (required)
- `-o, --output` — Output PDF path (default: `<input_stem>_compressed.pdf`)
- `--dpi` — Target image resolution (default: 150)
- `--quality` — JPEG quality 1-100 (default: 85)
## optimize_scanned_pdf.py

Enhances a scanned book PDF. Page 1 (cover) stays in color with gentle contrast/sharpening. Interior pages are whitened (scan cast, spine shadows, and bleed-through removed) and text is sharpened. Pages are rendered, enhanced in parallel, and reassembled into a new PDF.

```bash
# Basic usage (300 DPI, quality 90)
python scripts/optimize_scanned_pdf.py "scanned.pdf" "enhanced.pdf"

# Higher DPI for max sharpness
python scripts/optimize_scanned_pdf.py "scanned.pdf" "enhanced.pdf" --dpi 300

# Convert entire PDF to black and white
python scripts/optimize_scanned_pdf.py "scanned.pdf" "enhanced.pdf" --black-and-white

# Custom JPEG quality and worker count
python scripts/optimize_scanned_pdf.py "scanned.pdf" "enhanced.pdf" --quality 85 --workers 6
```

**Arguments:**
- `input_pdf` — Input scanned PDF path (required)
- `output_pdf` — Output enhanced PDF path (required)
- `--dpi` — Render DPI (default: 300)
- `--quality` — JPEG quality 1-100 (default: 90)
- `--black-and-white, --bw` — Convert entire PDF to grayscale
- `--workers` — Parallel worker count (default: CPU count - 1)

## ocr_scanned_pdf.py

Runs OCR on a scanned PDF using OCRmyPDF to make it searchable. Parallel OCR across multiple workers. Preserves original images without recompression.

```bash
# Basic usage (auto output name: input_searchable.pdf)
python scripts/ocr_scanned_pdf.py "scanned.pdf"

# Custom output path and languages
python scripts/ocr_scanned_pdf.py "scanned.pdf" -o "searchable.pdf" -l eng+hin

# Custom workers, DPI, and options
python scripts/ocr_scanned_pdf.py "scanned.pdf" -j 4 --dpi 300 --deskew --rotate --overwrite
```

**Arguments:**
- `input` — Input scanned PDF (required)
- `-o, --output` — Output searchable PDF (default: `<input_stem>_searchable.pdf`)
- `-j, --workers` — Parallel workers (default: automatic)
- `-l, --languages` — Tesseract languages, e.g. eng or eng+hin (default: eng)
- `--dpi` — OCR rendering resolution, 72-600 (default: 300)
- `--deskew` — Correct slightly tilted scanned pages
- `--rotate` — Auto detect and correct page orientation
- `--overwrite` — Replace an existing output PDF

Requires OCRmyPDF and Tesseract installed system-wide (see System-wide dependencies above).

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
