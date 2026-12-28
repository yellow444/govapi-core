"""Bounded structure checks for public register PDFs."""
from hashlib import sha256
from io import BytesIO

from adapters.submission_status import SubmissionStatusError


PDF_LIMIT = 8 * 1024 * 1024


def verify_pdf(raw):
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        raise SubmissionStatusError("Install pypdf in the Core environment.") from None
    try:
        if not raw.startswith(b"%PDF-") or not raw.rstrip().endswith(b"%%EOF"):
            raise ValueError
        pdf = PdfReader(BytesIO(raw), strict=True)
        if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 100:
            raise ValueError
        if not any(page.get("/Contents") is not None for page in pdf.pages):
            raise ValueError
    except (PyPdfError, ValueError, TypeError, KeyError, IndexError, OSError, RecursionError, NotImplementedError):
        raise SubmissionStatusError("The public document is not a readable, unencrypted PDF.") from None
    return {"pdf_pages": len(pdf.pages), "pdf_sha256": sha256(raw).hexdigest()}
