import pytest

from app.core.file_validation import FileValidationError, validate_cv_file


def test_pdf_file_is_valid(monkeypatch) -> None:
    monkeypatch.setenv("CV_MAX_SIZE_MB", "15")
    monkeypatch.setenv("B2_ENDPOINT", "https://example.invalid")
    monkeypatch.setenv("B2_BUCKET", "test")
    monkeypatch.setenv("B2_ACCESS_KEY", "test")
    monkeypatch.setenv("B2_SECRET_KEY", "test")

    assert validate_cv_file("resume.pdf", "application/pdf", 1024) == (
        ".pdf",
        "application/pdf",
    )


def test_unsupported_file_is_rejected(monkeypatch) -> None:
    monkeypatch.setenv("CV_MAX_SIZE_MB", "15")
    monkeypatch.setenv("B2_ENDPOINT", "https://example.invalid")
    monkeypatch.setenv("B2_BUCKET", "test")
    monkeypatch.setenv("B2_ACCESS_KEY", "test")
    monkeypatch.setenv("B2_SECRET_KEY", "test")

    with pytest.raises(FileValidationError):
        validate_cv_file("resume.txt", "text/plain", 1024)


def test_oversized_file_is_rejected(monkeypatch) -> None:
    monkeypatch.setenv("CV_MAX_SIZE_MB", "1")
    monkeypatch.setenv("B2_ENDPOINT", "https://example.invalid")
    monkeypatch.setenv("B2_BUCKET", "test")
    monkeypatch.setenv("B2_ACCESS_KEY", "test")
    monkeypatch.setenv("B2_SECRET_KEY", "test")

    with pytest.raises(FileValidationError):
        validate_cv_file("resume.pdf", "application/pdf", 2 * 1024 * 1024)
