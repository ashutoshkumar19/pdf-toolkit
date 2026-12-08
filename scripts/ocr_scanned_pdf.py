import argparse
import os
import shutil
import subprocess
import sys
import time

from pathlib import Path


def get_default_workers():
    """
    Leave one logical CPU available for macOS.
    Cap workers to avoid excessive memory consumption.
    """
    cpu_count = os.cpu_count() or 2
    return min(8, max(1, cpu_count - 1))


def perform_ocr(
    input_file,
    output_file,
    workers,
    languages,
    dpi,
    deskew,
    rotate,
    overwrite,
):
    source = Path(input_file).expanduser().resolve()
    destination = Path(output_file).expanduser().resolve()

    if not source.exists():
        raise FileNotFoundError(f"Input PDF not found: {source}")

    if source == destination:
        raise ValueError("Input and output files must be different.")

    if destination.exists():
        if not overwrite:
            raise FileExistsError(
                f"Output already exists: {destination}\n"
                "Use --overwrite to replace it."
            )
        destination.unlink()

    destination.parent.mkdir(parents=True, exist_ok=True)

    executable = shutil.which("ocrmypdf")

    if not executable:
        raise RuntimeError(
            "OCRmyPDF not found. Install it using:\n"
            "brew install ocrmypdf"
        )

    command = [
        executable,

        "--jobs", str(workers),

        "--language", languages,

        "--output-type", "pdf",

        # Don't OCR pages that already contain text.
        "--skip-text",

        # Preserve original images; don't optimize/recompress them.
        "--optimize", "0",

        # Render scanned pages at the requested resolution.
        "--oversample", str(dpi),

        str(source),
        str(destination),
    ]

    if deskew:
        command.insert(-2, "--deskew")

    if rotate:
        command.insert(-2, "--rotate-pages")

    print("\n========== OCR CONFIGURATION ==========")
    print(f"Input:       {source}")
    print(f"Output:      {destination}")
    print(f"Workers:     {workers}")
    print(f"Languages:   {languages}")
    print(f"OCR DPI:     {dpi}")
    print(f"Deskew:      {deskew}")
    print(f"Auto rotate: {rotate}")
    print("Image optimization: Disabled")
    print("=======================================\n")

    print("Starting parallel OCR...\n")

    start_time = time.time()

    try:
        subprocess.run(command, check=True)

    except subprocess.CalledProcessError as error:
        print(f"\nOCR failed with exit code {error.returncode}")
        raise

    elapsed = time.time() - start_time

    if not destination.exists():
        raise RuntimeError("OCR completed but output PDF was not created.")

    original_size = source.stat().st_size
    final_size = destination.stat().st_size

    print("\n========== OCR REPORT ==========")
    print(f"Original size: {original_size / 1024**2:.2f} MB")
    print(f"Output size:   {final_size / 1024**2:.2f} MB")
    print(f"Size change:   {(final_size / original_size - 1) * 100:.2f}%")
    print(f"Workers:       {workers}")
    print(f"Time taken:    {elapsed / 60:.2f} minutes")
    print(f"Output:        {destination}")
    print("================================")


def main():

    parser = argparse.ArgumentParser(
        description="Multiprocess searchable PDF OCR using OCRmyPDF"
    )

    parser.add_argument("input", help="Input scanned PDF")

    parser.add_argument(
        "-o", "--output",
        help="Output searchable PDF"
    )

    parser.add_argument(
        "-j", "--workers",
        type=int,
        default=get_default_workers(),
        help="Parallel workers (default: automatic)"
    )

    parser.add_argument(
        "-l", "--languages",
        default="eng",
        help="Tesseract languages, e.g. eng or eng+hin"
    )

    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="OCR rendering resolution (default: 300)"
    )

    parser.add_argument(
        "--deskew",
        action="store_true",
        help="Correct slightly tilted scanned pages"
    )

    parser.add_argument(
        "--rotate",
        action="store_true",
        help="Automatically detect and correct page orientation"
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing output PDF"
    )

    args = parser.parse_args()

    if args.workers < 1:
        parser.error("Workers must be at least 1.")

    if args.dpi < 72 or args.dpi > 600:
        parser.error("DPI must be between 72 and 600.")

    source = Path(args.input).expanduser()

    output = args.output or str(
        source.with_name(source.stem + "_searchable.pdf")
    )

    try:
        perform_ocr(
            input_file=source,
            output_file=output,
            workers=args.workers,
            languages=args.languages,
            dpi=args.dpi,
            deskew=args.deskew,
            rotate=args.rotate,
            overwrite=args.overwrite,
        )

    except Exception as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
