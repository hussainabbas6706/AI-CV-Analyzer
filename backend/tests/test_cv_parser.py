from io import BytesIO

from docx import Document

from app.core.cv_parser import CvParseError, parse_cv_bytes


def test_parse_pdf_cv_bytes() -> None:
    stream = b"BT /F1 12 Tf 72 720 Td (Candidate Name) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n"
        + stream
        + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode())
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode()
    )

    text = parse_cv_bytes(content=bytes(pdf), mime_type="application/pdf")

    assert "Candidate Name" in text


def test_parse_docx_cv_bytes() -> None:
    output = BytesIO()
    document = Document()
    document.add_paragraph("Candidate Name")
    document.add_paragraph("Python Developer")
    document.save(output)

    text = parse_cv_bytes(
        content=output.getvalue(),
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

    assert "Candidate Name" in text
    assert "Python Developer" in text


def test_parse_cv_rejects_unsupported_mime_type() -> None:
    try:
        parse_cv_bytes(content=b"resume", mime_type="text/plain")
    except CvParseError:
        return

    raise AssertionError("Unsupported MIME type should fail")
