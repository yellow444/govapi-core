"""Read the latest matching decision within one published TPB quarter and statutory section."""

from contextlib import closing
from datetime import datetime
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urlencode

from adapters.filing_soap import parse_xml
from adapters.submission_status import SubmissionStatusError


HOST = "www.ozp.tpb.gov.hk"
SOURCE = "DATA.GOV.HK · Planning Applications Considered by the Town Planning Board · © Town Planning Board, Hong Kong SAR Government"
LIMIT = 2 * 1024 * 1024
REFERENCE = re.compile(r"(20[0-9]{2})-Q([1-4])\|(S16|S17|S12A)\|([A-Z0-9][A-Z0-9-]*(?:/[A-Z0-9][A-Z0-9-]*){2,6})")
DECISIONS = {
    "Agreed", "Approved", "Approved/Agreed", "Approved on a temporary basis", "Approved with condition(s)",
    "Approved with condition(s) on a temporary basis", "Deferred", "Not agreed", "Not to consider",
    "Partially agreed", "Partially approved", "Partially approved/Partially agreed", "Rejected", "Rejected/Not agreed",
}


def one_text(row, names):
    nodes = [child for child in row if child.tag in names]
    if len(nodes) != 1 or len(nodes[0]) or not (nodes[0].text or "").strip():
        raise SubmissionStatusError("Expected one published field in the planning decision.")
    return nodes[0].text.strip()


def decision_from_report(raw, year, quarter, section, application):
    if len(raw) > LIMIT:
        raise SubmissionStatusError("The quarterly report exceeds the read limit.")
    root = parse_xml(raw)
    sections = root.findall(section)
    if root.tag != "Planning_Applications" or len(sections) != 1:
        raise SubmissionStatusError("The selected section is unavailable in this report.")
    decisions = {}
    for row in sections[0].findall("Application"):
        # A malformed or duplicated identifier must never attach another record's decision to this alias.
        numbers = row.findall("ApplicationNo")
        if not any((n.text or "").strip() == application for n in numbers):
            continue
        if len(numbers) != 1 or len(numbers[0]):
            raise SubmissionStatusError("The application identifier is ambiguous.")
        text = one_text(row, {"Decision_Date"})
        try:
            when = datetime.strptime(text, "%d/%m/%Y").date()
        except ValueError:
            raise SubmissionStatusError("Invalid published decision date.") from None
        if when.year != year or (when.month - 1) // 3 + 1 != quarter:
            raise SubmissionStatusError("The decision date does not belong to the selected quarter.")
        state = one_text(row, {"Decision_ENG", "Decision"})
        decisions.setdefault(when, set()).add(state)
    if not decisions:
        raise SubmissionStatusError("This application was not found in the selected section and quarter.")
    latest = max(decisions)
    states = decisions[latest]
    if len(states) != 1 or not states.issubset(DECISIONS):
        raise SubmissionStatusError("The most recent matching decision is ambiguous or unrecognized.")
    return {"state": next(iter(states)), "decision_date": latest.isoformat(), "events": []}


class HongKongPlanningDecision:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference)
        if not match or int(match[1]) < 2019 or len(match[4]) > 80:
            raise ValueError("Provide the report quarter, statutory section and exact application number.")
        year, quarter = int(match[1]), int(match[2])
        path = "/api/APPStatistic?" + urlencode({"year": year, "quarter": quarter, "type": "xml"})
        try:
            with closing(HTTPSConnection(HOST, timeout=15)) as connection:
                connection.request("GET", path, headers={"Accept": "application/xml", "User-Agent": "GovAPI-Core/1"})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("The selected TPB quarterly report is unavailable.")
                    raw = response.read(LIMIT + 1)
        except (OSError, HTTPException):
            raise SubmissionStatusError("Could not read the Town Planning Board's report.") from None
        return {**decision_from_report(raw, year, quarter, match[3], match[4]), "source": SOURCE}
