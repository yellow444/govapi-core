"""Read a pinned PPCC supplier award or a tender in the public OCP archive."""

import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.request import urlopen

from adapters.ocds_archive import pinned_release
from adapters.submission_status import SubmissionStatusError
from public_case_watch import LIBERIA_AWARD, LIBERIA_SOURCE, liberia_award_times
from public_case_watch import LIBERIA_ARCHIVE, LIBERIA_TENDER_SOURCE, liberia_awards_key, liberia_tender_observation
from public_case_watch import LIBERIA_UNPUBLISHED, liberia_terms_key
from public_case_watch import LIBERIA_DECISION, liberia_decision_key
from public_case_watch import liberia_supplier_key, liberia_supplier_observation
from public_case_watch import LIBERIA_BUYER, LIBERIA_TENDER_STATES, liberia_buyer_filters, liberia_buyer_key
from public_case_watch import liberia_deadline_matches
from public_case_watch import liberia_buyer_awards_key, liberia_buyer_awards_observation


ORIGIN = "https://eprocurement.ppcc.gov.lr"
RESOURCE = "/ocds/services/release/mergereleases/"
LIMIT = 2 * 1024 * 1024
ARCHIVE_REFERENCE = re.compile(r"[1-9][0-9]{0,19}|(?:award|supplier|buyer-awards):[0-9]{1,20}"
                               r"|buyer:[0-9]{1,20}(?:\?[a-z0-9=&-]+)?")
FAIL = "The PPCC export does not contain the selected active award for exactly one named supplier."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 6:
        raise ValueError("Select a PPCC export digest, OCID, tender ID, award ID, supplier ID and supplier name.")
    digest, ocid, tender, award, supplier, name = parts
    if (not re.fullmatch(r"[0-9a-f]{64}", digest)
            or not re.fullmatch(r"ocds-dwjm7l-[A-Za-z0-9_-]{1,100}", ocid)
            or any(not re.fullmatch(r"[0-9]{1,20}", v) for v in (tender, award, supplier))
            or not 1 <= len(name) <= 300 or not name.isprintable() or name != name.strip()):
        raise ValueError("Choose the exact Liberia PPCC release, award and named supplier.")
    return parts


def binding(reference):
    if reference.startswith("buyer:"):
        liberia_buyer_filters(reference)
    elif not ARCHIVE_REFERENCE.fullmatch(reference):
        selector(reference)
    return sha256(f"lr|{reference}".encode()).hexdigest()


def read_award(package, fields):
    _, ocid, tender, number, supplier, name = fields
    releases = package.get("releases")
    publisher = package.get("publisher")
    if (package.get("uri") != ORIGIN + RESOURCE + ocid + "/COMPILED" or package.get("version") != "1.1"
            or not isinstance(publisher, dict) or publisher.get("name") != "Liberia: PPCC"
            or not isinstance(releases, list) or len(releases) != 1 or not isinstance(releases[0], dict)):
        raise SubmissionStatusError(FAIL)
    release = releases[0]
    if (release.get("ocid") != ocid or release.get("tag") != ["compiled"] or release.get("initiationType") != "tender"
            or not isinstance(release.get("tender"), dict) or release["tender"].get("id") != tender
            or not isinstance(release.get("awards"), list) or not isinstance(release.get("parties"), list)):
        raise SubmissionStatusError(FAIL)
    awards = [award for award in release["awards"] if isinstance(award, dict) and award.get("id") == number]
    parties = [party for party in release["parties"] if isinstance(party, dict) and party.get("id") == supplier]
    if len(awards) != 1 or awards[0].get("status") != "active" or len(parties) != 1 or parties[0].get("name") != name:
        raise SubmissionStatusError(FAIL)
    suppliers = awards[0].get("suppliers")
    if (not isinstance(suppliers, list) or len(suppliers) != 1 or not isinstance(suppliers[0], dict)
            or suppliers[0].get("id") != supplier or suppliers[0].get("name") != name):
        raise SubmissionStatusError(FAIL)
    try:
        times = liberia_award_times(awards[0].get("date"), package.get("publishedDate"))
    except ValueError:
        raise SubmissionStatusError(FAIL) from None
    return {"state": LIBERIA_AWARD, "source": LIBERIA_SOURCE, **times, "events": []}


def download_archive():
    limit = 16 * 1024 * 1024
    with urlopen(LIBERIA_ARCHIVE, timeout=15) as response:
        raw = response.read(limit + 1)
        if response.status != 200 or len(raw) > limit:
            raise ValueError("Invalid PPCC archive response.")
    return raw


def archive_releases(raw):
    remaining = 128 * 1024 * 1024
    with gzip.GzipFile(fileobj=BytesIO(raw)) as archive:
        while line := archive.readline(LIMIT + 1):
            remaining -= len(line)
            if remaining < 0 or len(line) > LIMIT:
                raise ValueError("PPCC archive size limit exceeded.")
            yield json.loads(line)


