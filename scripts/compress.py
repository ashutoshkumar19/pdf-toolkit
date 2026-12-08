import argparse
import subprocess
import shutil
import tempfile
from pathlib import Path


def compress_pdf(input_file, output_file, dpi=150, quality=85):

    source = Path(input_file).resolve()
    destination = Path(output_file).resolve()

    if not source.exists():
        raise FileNotFoundError(source)

    if source == destination:
        raise ValueError("Input and output must be different.")

    if shutil.which("gs") is None:
        raise RuntimeError("Ghostscript not installed. Run: brew install ghostscript")

    destination.parent.mkdir(parents=True, exist_ok=True)

    original_size = source.stat().st_size

    with tempfile.TemporaryDirectory() as temp_dir:

        temp_output = Path(temp_dir) / "compressed.pdf"

        command = [
            "gs",
            "-sDEVICE=pdfwrite",
            "-dCompatibilityLevel=1.7",
            "-dNOPAUSE",
            "-dBATCH",
            "-dSAFER",
            "-dQUIET",

            # Preserve fonts and vector text
            "-dEmbedAllFonts=true",
            "-dSubsetFonts=true",
            "-dCompressFonts=true",
            "-dCompressStreams=true",

            # Remove duplicate image objects
            "-dDetectDuplicateImages=true",

            # Color image optimization
            "-dDownsampleColorImages=true",
            "-dColorImageDownsampleType=/Bicubic",
            f"-dColorImageResolution={dpi}",
            "-dColorImageDownsampleThreshold=1.0",

            # Grayscale image optimization
            "-dDownsampleGrayImages=true",
            "-dGrayImageDownsampleType=/Bicubic",
            f"-dGrayImageResolution={dpi}",
            "-dGrayImageDownsampleThreshold=1.0",

            # JPEG encoding
            "-dAutoFilterColorImages=false",
            "-dAutoFilterGrayImages=false",
            "-dColorImageFilter=/DCTEncode",
            "-dGrayImageFilter=/DCTEncode",
            "-dPassThroughJPEGImages=false",
            f"-dJPEGQ={quality}",

            # Preserve monochrome images at original resolution
            "-dDownsampleMonoImages=false",

            # Preserve color information
            "-dColorConversionStrategy=/LeaveColorUnchanged",

            f"-sOutputFile={temp_output}",
            str(source),
        ]

        subprocess.run(command, check=True)

        if not temp_output.exists() or temp_output.stat().st_size == 0:
            raise RuntimeError("Ghostscript did not produce a valid output.")

        # Copy completed output only after successful compression
        shutil.copy2(temp_output, destination)

    compressed_size = destination.stat().st_size

    reduction = (1 - compressed_size / original_size) * 100

    print("\n========== PDF COMPRESSION ==========")
    print(f"Original size   : {original_size / 1024**2:.2f} MB")
    print(f"Compressed size : {compressed_size / 1024**2:.2f} MB")
    print(f"Size reduction  : {reduction:.2f}%")
    print(f"DPI             : {dpi}")
    print(f"JPEG quality    : {quality}")
    print("=====================================")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Compress PDF while preserving vector text."
    )

    parser.add_argument("input")
    parser.add_argument("-o", "--output")
    parser.add_argument("--dpi", type=int, default=150)
    parser.add_argument("--quality", type=int, default=85)

    args = parser.parse_args()

    if args.dpi < 1:
        parser.error("DPI must be positive.")

    if not 1 <= args.quality <= 100:
        parser.error("JPEG quality must be between 1 and 100.")

    source = Path(args.input)

    output = args.output or str(
        source.with_name(source.stem + "_compressed.pdf")
    )

    compress_pdf(
        args.input,
        output,
        args.dpi,
        args.quality
    )
