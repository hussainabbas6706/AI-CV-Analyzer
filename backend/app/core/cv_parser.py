from io import BytesIO

from docx import Document
from pypdf import PdfReader


class CvParseError(ValueError):
    pass


def parse_cv_bytes(*, content: bytes, mime_type: str) -> str:
    if mime_type == "application/pdf":
        try:
            reader = PdfReader(BytesIO(content))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as exc:
            raise CvParseError("Failed to parse PDF CV") from exc
    elif mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        try:
            document = Document(BytesIO(content))
            text = "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
                if paragraph.text.strip()
            )
        except Exception as exc:
            raise CvParseError("Failed to parse DOCX CV") from exc
    else:
        raise CvParseError(f"Unsupported CV MIME type: {mime_type}")

    normalized = "\n".join(line.strip() for line in text.splitlines())
    normalized = "\n".join(line for line in normalized.splitlines() if line)
    if not normalized:
        raise CvParseError("CV contains no extractable text")
    return normalized
