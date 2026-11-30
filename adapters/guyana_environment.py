"""Read a published Guyana EPA environmental assessment exemption notice."""

from contextlib import closing
from datetime import datetime
from http.client import HTTPException, HTTPSConnection
from io import BytesIO
import json
import re

from adapters.submission_status import SubmissionStatusError


HOST = "epaguyana.org"
CATEGORY = 15  # EPA's public-notices collection.
STATE = "EIA exemption notice published"
SOURCE = "Environmental Protection Agency, Guyana · Public Notices"
REFERENCE = re.compile(r"([1-9][0-9]{0,9})\|(30-days-public-notice-[a-z0-9]+(?:-[a-z0-9]+)*)")
FIELDS = "id,slug,type,status,wpdmcategory,date_gmt,link"
PDF_LIMIT = 3 * 1024 * 1024


def fetch(path, mime, limit):
    try:
        with closing(HTTPSConnection(HOST, timeout=7)) as conn:
            conn.request("GET", path, headers={"Accept": mime, "User-Agent": "GovAPI-Core/1"})
            with conn.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != mime:
                    raise SubmissionStatusError("The EPA did not return the requested public document.")
                raw = response.read(limit + 1)
    except (OSError, HTTPException):
        raise SubmissionStatusError("Could not read the EPA public notice.") from None
    if len(raw) > limit:
        raise SubmissionStatusError("The EPA document exceeded the size limit.")
    return raw


def distinct_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate EPA metadata field")
    return fields


def notice_date(raw, identifier, slug):
    try:
        post = json.loads(raw, object_pairs_hook=distinct_fields)
        if (not isinstance(post, dict) or type(post.get("id")) is not int or post["id"] != int(identifier)
                or post.get("type") != "wpdmpro" or post.get("status") != "publish" or post.get("slug") != slug
                or post.get("link") != f"https://{HOST}/download/{slug}/"
                or not isinstance(post.get("wpdmcategory"), list) or CATEGORY not in post["wpdmcategory"]
                or not isinstance(post.get("date_gmt"), str)
                or not re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", post["date_gmt"])):
            raise ValueError
        return datetime.fromisoformat(post["date_gmt"]).date().isoformat()
    except (UnicodeError, ValueError, RecursionError):
        raise SubmissionStatusError("The EPA record does not identify the selected published notice.") from None


def confirm_exemption(text):
    # PDF text can split individual words and vary comma spacing.
    words = re.sub(r"[\s,]+", "", text.casefold())
    required = ("isthereforeexemptfromtherequirementtoconductanenvironmentalimpactassessment",
                "anypersonwhomaybeaffectedbytheproposedprojectmaylodgeanappeal",
                "(eianotrequired)withinthirty(30)daysofthepublicationofthisnotice",
                "environmentalassessmentboard")
    if any(phrase not in words for phrase in required):
        raise SubmissionStatusError("The document does not confirm the supported exemption and appeal notice.")


def check_pdf(raw):
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        raise SubmissionStatusError("Install the optional PDF reader in Core to read EPA notices.") from None
    if not raw.startswith(b"%PDF-") or len(raw) > PDF_LIMIT:
        raise SubmissionStatusError("Expected a bounded official EPA notice PDF.")
    try:
        document = PdfReader(BytesIO(raw), strict=True)
        if document.is_encrypted or not 1 <= len(document.pages) <= 8:
            raise SubmissionStatusError("Expected an unencrypted EPA notice of up to eight pages.")
        confirm_exemption(" ".join(page.extract_text() or "" for page in document.pages))
    except (PyPdfError, ValueError, KeyError, OSError, NotImplementedError, RecursionError):
        raise SubmissionStatusError("Could not read the layout of the EPA notice.") from None


class GuyanaExemptionNotice:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference) if isinstance(reference, str) and len(reference) <= 220 else None
        if not match:
            raise ValueError("Configure the numeric download ID and complete EPA notice slug.")
        identifier, slug = match.groups()
        metadata = fetch(f"/wp-json/wp/v2/wpdmpro/{identifier}?_fields={FIELDS}", "application/json", 16 * 1024)
        published = notice_date(metadata, identifier, slug)
        check_pdf(fetch(f"/download/{slug}/?wpdmdl={identifier}", "application/pdf", PDF_LIMIT))
        return {"state": STATE, "publication_date": published, "source": SOURCE, "events": []}
