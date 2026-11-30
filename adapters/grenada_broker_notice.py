"""Read the dates and disposition in one public GARFIN insurance broker notice."""
from hashlib import sha256
from io import BytesIO
import re

from adapters.public_decision_pdf import download_decision_pdf, signed_date
from adapters.submission_status import SubmissionStatusError
from public_case_watch import GD_SOURCE, GD_URL, gd_observation


HOST = "www.garfin.gd"
PREFIX = "/index.php/publications/warnings/"
SLUG = re.compile(r"[0-9]{2}-[0-9]{2}-[0-9]{4}-notice-cancellation-of-registration-[a-z0-9]+(?:-[a-z0-9]+)*")
PRINTED_DATE = r"([A-Z][a-z]+) ([1-9][0-9]?), ([0-9]{4})"
FAIL = "The selected GARFIN notice does not confirm the broker, disposition and printed dates."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 5:
        raise ValueError("Select the GARFIN publication key, broker, disposition and two printed dates.")
    slug, broker, basis, event, notice = parts
    if (len(slug) > 180 or not SLUG.fullmatch(slug) or not 1 <= len(broker) <= 180 or not broker.isprintable()
            or broker != " ".join(broker.split())):
        raise ValueError("Use the publication key and the complete broker name from the notice.")
    gd_observation(".".join((basis, event, notice)))
    return slug, broker, basis, event, notice


def binding(reference):
    selector(reference)
    return sha256(("gd|" + reference).encode()).hexdigest()


def verify_notice(text, broker, basis, event, notice):
    # The catalogue title and URL can be dated one day earlier than the signed PDF.
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if lines[:2] != ["NOTICE", "CANCELLATION OF REGISTRATION"] or len(lines) < 9:
        raise SubmissionStatusError(FAIL)
    body = " ".join(lines[2:-1])
    decision, sep, signature = body.partition("The general public,")
    if (not sep or not signature.endswith("Executive Director Grenada Authority for the Regulations of Financial Institutions (GARFIN)")
            or body.count("Executive Director") != 1):
        raise SubmissionStatusError(FAIL)
    name = re.escape(broker)
    if basis == "expired":
        pattern = (rf"The registration certificate held by {name} \(insurance broker\) expired on {PRINTED_DATE}, "
                   r"and has not been renewed\. Therefore, the entity is not authorised to conduct insurance business\.?")
    else:
        pattern = (rf"{name} has requested that its registration be cancelled with effect from {PRINTED_DATE}\. "
                   r"Therefore, the Broker is no longer authorised to conduct insurance business\.")
    effective = re.fullmatch(pattern, decision.strip())
    dated = re.fullmatch(PRINTED_DATE, lines[-1])
    if not effective or not dated:
        raise SubmissionStatusError(FAIL)
    for found, expected in ((effective, event), (dated, notice)):
        month, day, year = found.groups()
        if signed_date(day, month, year) != expected:
            raise SubmissionStatusError(FAIL)


class BrokerRegistrationNotice:
    def status(self, reference):
        slug, broker, basis, event, notice = selector(reference)
        raw = download_decision_pdf(HOST, PREFIX + slug + "/download", "GARFIN")
        try:
            from pypdf import PdfReader
            from pypdf.errors import PyPdfError
        except ImportError:
            raise SubmissionStatusError("Install pypdf in the Core environment to read the GARFIN notice.") from None
        try:
            if not raw.startswith(b"%PDF-"):
                raise SubmissionStatusError(FAIL)
            # The published notices contain extra whitespace in their PDF object headers.
            doc = PdfReader(BytesIO(raw))
            if doc.is_encrypted or len(doc.pages) != 1:
                raise SubmissionStatusError(FAIL)
            text = doc.pages[0].extract_text()
            if not text or len(text) > 16000:
                raise SubmissionStatusError(FAIL)
        except (PyPdfError, ValueError, OSError, TypeError, IndexError, KeyError, NotImplementedError, RecursionError):
            raise SubmissionStatusError(FAIL) from None
        verify_notice(text, broker, basis, event, notice)
        evidence = gd_observation(".".join((basis, event, notice)))
        return {"state": evidence.pop("status"), **evidence, "source": GD_SOURCE, "source_url": GD_URL,
                "retrieval": "live", "events": []}
