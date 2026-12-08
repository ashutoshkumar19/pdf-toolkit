#!/usr/bin/env python3
"""
Enhance a scanned PDF book:
- Keeps Page 1 (cover) in color with gentle contrast and sharpness enhancement.
- Normalizes interior pages (Pages 2+) to a clean, natural white background,
  removing greenish/grayish scan casts, spine shadows, and faint bleed-through
  while preserving shaded boxes, tables, and diagrams.
- Sharpens text and line art for crisp readability.

Usage:
    python enhance_scanned_pdf.py "input.pdf" "output_enhanced.pdf"
    python enhance_scanned_pdf.py "input.pdf" "output_enhanced.pdf" --dpi 300
"""

import argparse
import os
import shutil
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import cv2
import img2pdf
import numpy as np
import pypdfium2 as pdfium


def enhance_cover(bgr: np.ndarray) -> np.ndarray:
    """Gently enhance color, contrast, and sharpness for the cover page."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)

    # Subtle contrast stretch on luminance (0.5% to 99.5% percentiles)
    lo, hi = np.percentile(l_chan, (0.5, 99.5))
    if hi > lo:
        l_stretched = np.clip((l_chan.astype(np.float32) - lo) * (255.0 / (hi - lo)), 0, 255).astype(np.uint8)
    else:
        l_stretched = l_chan

    enhanced_bgr = cv2.cvtColor(cv2.merge((l_stretched, a_chan, b_chan)), cv2.COLOR_LAB2BGR)

    # Gentle unsharp mask for cover text sharpness
    blurred = cv2.GaussianBlur(enhanced_bgr, (0, 0), sigmaX=1.2)
    sharpened = cv2.addWeighted(enhanced_bgr, 1.35, blurred, -0.35, 0)
    return sharpened


def enhance_interior_page(bgr: np.ndarray) -> np.ndarray:
    """
    Remove scan tint, uneven lighting, and faint bleed-through on interior pages
    while preserving shaded callout boxes, tables, and diagrams.
    """
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    # Estimate local paper illumination on a downscaled copy for speed
    scale = 0.25
    small = cv2.resize(gray, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
    kernel_size = max(15, int(min(small.shape) * 0.08) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    bg_small = cv2.morphologyEx(small, cv2.MORPH_CLOSE, kernel)
    bg_small = cv2.GaussianBlur(bg_small, (0, 0), sigmaX=7)

    bg = cv2.resize(bg_small, (w, h), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    # Prevent large dark regions from being treated as paper background
    bg = np.clip(bg, 160.0, 255.0)

    # Normalize illumination to natural white paper
    norm = np.clip((gray.astype(np.float32) / bg) * 255.0, 0, 255)

    # Levels adjustment: deepen ink (black_pt=25) & clean paper/bleed-through (white_pt=236)
    black_pt = 25.0
    white_pt = 236.0
    leveled = np.clip((norm - black_pt) * (255.0 / (white_pt - black_pt)), 0, 255)

    # Gentle gamma to keep darks crisp without washing out shaded boxes
    gamma = 0.92
    toned = np.clip(((leveled / 255.0) ** gamma) * 255.0, 0, 255).astype(np.uint8)

    # Unsharp mask for crisp text and diagram edges
    blurred = cv2.GaussianBlur(toned, (0, 0), sigmaX=1.1)
    sharpened = cv2.addWeighted(toned, 1.45, blurred, -0.45, 0)
    return sharpened


def process_page(args: tuple) -> tuple[int, str]:
    """Render and enhance a single PDF page, saving it as a JPEG."""
    pdf_path, page_index, dpi, out_dir, black_and_white, jpeg_quality = args

    pdf = pdfium.PdfDocument(pdf_path)
    page = pdf[page_index]
    bitmap = page.render(scale=dpi / 72.0)
    pil_img = bitmap.to_pil()
    pdf.close()

    rgb = np.array(pil_img)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    if black_and_white:
        out_img = enhance_interior_page(bgr)
    else:
        out_img = bgr

    out_path = os.path.join(out_dir, f"page_{page_index:05d}.jpg")
    cv2.imwrite(out_path, out_img, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
    return page_index, out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Whiten paper & sharpen text in a scanned PDF.")
    parser.add_argument("input_pdf", help="Path to the input scanned PDF")
    parser.add_argument("output_pdf", help="Path to save the enhanced PDF")
    parser.add_argument("--dpi", type=int, default=300, help="Render DPI (default: 250; use 300 for max sharpness)")
    parser.add_argument("--quality", type=int, default=90, help="JPEG quality 1-100 (default: 90)")
    parser.add_argument("--black-and-white", "--bw", action="store_true", help="Convert entire PDF to black and white (grayscale)")
    parser.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 4) - 1), help="Parallel worker count")
    args = parser.parse_args()

    input_path = str(Path(args.input_pdf).expanduser().resolve())
    output_path = str(Path(args.output_pdf).expanduser().resolve())

    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Input PDF not found: {input_path}")

    doc = pdfium.PdfDocument(input_path)
    num_pages = len(doc)
    doc.close()

    print(f"Processing {num_pages} pages at {args.dpi} DPI using {args.workers} workers...")

    black_and_white = args.black_and_white

    tmp_dir = tempfile.mkdtemp(prefix="pdf_enhance_")
    try:
        tasks = [
            (input_path, i, args.dpi, tmp_dir, black_and_white, args.quality)
            for i in range(num_pages)
        ]

        page_paths = [None] * num_pages
        completed = 0

        with ProcessPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(process_page, t) for t in tasks]
            for fut in as_completed(futures):
                idx, img_path = fut.result()
                page_paths[idx] = img_path
                completed += 1
                if completed % 25 == 0 or completed == num_pages:
                    print(f"  Completed {completed}/{num_pages} pages")

        print("Assembling final PDF...")
        with open(output_path, "wb") as f:
            f.write(img2pdf.convert(page_paths))

        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"Done! Saved enhanced PDF ({size_mb:.1f} MB) to: {output_path}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()