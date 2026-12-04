
import pymupdf
import sys

pdf = pymupdf.open(sys.argv[1])

total_images = 0
total_image_bytes = 0
total_fonts = set()

print(f"Pages: {len(pdf)}")

for page_num, page in enumerate(pdf):
    images = page.get_images(full=True)
    fonts = page.get_fonts(full=True)

    total_images += len(images)

    for image in images:
        xref = image[0]
        data = pdf.extract_image(xref)

        total_image_bytes += len(data["image"])

    for font in fonts:
        total_fonts.add(font[3])

    print(
        f"Page {page_num + 1}: "
        f"Images={len(images)}, "
        f"Fonts={len(fonts)}, "
        f"Text characters={len(page.get_text())}"
    )

print("\n========== PDF ANALYSIS ==========")
print(f"Total images: {total_images}")
print(f"Unique fonts: {len(total_fonts)}")
print(f"Embedded image bytes: {total_image_bytes / 1024 / 1024:.2f} MB")
print("Fonts:", ", ".join(sorted(total_fonts)))
print("==================================")

