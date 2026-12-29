from pathlib import PurePath

import os


ALLOWED_CV_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class FileValidationError(ValueError):
    pass


def validate_cv_file(filename: str, content_type: str, size: int) -> tuple[str, str]:
    max_size_mb = int(os.getenv("CV_MAX_SIZE_MB", "15"))
    extension = PurePath(filename).suffix.lower()

    if extension not in ALLOWED_CV_TYPES:
        raise FileValidationError("Only PDF and DOCX CV files are supported")
    if size <= 0:
        raise FileValidationError("CV file is empty")
    max_size_bytes = max_size_mb * 1024 * 1024
    if size > max_size_bytes:
        raise FileValidationError(
            f"CV file exceeds the {max_size_mb} MB limit"
        )
    if content_type not in ALLOWED_CV_TYPES.values():
        raise FileValidationError("Unsupported CV MIME type")
    return extension, ALLOWED_CV_TYPES[extension]
