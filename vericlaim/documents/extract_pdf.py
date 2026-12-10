
import re
from pathlib import Path

import pymupdf  # PyMuPDF


def extract_text(file_path):
    """
    Extract text from a PDF or TXT file.
    If a PDF has no readable text, try OCR.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = file_path.suffix.lower()

    if extension == ".txt":
        return file_path.read_text(encoding="utf-8")

    if extension != ".pdf":
        raise ValueError("Only PDF and TXT files are supported.")

    document = pymupdf.open(file_path)
    pages_text = []

    for page in document:
        pages_text.append(page.get_text())

    document.close()

    text = "\n".join(pages_text).strip()

    # Scanned PDF: try OCR if normal extraction found no text.
    if not text:
        try:
            import pytesseract
            from PIL import Image

            document = pymupdf.open(file_path)

            for page in document:
                pix = page.get_pixmap(dpi=200)
                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )
                pages_text.append(pytesseract.image_to_string(image))

            document.close()
            text = "\n".join(pages_text).strip()

        except ImportError:
            raise RuntimeError(
                "This PDF appears scanned. Install Pillow and configure Tesseract OCR."
            )

    if not text:
        raise ValueError("No readable text found in this document.")

    return text


def extract_estimate(file_path):
    """
    Extract basic information from a repair estimate.
    """

    text = extract_text(file_path)

    # Extract an estimate/reference number.
    reference = re.search(
    r"\b(DEV-\d+)\b",
    text,
    re.IGNORECASE
)

    # Extract a date.
    date = re.search(
        r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b",
        text
    )

    # Extract a monetary amount.
    amount = re.search(
        r"(?:€|EUR)\s*([\d\s.,]+)|([\d\s.,]+)\s*(?:€|EUR)",
        text,
        re.IGNORECASE
    )

    result = {
        "source_file": str(file_path),
        "reference": reference.group(1) if reference else None,
        "date": date.group(1) if date else None,
        "amount": None,
        "raw_text": text
    }

    if amount:
        value = amount.group(1) or amount.group(2)
        result["amount"] = value.strip()

    return result
