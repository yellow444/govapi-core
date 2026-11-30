"""Read WIPO's public case summary for one selected national domain dispute."""
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urlencode

from adapters.public_decision_pdf import signed_date
from adapters.submission_status import SubmissionStatusError
from public_case_watch import WIPO_CASES, WIPO_LABELS, WIPO_SOURCES


LIMIT = 384 * 1024
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
MISMATCH = "WIPO did not confirm the selected case, domain, complainant and outcome."


def selector(reference, country="qa"):
    parts = reference.split("|")
    if country not in WIPO_CASES or len(parts) != 3:
        raise ValueError("Select the assigned WIPO case number, domain and complainant.")
    case, domain, party = parts
    if (not re.fullmatch(rf"D{country.upper()}20[0-9]{{2}}-[0-9]{{4}}", case)
            or len(domain) > 253 or not re.fullmatch(rf"(?:{LABEL}\.)+{country}", domain)
            or not 1 <= len(party) <= 180 or not party.isprintable() or party != " ".join(party.split())):
        raise ValueError("Use the WIPO case number, lowercase national domain and complete complainant name.")
    return case, domain, party


def binding(reference, country="qa"):
    return sha256((country + "|wipo|" + "|".join(selector(reference, country))).encode()).hexdigest()


def read_summary(raw, case, domain, party, country="qa"):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment to read WIPO summaries.") from None
    if len(raw) > LIMIT:
        raise SubmissionStatusError(MISMATCH)
    try:
        doc = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
        heading, = doc.find_all("h1")
        subtitle = heading.find_next_sibling()
        table = subtitle.find_next_sibling() if subtitle else None
        if (heading.get_text(strip=True) != "Case Details for WIPO Case " + case
                or not subtitle or subtitle.name != "h2" or subtitle.get_text(strip=True) != "WIPO Case Summary"
                or not table or table.name != "table"):
            raise ValueError
        fields = {}
        for row in table.find_all("tr"):
            label, value = row.find_all("td", recursive=False)
            key = label.get_text(" ", strip=True)
            if key in fields:
                raise ValueError
            fields[key] = value
        def field(name):
            return " ".join(fields[name].get_text(" ", strip=True).split())

        if field("WIPO Case Number") != case or field("Domain name(s)").lower() != domain or field("Complainant") != party:
            raise ValueError
        decision = field("Decision")
        links = fields["Decision"].find_all("a")
        code = {"Transfer": "transfer", "Terminated": "terminated", "Complaint denied": "denied"}.get(decision)
        if code not in WIPO_CASES[country][1]:
            raise ValueError
        if code == "terminated" and not links and "Decision Date" not in fields:
            return {"state": WIPO_LABELS["terminated"]}
        if code == "terminated" or len(links) != 1 or links[0].get("href") != "/amc/en/domains/search/text.jsp?case=" + case:
            raise ValueError
        date = re.fullmatch(r"([A-Z][a-z]+) ([1-9][0-9]?), ([0-9]{4})", field("Decision Date"))
        if not date:
            raise ValueError
        return {"state": WIPO_LABELS[code], "decision_date": signed_date(date[2], date[1], date[3])}
    except (KeyError, ValueError, UnicodeError, RecursionError):
        raise SubmissionStatusError(MISMATCH) from None


class WipoDomainCase:
    def __init__(self, country="qa"):
        self.country = country

    def binding(self, reference):
        return binding(reference, self.country)

    def status(self, reference):
        case, domain, party = selector(reference, self.country)
        connection = HTTPSConnection("www.wipo.int", timeout=12)
        try:
            # WIPO's public “View Case Details” search form accepts only the case number.
            connection.request("POST", "/amc/en/domains/search/case.jsp", body=urlencode({"case": case}),
                               headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "text/html",
                                        "User-Agent": "GovAPI-Core/1"})
            with connection.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The WIPO case summary is unavailable.")
                raw = response.read(LIMIT + 1)
        except (HTTPException, OSError):
            raise SubmissionStatusError("Could not reach WIPO's public case search.") from None
        finally:
            connection.close()
        source, url = WIPO_SOURCES[self.country]
        return {**read_summary(raw, case, domain, party, self.country), "source": source, "source_url": url,
                "retrieval": "live", "environment": "prod", "events": []}
