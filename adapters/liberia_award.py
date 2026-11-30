"""Read an active award in a single PPCC compiled release from the Liberia guest portal."""

from hashlib import sha256
from pathlib import Path
import re

from adapters.ocds_archive import pinned_release
from adapters.submission_status import SubmissionStatusError
from public_case_watch import LIBERIA_AWARD, LIBERIA_SOURCE, liberia_award_times


ORIGIN = "https://eprocurement.ppcc.gov.lr"
RESOURCE = "/ocds/services/release/mergereleases/"
LIMIT = 2 * 1024 * 1024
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


class LiberiaAward:
    def __init__(self, directory):
        path = Path(directory).expanduser() if directory else None
        if path is None or not path.is_absolute():
            raise ValueError("Set GOVAPI_LR_AWARD_DIR to an absolute directory outside Git.")
        self.directory = path.resolve()
        if not self.directory.is_dir() or any((p / ".git").exists() for p in (self.directory, *self.directory.parents)):
            raise ValueError("Set GOVAPI_LR_AWARD_DIR to an existing directory outside Git.")

    def status(self, reference):
        fields = selector(reference)
        return read_award(pinned_release(self.directory, fields[0], LIMIT), fields)