def verify_release(release, number):
    if (release["ocid"] != "ocds-dwjm7l-" + number or release["tender"]["id"] != number
            or release["tag"] != ["compiled"] or release["initiationType"] != "tender"):
        raise ValueError("Invalid PPCC tender.")


def find_tender(raw, number):
    matched = None
    for release in archive_releases(raw):
        if release["ocid"] != "ocds-dwjm7l-" + number and release["tender"]["id"] != number:
            continue
        verify_release(release, number)
        if matched is not None:
            raise ValueError("Ambiguous PPCC tender.")
        matched = release
    if matched is None:
        raise ValueError("Tender not found in the PPCC archive.")
    return matched


def published_awards(release):
    for award in release.get("awards", []):
        suppliers = [{"id": row["id"], "name": row["name"]} for row in award["suppliers"]]
        yield {"id": award["id"], "status": award["status"], "date": award["date"],
               "suppliers": suppliers, "value": award["value"]}


def read_decision(raw, number):
    match = None
    for release in archive_releases(raw):
        tender_id = release["tender"]["id"]
        verify_release(release, tender_id)
        for award in release.get("awards", []):
            if award["id"] != number:
                continue
            if match is not None:
                raise ValueError("Ambiguous PPCC award ID.")
            match = {"award_id": number, "tender_id": tender_id, "status": award["status"],
                     "description": award.get("description"), "value": award["value"]}
            details = {"date": award["date"], "suppliers": [
                {"id": row["id"], "name": row["name"]} for row in award["suppliers"]]}
            liberia_awards_key([{**details, "id": number, "status": award["status"], "value": award["value"]}])
    if match is None:
        raise ValueError("PPCC award not found.")
    return {"state": LIBERIA_DECISION, "source": LIBERIA_TENDER_SOURCE, "source_url": LIBERIA_ARCHIVE,
            "retrieval": "public-archive", "decision": {**match, **details},
            "observation": liberia_decision_key(match), "events": []}


def read_buyer(raw, query):
    filters = liberia_buyer_filters(query)
    tenders = []
    seen = set()
    for release in archive_releases(raw):
        tender = release["tender"]
        number = tender["id"]
        verify_release(release, number)
        if number in seen or not re.fullmatch(r"[1-9][0-9]{0,19}", number):
            raise ValueError("Invalid or duplicate PPCC tender.")
        seen.add(number)
        buyer = release["buyer"]
        if not re.fullmatch(r"[0-9]{1,20}", buyer["id"]):
            raise ValueError("Invalid PPCC buyer.")
        if buyer["id"] != filters["buyer_id"]:
            continue
        category = tender["mainProcurementCategory"]
        status = tender.get("status")
        if category not in ("goods", "services", "works") or status not in (*LIBERIA_TENDER_STATES, None):
            raise ValueError("Invalid PPCC tender classification.")
        period = tender.get("tenderPeriod")
        deadline = None if period is None else period.get("endDate")
        if not liberia_deadline_matches(filters, deadline):
            continue
        if status != filters.get("status", status) or category != filters.get("category", category):
            continue
        tenders.append({"tender_id": number, "title": tender["title"], "buyer_name": buyer["name"].strip(),
                        "status": status, "category": category, "deadline": deadline})
    if not seen:
        raise ValueError("Empty PPCC archive.")
    tenders.sort(key=lambda row: row["tender_id"])
    deadlines = {row["tender_id"]: row["deadline"] for row in tenders}
    return {"state": LIBERIA_BUYER, "source": LIBERIA_TENDER_SOURCE, "source_url": LIBERIA_ARCHIVE,
            "retrieval": "public-archive", "buyer_search": {"filters": filters, "tenders": tenders},
            "observation": liberia_buyer_key({"query": query, "deadlines": deadlines}), "events": []}


def read_buyer_awards(raw, buyer_id):
    awards = []
    tenders = set()
    award_ids = set()
    for release in archive_releases(raw):
        number = release["tender"]["id"]
        verify_release(release, number)
        if number in tenders or not re.fullmatch(r"[1-9][0-9]{0,19}", number):
            raise ValueError("Invalid or duplicate PPCC tender.")
        tenders.add(number)
        buyer = release["buyer"]["id"]
        if not re.fullmatch(r"[0-9]{1,20}", buyer):
            raise ValueError("Invalid PPCC buyer.")
        for award in release.get("awards", []):
            if award["id"] in award_ids:
                raise ValueError("Ambiguous PPCC award ID.")
            award_ids.add(award["id"])
        if buyer == buyer_id:
            awards.extend({"tender_id": number, **award} for award in published_awards(release))
    if not tenders:
        raise ValueError("Empty PPCC archive.")
    value = liberia_buyer_awards_key({"buyer_id": buyer_id, "awards": awards})
    history = liberia_buyer_awards_observation(value)
    return {"state": history["status"], "source": LIBERIA_TENDER_SOURCE, "source_url": LIBERIA_ARCHIVE,
            "retrieval": "public-archive", "buyer_awards": history, "observation": value, "events": []}


