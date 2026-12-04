# PDF Editor Toolkit

A collection of Python scripts for compressing, analyzing, and enhancing PDF files.

**Author:** [Ashutosh Kumar](https://github.com/ashutoshkumar19)

Originally developed for personal use to compress PDFs, this toolkit is now open source and freely available for anyone to use.

## Scripts

| Script | Description |
|--------|-------------|
| `smart_compress.py` | Multiprocess JPEG-image compressor inside PDFs using PyMuPDF + Pillow. |
| `compress.py` | Ghostscript-based compressor that downsamples images to a target DPI while preserving fonts and vector text. |
| `optimize_scanned_pdf.py` | Enhances scanned book PDFs: whitens interior pages, removes scan casts/shadows, sharpens text, keeps cover in color. |
| `analyze.py` | Basic PDF statistics: pages, images, fonts, and text characters per page. |
| `analyze_2.py` | Deep image analysis: largest unique images, format distribution, duplicate XREF counts. |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## smart_compress.py

Compresses embedded JPEG images inside a PDF using parallel worker processes. Only the main process modifies the PDF. Skips images with soft masks and non-JPEG images.

```bash
# Basic usage (auto output name: input_optimized.pdf)
python smart_compress.py "input.pdf"

# Custom output path and JPEG quality
python smart_compress.py "input.pdf" -o "output_compressed.pdf" --quality 75

# Set number of worker processes (0 = automatic, based on CPU count)
python smart_compress.py "input.pdf" --workers 4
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
python compress.py "input.pdf"

# Custom DPI and JPEG quality
python compress.py "input.pdf" -o "output_compressed.pdf" --dpi 100 --quality 70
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
python optimize_scanned_pdf.py "scanned.pdf" "enhanced.pdf"

# Higher DPI for max sharpness
python optimize_scanned_pdf.py "scanned.pdf" "enhanced.pdf" --dpi 300

# Convert entire PDF to black and white
python optimize_scanned_pdf.py "scanned.pdf" "enhanced.pdf" --black-and-white

# Custom JPEG quality and worker count
python optimize_scanned_pdf.py "scanned.pdf" "enhanced.pdf" --quality 85 --workers 6
```

**Arguments:**
- `input_pdf` — Input scanned PDF path (required)
- `output_pdf` — Output enhanced PDF path (required)
- `--dpi` — Render DPI (default: 300)
- `--quality` — JPEG quality 1-100 (default: 90)
- `--black-and-white, --bw` — Convert entire PDF to grayscale
- `--workers` — Parallel worker count (default: CPU count - 1)

## analyze.py

Prints per-page and overall PDF statistics: image/font/text counts, unique fonts, and total embedded image bytes.

```bash
python analyze.py "input.pdf"
```

**Arguments:**
- `input` — Input PDF path (passed as `sys.argv[1]`)

## analyze_2.py

Deep unique-image analysis: lists the top 30 largest images with dimensions, format, size, and occurrence count, plus image format distribution.

```bash
python analyze_2.py "input.pdf"
```

**Arguments:**
- `input` — Input PDF path (passed as `sys.argv[1]`)

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
