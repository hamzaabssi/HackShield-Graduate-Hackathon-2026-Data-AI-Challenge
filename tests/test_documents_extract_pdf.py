
import pytest
import pymupdf

from vericlaim.documents.extract_pdf import extract_text, extract_estimate


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        extract_text("missing.pdf")


def test_unsupported_format(tmp_path):
    file_path = tmp_path / "document.docx"
    file_path.write_text("Some content")

    with pytest.raises(ValueError, match="Only PDF and TXT"):
        extract_text(file_path)


def test_extract_text_from_txt(tmp_path):
    file_path = tmp_path / "estimate.txt"
    file_path.write_text("Repair estimate DEV-001", encoding="utf-8")

    result = extract_text(file_path)

    assert result == "Repair estimate DEV-001"


def test_extract_text_from_pdf(tmp_path):
    file_path = tmp_path / "estimate.pdf"

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((50, 50), "Repair estimate DEV-001")
    document.save(file_path)
    document.close()

    result = extract_text(file_path)

    assert "Repair estimate DEV-001" in result


def test_extract_estimate_information(tmp_path):
    file_path = tmp_path / "repair-estimate.txt"

    file_path.write_text(
        "Reference: DEV-001\n"
        "Date: 2026-11-18\n"
        "Amount: EUR 1850",
        encoding="utf-8"
    )

    result = extract_estimate(file_path)

    assert result["reference"] == "DEV-001"
    assert result["date"] == "2026-11-18"
    assert result["amount"] == "1850"
    assert "DEV-001" in result["raw_text"]


def test_missing_estimate_information(tmp_path):
    file_path = tmp_path / "empty-estimate.txt"
    file_path.write_text("No estimate information available.")

    result = extract_estimate(file_path)

    assert result["reference"] is None
    assert result["date"] is None
    assert result["amount"] is None


def test_empty_pdf_without_ocr_text(tmp_path, monkeypatch):
    file_path = tmp_path / "empty.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(file_path)
    document.close()

    class FakeTesseract:
        @staticmethod
        def image_to_string(image):
            return ""

    monkeypatch.setitem(
        __import__("sys").modules,
        "pytesseract",
        FakeTesseract
    )

    with pytest.raises(ValueError, match="No readable text"):
        extract_text(file_path)
