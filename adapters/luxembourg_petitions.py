"""Read the Chamber's dated publication of Luxembourg public petition states."""
from contextlib import closing
import csv
from datetime import datetime
from functools import lru_cache
from http.client import HTTPException, HTTPSConnection
import io
import re
from urllib.parse import urlsplit

from adapters.public_cases import EXAMPLE, one_record, public_json
from adapters.submission_status import SubmissionStatusError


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


class LuxembourgPetition:
    def status(self, reference):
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
