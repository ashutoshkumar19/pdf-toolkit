import pymupdf
import sys
from collections import Counter

pdf = pymupdf.open(sys.argv[1])

images = {}
occurrences = Counter()

for page_number, page in enumerate(pdf, start=1):
    for img in page.get_images(full=True):
        xref = img[0]

        if not xref:
            continue

        occurrences[xref] += 1

        if xref not in images:
            info = pdf.extract_image(xref)

            images[xref] = {
                "width": info["width"],
                "height": info["height"],
                "format": info["ext"],
                "size": len(info["image"]),
                "colorspace": img[5] if len(img) > 5 else "",
                "bpc": img[4] if len(img) > 4 else 0,
            }

unique_size = sum(x["size"] for x in images.values())

print("\n========== UNIQUE IMAGE ANALYSIS ==========")
print(f"Pages: {len(pdf)}")
print(f"Unique images: {len(images)}")
print(f"Image references: {sum(occurrences.values())}")
print(f"Unique image data: {unique_size / 1024**2:.2f} MB")

print("\n========== TOP 30 LARGEST IMAGES ==========")

largest = sorted(
    images.items(),
    key=lambda item: item[1]["size"],
    reverse=True
)[:30]

for xref, info in largest:
    print(
        f"XREF={xref:<6} "
        f"{info['width']}x{info['height']} "
        f"{info['format']:<6} "
        f"{info['size']/1024**2:8.2f} MB "
        f"Occurrences={occurrences[xref]}"
    )

print("\n========== IMAGE FORMATS ==========")

formats = Counter(x["format"] for x in images.values())

for fmt, count in formats.items():
    print(f"{fmt}: {count}")

print("============================================")
