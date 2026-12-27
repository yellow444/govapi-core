"""Read one public Brussels regional planning permit application."""
from hashlib import sha256
from datetime import datetime
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import BE_STATES as STATES


HOST = "openpermits.brussels"
LIMIT = 512 * 1024
REFERENCE = re.compile(r"[0-9]{1,3}/PU/[0-9]{1,12}")

REGIONAL_REFERENCE = "Référence régionale"
NOTIFICATION_DATE = "Décision (notification)"
STATUS_TITLE = "Statut de la demande:"


class _PermitDetails(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.canonicals = []
        self.statuses = []
        self.fields = {}
        self.label = None
        self.tag = None
        self.parts = []
        self.status_title = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "link" and "canonical" in (attrs.get("rel") or "").lower().split():
            self.canonicals.append(attrs.get("href"))
        elif tag == "tr":
            self.label = None
        elif tag == "th" or (tag == "td" and self.label in (REGIONAL_REFERENCE, NOTIFICATION_DATE)):
            self.tag, self.parts = tag, []
        elif tag == "button":
            title = attrs.get("title") or ""
            if title.startswith(STATUS_TITLE):
                self.tag, self.parts = tag, []
                self.status_title = title[len(STATUS_TITLE):].strip()
        elif tag == "br" and self.tag:
            self.parts.append(" ")

    def handle_data(self, data):
        if self.tag:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "tr":
            self.label = None
        if tag != self.tag:
            return
        value = " ".join("".join(self.parts).split())
        if tag == "th":
            self.label = value
        elif tag == "td":
            if self.label in self.fields:
                raise SubmissionStatusError("Ambiguous permit details in OpenPermits.")
            self.fields[self.label] = value
            self.label = None
        elif tag == "button":
            if self.status_title.casefold() != value.casefold():
                raise SubmissionStatusError("The public permit status is inconsistent.")
            self.statuses.append(value)
        self.tag = None


def binding(reference):
    return sha256(f"be|permit|{reference}".encode()).hexdigest()


def parse_permit(raw, reference):
    page = _PermitDetails()
    path = "/fr/_" + reference
    try:
        if len(raw) > LIMIT:
            raise ValueError
        page.feed(raw.decode("utf-8"))
        page.close()
        if (len(page.canonicals) != 1 or page.canonicals[0] not in (f"http://{HOST}{path}", f"https://{HOST}{path}")
                or page.fields.get(REGIONAL_REFERENCE) != reference
                or len(page.statuses) != 1 or page.statuses[0] not in STATES):
            raise ValueError
        result = {"state": page.statuses[0], "events": []}
        date = page.fields.get(NOTIFICATION_DATE)
        if date:
            if not re.fullmatch(r"[0-9]{2}-[0-9]{2}-[0-9]{4}", date):
                raise ValueError
            result["notification_date"] = datetime.strptime(date, "%d-%m-%Y").date().isoformat()
        return result
    except (ValueError, UnicodeError):
        raise SubmissionStatusError("No matching public permit with a supported status was found.") from None


class BrusselsPlanningPermit:
    def status(self, reference):
        if not isinstance(reference, str) or not REFERENCE.fullmatch(reference):
            raise ValueError("Use the regional PU application reference shown on OpenPermits.")
        connection = HTTPSConnection(HOST, timeout=12)
        try:
            connection.request("GET", "/fr/_" + reference, headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
            with connection.getresponse() as response:
                if response.status != 200:
                    raise SubmissionStatusError("The public Brussels permit record is unavailable.")
                return parse_permit(response.read(LIMIT + 1), reference)
        except (OSError, HTTPException):
            raise SubmissionStatusError("The Brussels OpenPermits service could not be reached.") from None
        finally:
            connection.close()
