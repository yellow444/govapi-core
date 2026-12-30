"""Read Luxembourg public petitions from the Chamber's portal or dated CSV."""
from contextlib import closing
import csv
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import io
import re
from urllib.parse import urlsplit

from adapters.public_cases import EXAMPLE, one_record, public_json
from adapters.submission_status import SubmissionStatusError
from public_case_watch import LU_STAGES


PUBLISHER = "Chambre des Députés du Grand-Duché de Luxembourg"
HOST = "download.data.public.lu"
STATES = {"CLOTUREE": "Closed", "RETIREE": "Withdrawn", "SEUIL_ATTEINT": "Threshold reached",
          "SEUIL_NON_ATTEINT": "Threshold not reached", "RECLASSEE_SEUIL_NON_ATTEINT": "Reclassified after threshold missed",
          "IRRECEVABLE": "Inadmissible", "RECLASSE_IRRECEVABLE": "Reclassified as inadmissible",
          "RECEVABLE": "Admissible", "RECLASSEE": "Reclassified", "EN_ATTENTE_DE_RESULTATS": "Awaiting results",
          "EN_ATTENTE_DE_SIGNATURE": "Awaiting signatures", "SIGNATURE_EN_COURS": "Collecting signatures"}


@lru_cache(maxsize=1)
def edition(path, modified):
    # Cache only petition numbers and published states for this file revision.
    limit = 8 * 1024 * 1024
    with closing(HTTPSConnection(HOST, timeout=20)) as connection:
        connection.request("GET", path, headers={"Accept": "text/csv"})
        with connection.getresponse() as response:
            if response.status != 200:
                raise SubmissionStatusError("The official CSV is unavailable.")
            raw = response.read(limit + 1)
    if len(raw) > limit:
        raise SubmissionStatusError("The edition exceeds the size limit.")
    statuses = {}
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    if not {"PETITION_NBR", "TYPE", "STATUS"} <= set(reader.fieldnames or ()):
        raise SubmissionStatusError("The publication schema changed.")
    for row in reader:
        number = row["PETITION_NBR"]
        if row["TYPE"] == "PUB" and re.fullmatch(r"[1-9][0-9]{0,9}", number or ""):
            statuses.setdefault(number, set()).add(row["STATUS"])
    return statuses


def binding(reference):
    if not re.fullmatch(r"live:[1-9][0-9]{0,9}", reference):
        raise ValueError("Use live: followed by a public petition number.")
    return sha256(f"lu|petition|{reference}".encode()).hexdigest()


def parse_stage(html, number):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(html, "html.parser")
    titles = page.find_all("title")
    if len(titles) != 1 or not titles[0].get_text(strip=True).startswith(f"Pétition n°{number} - "):
        raise ValueError("Petition number mismatch.")
    panels = page.select("petition-status-steps")
    if len(panels) not in (1, 2):
        raise ValueError("Missing or ambiguous petition stage.")
    stages = set()
    for panel in panels:
        titles = panel.select("p.title")
        if len(titles) != 1:
            raise ValueError("Ambiguous petition stage.")
        title = titles[0]
        for hint in title.select("span.visually-hidden"):
            hint.decompose()
        stages.add(" ".join(title.get_text(" ", strip=True).split()))
    if len(stages) != 1:
        raise ValueError("Conflicting petition stages.")
    return LU_STAGES[stages.pop()]


def live_stage(number):
    limit = 2 * 1024 * 1024
    try:
        with closing(HTTPSConnection("www.petitiounen.lu", timeout=15)) as connection:
            connection.request("GET", f"/fr/petition/{number}", headers={"Accept": "text/html"})
            with connection.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise ValueError
                raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError
        return parse_stage(raw.decode("utf-8"), number)
    except (ImportError, OSError, HTTPException, ValueError, KeyError, IndexError):
        raise SubmissionStatusError("No verified current stage for this petition.") from None


class LuxembourgPetition:
    def status(self, reference):
        if reference.startswith("live:"):
            binding(reference)
            return {"state": live_stage(reference[5:]), "events": []}
        if reference != EXAMPLE and not re.fullmatch(r"[1-9][0-9]{0,9}", reference):
            raise ValueError("Use the published petition number.")
        data = public_json("data.public.lu", "/api/1/datasets/liste-des-petitions/")
        try:
            if data["organization"]["name"] != PUBLISHER:
                raise ValueError
            file = one_record([row for row in data["resources"]
                               if row["format"] == "csv" and row["title"] == "102-petition.csv"])
            url = urlsplit(file["url"])
            if (url.scheme != "https" or url.netloc != HOST or url.query or url.fragment
                    or not re.fullmatch(r"/resources/[a-z0-9-]+/[0-9-]+/102-petition\.csv", url.path)):
                raise ValueError
            modified = file["last_modified"]
            day = datetime.fromisoformat(modified).date().isoformat()
            states = edition(url.path, modified)
            if reference == EXAMPLE:
                reference = max(states, key=int)
            match = states[reference]
            if len(match) != 1:
                raise ValueError
            label = STATES[next(iter(match))]
        except (KeyError, IndexError, TypeError, ValueError, OSError, HTTPException, csv.Error):
            raise SubmissionStatusError("The selected petition has no unambiguous state in the published edition.") from None
        return {"state": f"{label} (edition {day})", "events": []}
