"""Read published TPB decisions within a section or across consecutive quarters."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, datetime
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urlencode

from adapters.filing_soap import parse_xml
from adapters.submission_status import SubmissionStatusError
from public_case_watch import HK_DECISIONS as DECISIONS, HK_SOURCE as SOURCE


HOST = "www.ozp.tpb.gov.hk"
LIMIT = 2 * 1024 * 1024
REFERENCE = re.compile(r"(20[0-9]{2})-Q([1-4])\|(S16|S17|S12A)\|([A-Z0-9][A-Z0-9-]*(?:/[A-Z0-9][A-Z0-9-]*){2,6})")


HISTORY = re.compile(r"(20[0-9]{2})-Q([1-4])\.\.(20[0-9]{2})-Q([1-4])\|([A-Z0-9][A-Z0-9-]*(?:/[A-Z0-9][A-Z0-9-]*){2,6})")
SECTIONS = ("S16", "S17", "S12A")


def quarters(match):
    start = int(match[1]) * 4 + int(match[2]) - 1
    end = int(match[3]) * 4 + int(match[4]) - 1
    if int(match[1]) < 2019 or not 1 <= end - start + 1 <= 8 or len(match[5]) > 80:
        raise ValueError("Select one to eight consecutive quarters from 2019 and an exact application number.")
    return [(index // 4, index % 4 + 1) for index in range(start, end + 1)]


def binding(reference):
    match = HISTORY.fullmatch(reference)
    if match:
        # Extending the end quarter keeps the same watch.
        reference = f"history|{match[1]}-Q{match[2]}|{match[5]}"
    return sha256(f"hk|tpb|{reference}".encode()).hexdigest()


def matches_quarter(reference, stamp, section=None):
    when = date.fromisoformat(stamp)
    period = (when.year, (when.month - 1) // 3 + 1)
    history = HISTORY.fullmatch(reference)
    if history:
        return section in SECTIONS and period in quarters(history)
    match = REFERENCE.fullmatch(reference)
    return bool(section is None and match and period == (int(match[1]), int(match[2])))


def one_text(row, names):
    nodes = [child for child in row if child.tag in names]
    if len(nodes) != 1 or len(nodes[0]) or not (nodes[0].text or "").strip():
        raise SubmissionStatusError("Expected one published field in the planning decision.")
    return nodes[0].text.strip()


def report_root(raw):
    if len(raw) > LIMIT:
        raise SubmissionStatusError("The quarterly report exceeds the read limit.")
    return parse_xml(raw)


def section_decisions(root, year, quarter, section, application):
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
    return decisions


def decision_from_report(raw, year, quarter, section, application):
    decisions = section_decisions(report_root(raw), year, quarter, section, application)
    if not decisions:
        raise SubmissionStatusError("This application was not found in the selected section and quarter.")
    latest = max(decisions)
    states = decisions[latest]
    if len(states) != 1 or not states.issubset(DECISIONS):
        raise SubmissionStatusError("The most recent matching decision is ambiguous or unrecognized.")
    return {"state": next(iter(states)), "decision_date": latest.isoformat(), "events": []}


def read_report(year, quarter):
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
    return raw


def application_history(match):
    periods = quarters(match)
    history = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        reports = [pool.submit(read_report, *period) for period in periods]
        for (year, quarter), report in zip(periods, reports):
            root = report_root(report.result())
            for section in SECTIONS:
                decisions = section_decisions(root, year, quarter, section, match[5])
                for when, states in decisions.items():
                    if len(states) != 1 or not states.issubset(DECISIONS):
                        raise SubmissionStatusError("A matching decision is ambiguous or unrecognized.")
                    history.append({"section": section, "decision_date": when.isoformat(),
                                    "status": next(iter(states))})
    if not history:
        raise SubmissionStatusError("This application was not found in the selected quarters.")
    history.sort(key=lambda meeting: (meeting["decision_date"], SECTIONS.index(meeting["section"])))
    return {"state": history[-1]["status"], "decision_date": history[-1]["decision_date"],
            "history": history, "events": [], "source": SOURCE}


class HongKongPlanningDecision:
    def status(self, reference):
        history = HISTORY.fullmatch(reference)
        if history:
            return application_history(history)
        match = REFERENCE.fullmatch(reference)
        if not match or int(match[1]) < 2019 or len(match[4]) > 80:
            raise ValueError("Provide a quarter and section or a quarter range, and the exact application number.")
        year, quarter = int(match[1]), int(match[2])
        raw = read_report(year, quarter)
        return {**decision_from_report(raw, year, quarter, match[3], match[4]), "source": SOURCE}
