
from io import BytesIO

import pytest
from pypdf import PdfWriter

from app.services.rag.document_processor import (
    DocumentProcessor,
    DocumentProcessingError,
)


@pytest.fixture
def processor():
    return DocumentProcessor()



def create_pdf(path, page_texts):
    from pypdf.generic import (
        DecodedStreamObject,
        DictionaryObject,
        NameObject,
    )

    writer = PdfWriter()

    for text in page_texts:
        page = writer.add_blank_page(width=612, height=792)

        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
            NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
        })

        font_ref = writer._add_object(font)

        resources = DictionaryObject({
            NameObject("/Font"): DictionaryObject({
                NameObject("/F1"): font_ref,
            })
        })

        page[NameObject("/Resources")] = resources

        escaped = (
            text.replace("\\", "\\\\")
            .replace("(", "\\(")
            .replace(")", "\\)")
        )

        stream = DecodedStreamObject()
        stream.set_data(
            f"BT /F1 12 Tf 50 700 Td ({escaped}) Tj ET".encode(
                "latin-1"
            )
        )

        page[NameObject("/Contents")] = writer._add_object(stream)

    with path.open("wb") as file:
        writer.write(file)



def test_clean_text(processor):
    result = processor.clean_text(
        "  NOVA   PDF\r\n\r\n\r\nTesting\x00  "
    )

    assert result == "NOVA PDF\n\nTesting"


def test_missing_file(processor, tmp_path):
    with pytest.raises(DocumentProcessingError):
        processor.process_pdf(tmp_path / "missing.pdf")


def test_empty_file(processor, tmp_path):
    path = tmp_path / "empty.pdf"
    path.write_bytes(b"")

    with pytest.raises(DocumentProcessingError):
        processor.process_pdf(path)


def test_invalid_pdf_header(processor, tmp_path):
    path = tmp_path / "invalid.pdf"
    path.write_bytes(b"NOT A PDF FILE")

    with pytest.raises(DocumentProcessingError):
        processor.process_pdf(path)


def test_wrong_extension(processor, tmp_path):
    path = tmp_path / "document.txt"
    path.write_text("NOVA test")

    with pytest.raises(DocumentProcessingError):
        processor.process_pdf(path)


def test_valid_pdf_page_count(processor, tmp_path):
    path = tmp_path / "valid.pdf"
    create_pdf(path, ["NOVA PDF evaluation"])

    result = processor.process_pdf(path)

    assert result["total_pages"] == 1
    assert result["processed_pages"] == 1
    assert result["total_characters"] > 0


def test_scanned_or_empty_pdf_rejected(processor, tmp_path):
    path = tmp_path / "scanned.pdf"
    create_pdf(path, [""])

    with pytest.raises(
        DocumentProcessingError,
        match="No extractable text",
    ):
        processor.process_pdf(path)


def test_page_limit(processor, tmp_path):
    path = tmp_path / "too_many_pages.pdf"
    create_pdf(
        path,
        ["NOVA"] * (processor.MAX_PAGES + 1),
    )

    with pytest.raises(
        DocumentProcessingError,
        match="200-page limit",
    ):
        processor.process_pdf(path)


def test_encrypted_pdf_rejected(processor, tmp_path):
    path = tmp_path / "encrypted.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.encrypt("nova-test-password")

    with path.open("wb") as file:
        writer.write(file)

    with pytest.raises(
        DocumentProcessingError,
        match="Encrypted PDFs",
    ):
        processor.process_pdf(path)


def test_file_size_limit(processor, tmp_path):
    path = tmp_path / "oversized.pdf"

    with path.open("wb") as file:
        file.write(b"%PDF-")
        file.truncate(processor.MAX_FILE_SIZE + 1)

    with pytest.raises(
        DocumentProcessingError,
        match="20 MB file size limit",
    ):
        processor.process_pdf(path)
