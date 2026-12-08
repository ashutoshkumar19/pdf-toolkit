import argparse
import os
import io
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED

import pymupdf
from PIL import Image


def compress_image_worker(task):
    """
    Runs inside a separate process.
    Receives image bytes and returns optimized JPEG bytes.
    Does not access or modify the PDF.
    """
    xref, data, quality = task

    try:
        with Image.open(io.BytesIO(data)) as source:

            if source.format != "JPEG":
                return xref, None

            output = io.BytesIO()

            source.save(
                output,
                format="JPEG",
                quality=quality,
                optimize=True,
                progressive=True,
                subsampling=0,
                icc_profile=source.info.get("icc_profile"),
            )

            result = output.getvalue()

            if len(result) >= len(data):
                return xref, None

            return xref, result

    except Exception as error:
        return xref, ("ERROR", str(error))


def compress_pdf(input_file, output_file, quality=85, workers=0):

    source = Path(input_file).resolve()
    destination = Path(output_file).resolve()

    if not source.exists():
        raise FileNotFoundError(source)

    if source == destination:
        raise ValueError("Input and output must be different.")

    destination.parent.mkdir(parents=True, exist_ok=True)

    cpu_count = os.cpu_count() or 2

    # Leave some CPU capacity for macOS and other applications.
    if workers == 0:
        workers = min(8, max(1, cpu_count - 1))

    if workers < 1:
        raise ValueError("Workers must be at least 1.")

    original_size = source.stat().st_size

    print(f"CPU logical cores: {cpu_count}")
    print(f"Compression workers: {workers}")
    print(f"Original PDF: {original_size / 1024**2:.2f} MB")

    start_time = time.time()

    doc = pymupdf.open(source)

    # Collect unique image XREFs.
    image_refs = {}

    for page_index, page in enumerate(doc):
        for image in page.get_images(full=True):

            xref = image[0]
            soft_mask = image[1]

            if xref > 0 and xref not in image_refs:
                image_refs[xref] = {
                    "page": page_index,
                    "soft_mask": soft_mask,
                }

    print(f"\nUnique images found: {len(image_refs)}")

    processed = 0
    skipped = 0
    failed = 0
    saved_bytes = 0

    refs_iterator = iter(image_refs.items())

    # Keep at most 2 tasks per worker in flight.
    max_in_flight = workers * 2

    pending = {}
    exhausted = False

    with ProcessPoolExecutor(max_workers=workers) as executor:

        while pending or not exhausted:

            # Dispatch tasks without allowing an unbounded queue.
            while len(pending) < max_in_flight and not exhausted:

                try:
                    xref, details = next(refs_iterator)
                except StopIteration:
                    exhausted = True
                    break

                # Safest initial approach: leave masked images untouched.
                if details["soft_mask"] > 0:
                    skipped += 1
                    continue

                try:
                    extracted = doc.extract_image(xref)

                    if extracted["ext"].lower() not in ("jpg", "jpeg"):
                        skipped += 1
                        continue

                    original_data = extracted["image"]

                    future = executor.submit(
                        compress_image_worker,
                        (xref, original_data, quality)
                    )

                    pending[future] = {
                        "page": details["page"],
                        "original_size": len(original_data),
                    }

                except Exception as error:
                    skipped += 1
                    print(f"XREF {xref}: extraction failed: {error}")

            if not pending:
                continue

            # Wait for at least one worker to finish.
            completed, _ = wait(
                pending,
                return_when=FIRST_COMPLETED
            )

            for future in completed:

                details = pending.pop(future)

                try:
                    xref, result = future.result()

                    if isinstance(result, tuple) and result[0] == "ERROR":
                        failed += 1
                        print(f"XREF {xref}: {result[1]}")
                        continue

                    if result is None:
                        skipped += 1
                        continue

                    # Only the main process modifies the PDF.
                    page = doc[details["page"]]

                    page.replace_image(
                        xref,
                        stream=result
                    )

                    old_size = details["original_size"]
                    new_size = len(result)

                    saved_bytes += old_size - new_size
                    processed += 1

                    print(
                        f"[{processed}] XREF {xref}: "
                        f"{old_size / 1024:.1f} KB -> "
                        f"{new_size / 1024:.1f} KB "
                        f"({(1 - new_size / old_size) * 100:.1f}% saved)"
                    )

                except Exception as error:
                    failed += 1
                    print(f"Worker/result error: {error}")

    print("\nSaving optimized PDF...")

    doc.save(
        destination,
        garbage=4,
        deflate=True,
        use_objstms=1,
    )

    doc.close()

    final_size = destination.stat().st_size
    elapsed = time.time() - start_time

    reduction = (1 - final_size / original_size) * 100

    print("\n========== COMPRESSION REPORT ==========")
    print(f"Original size:       {original_size / 1024**2:.2f} MB")
    print(f"Final size:          {final_size / 1024**2:.2f} MB")
    print(f"Reduction:           {reduction:.2f}%")
    print(f"Images optimized:    {processed}")
    print(f"Images skipped:      {skipped}")
    print(f"Images failed:       {failed}")
    print(f"Image bytes saved:   {saved_bytes / 1024**2:.2f} MB")
    print(f"Workers used:        {workers}")
    print(f"Time taken:          {elapsed / 60:.2f} minutes")
    print(f"Output:              {destination}")
    print("========================================")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Multiprocess PDF image compressor"
    )

    parser.add_argument("input")

    parser.add_argument("-o", "--output")

    parser.add_argument(
        "--quality",
        type=int,
        default=85
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=0,
        help="Number of worker processes. 0 = automatic."
    )

    args = parser.parse_args()

    if not 1 <= args.quality <= 100:
        parser.error("Quality must be between 1 and 100.")

    source = Path(args.input)

    output = args.output or str(
        source.with_name(source.stem + "_optimized.pdf")
    )

    compress_pdf(
        args.input,
        output,
        quality=args.quality,
        workers=args.workers
    )