def read_supplier(raw, supplier):
    awards = []
    seen = set()
    for release in archive_releases(raw):
        number = release["tender"]["id"]
        verify_release(release, number)
        if number in seen:
            raise ValueError("Ambiguous PPCC tender.")
        seen.add(number)
        for award in published_awards(release):
            if any(row["id"] == supplier for row in award["suppliers"]):
                awards.append({"tender_id": number, **award})
    if not seen:
        raise ValueError("Empty PPCC archive.")
    value = liberia_supplier_key({"supplier_id": supplier, "awards": awards})
    history = liberia_supplier_observation(value)
    return {"state": history["status"], "source": LIBERIA_TENDER_SOURCE, "source_url": LIBERIA_ARCHIVE,
            "retrieval": "public-archive", "supplier_history": history, "observation": value, "events": []}


def read_tender(release):
    tender = release["tender"]
    number = tender["id"]
    period = tender.get("tenderPeriod")
    deadline = None if period is None else period.get("endDate")
    amendments = sorted(tender.get("amendments", []), key=lambda row: row["id"])
    documents = sorted(tender.get("documents", []), key=lambda row: row["id"])
    changes = []
    for row in amendments:
        if row["releaseID"] != release["ocid"] + "-" + row["id"].split(" - ")[-1] + "-tenderAmendment":
            raise ValueError("Unexpected PPCC amendment reference.")
        changes.append(row["id"] + "@" + row["date"])
    files = []
    for row in documents:
        metadata = json.dumps(row, sort_keys=True, separators=(",", ":")).encode()
        files.append(row["id"] + "@" + sha256(metadata).hexdigest())
    status = tender.get("status", LIBERIA_UNPUBLISHED)
    value = "|".join((number, status, deadline or "", ",".join(changes), ",".join(files))).replace(":", "_")
    value += "|" + liberia_awards_key(list(published_awards(release)))
    buyer = release.get("buyer")
    budget = (release.get("planning") or {}).get("budget") or {}
    terms = {"buyer": None if buyer is None else {"id": buyer["id"], "name": buyer["name"]},
             "project_id": budget.get("projectID"), "budget": budget.get("amount"),
             "procurement_method": tender.get("procurementMethod"),
             "procurement_method_details": tender.get("procurementMethodDetails"),
             "has_enquiries": tender.get("hasEnquiries"), "award_period": tender.get("awardPeriod"),
             "description": tender.get("description"), "main_procurement_category": tender.get("mainProcurementCategory"),
             "submission_method": tender.get("submissionMethod"), "eligibility_criteria": tender.get("eligibilityCriteria"),
             "items": tender.get("items"), "value": tender.get("value"), "enquiry_period": tender.get("enquiryPeriod"),
             "number_of_tenderers": tender["numberOfTenderers"], "tenderers": tender.get("tenderers")}
    value += "|" + liberia_terms_key(terms)
    observation = liberia_tender_observation(value)
    period = observation["enquiry_period"]
    details = {"tender_id": number, "ocid": release["ocid"], "release_date": release["date"],
               "amendments": amendments, "documents": documents,
               "deadline": observation["deadline"], "awards": observation["awards"],
               "budget_matches_value": observation["budget_matches_value"],
               **{field: observation[field] for field in terms},
               "enquiry_period_valid": None if period is None else period["startDate"] <= period["endDate"]}
    return {"state": observation["status"], "source": LIBERIA_TENDER_SOURCE, "source_url": LIBERIA_ARCHIVE,
            "retrieval": "public-archive", "tender": details, "observation": value, "events": []}


class LiberiaAward:
    def __init__(self, directory):
        path = Path(directory).expanduser() if directory else None
        if path is None:
            self.directory = None
            return
        if not path.is_absolute():
            raise ValueError("Set GOVAPI_LR_AWARD_DIR to an absolute directory outside Git.")
        self.directory = path.resolve()
        if not self.directory.is_dir() or any((p / ".git").exists() for p in (self.directory, *self.directory.parents)):
            raise ValueError("Set GOVAPI_LR_AWARD_DIR to an existing directory outside Git.")

    def status(self, reference):
        if ARCHIVE_REFERENCE.fullmatch(reference):
            try:
                if reference.startswith("award:"):
                    return read_decision(download_archive(), reference.split(":")[1])
                if reference.startswith("buyer:"):
                    return read_buyer(download_archive(), reference)
                if reference.startswith("buyer-awards:"):
                    return read_buyer_awards(download_archive(), reference.split(":")[1])
                if reference.startswith("supplier:"):
                    return read_supplier(download_archive(), reference.split(":")[1])
                return read_tender(find_tender(download_archive(), reference))
            except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError) as exc:
                raise SubmissionStatusError("Could not verify the PPCC record in the 2026 archive.") from exc
        if self.directory is None:
            raise SubmissionStatusError("Set GOVAPI_LR_AWARD_DIR to read a pinned award.")
        fields = selector(reference)
        return read_award(pinned_release(self.directory, fields[0], LIMIT), fields)
