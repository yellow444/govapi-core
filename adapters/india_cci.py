"""Read a matched Section 31 combination approval from CCI's public register and original order."""

from datetime import datetime
from html import unescape
from http.client import HTTPException, HTTPSConnection
import json
import re
from urllib.parse import urlencode

from adapters.public_decision_pdf import MONTHS, read_decision_pages, signed_date
from adapters.submission_status import SubmissionStatusError
from public_case_watch import CCI_APPROVAL, CCI_SOURCE


HOST = "www.cci.gov.in"
REGISTER = "/combination/orders-section31"
NUMBER = r"C-20[0-9]{2}/(?:0[1-9]|1[0-2])/[1-9][0-9]{0,5}"
REFERENCE = re.compile(r"(" + NUMBER + r")\|([A-Za-z0-9][A-Za-z0-9_-]{0,149}\.pdf)")
HEADER = re.compile(r"^(?:Page 1 of \d+ )?(?:NON-CONFIDENTIAL )?COMPETITION COMMISSION OF INDIA "
                    r"Combination Registration No\.?\s*:?\s*(" + NUMBER + r") "
                    r"(?:Date[d]?\s*:?\s*)?(\d{1,2})(?:st|nd|rd|th)? ("
                    + "|".join(MONTHS) + r"),? (20\d\d)\b", re.I)
ORDER = re.compile(r"\bOrder under Section 31\s*\(1\) of the Competition Act,? 2002\b", re.I)
APPROVAL = re.compile(r"(?:^|[.] )(?:Therefore|Accordingly), the Commission approves the (?:Proposed )?Combination "
                      r"under Section 31\s*\(1\) of the Act\.", re.I)


def _register_row(number):
    query = urlencode({"draw": 1, "start": 0, "length": 2, "search_type": "", "searchString": number})
    connection = HTTPSConnection(HOST, timeout=6)
    try:
        connection.request("GET", REGISTER + "?" + query, headers={"Accept": "application/json",
                           "X-Requested-With": "XMLHttpRequest", "User-Agent": "GovAPI-Core/1"})
        with connection.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise SubmissionStatusError("CCI did not return its decision register.")
            raw = response.read(131073)
        if len(raw) > 131072:
            raise SubmissionStatusError("The CCI decision search exceeded the read limit.")
        result = json.loads(raw)
        row, = result["data"]
        if result["recordsFiltered"] != 1 or row["combination_no"] != number or row["order_status"] != "Approved":
            raise ValueError
    except (KeyError, ValueError, TypeError, OSError, HTTPException, RecursionError):
        raise SubmissionStatusError("CCI did not return one matching approved combination.") from None
    finally:
        connection.close()
    return row


class IndiaCombinationApproval:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference or "")
        if not match:
            raise ValueError("Use the full CCI registration number and original PDF filename separated by |.")
        number, filename = match.groups()
        path = "images/caseorders/en/" + filename
        row = _register_row(number)
        try:
            files = json.loads(unescape(row["order_file_content"]))
            order, = [item for item in files if item["title"] == "Section 31 Order"]
            if order["file_name"] != path:
                raise ValueError
            decision_date = datetime.strptime(row["decision_date"], "%d/%m/%Y").date().isoformat()
        except (KeyError, AttributeError, ValueError, TypeError, RecursionError):
            raise SubmissionStatusError("The register did not identify the configured dated Section 31 order.") from None
        first, previous, last = read_decision_pages(HOST, "/" + path, "CCI", (0, -2, -1))
        first = " ".join(first.split())
        end = " ".join(" ".join(dict.fromkeys((previous, last))).split())
        header = HEADER.match(first)
        if (not header or header[1] != number or signed_date(*header.groups()[1:]) != decision_date
                or not ORDER.search(first) or len(APPROVAL.findall(end)) != 1):
            raise SubmissionStatusError("The original order did not confirm this combination, decision date and approval.")
        return {"state": CCI_APPROVAL, "decision_date": decision_date, "source": CCI_SOURCE, "events": []}
