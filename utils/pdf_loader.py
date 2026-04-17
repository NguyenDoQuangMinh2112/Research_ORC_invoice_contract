from pathlib import Path
import tempfile

import pypdfium2 as pdfium


def pdf_to_images(pdf_path):

    source_path = Path(pdf_path)

    if not source_path.exists():

        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    output_dir = Path(tempfile.mkdtemp(prefix="pdf_pages_"))

    image_paths = []

    pdf = pdfium.PdfDocument(str(source_path))

    try:

        for i in range(len(pdf)):

            page = pdf.get_page(i)

            try:

                image = page.render(scale=2).to_pil()

            finally:

                page.close()

            path = output_dir / f"{source_path.stem}_page_{i}.png"

            image.save(path, "PNG")

            image_paths.append(str(path))

    finally:

        pdf.close()

    return image_paths