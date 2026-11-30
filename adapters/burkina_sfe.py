"""Read the DGI register and decision for the same billing-software application."""
from datetime import datetime
from hashlib import sha256
import re
from urllib.parse import urlencode

from adapters.public_cases import public_json
from adapters.submission_status import SubmissionStatusError
from public_case_watch import BF_APPROVED, BF_SOURCE, BF_URL, bf_observation


HOST = "dgi.bf"
LIST = "/verification/logiciels-homologues-proxy"
DETAIL = "/verification/verification-attestation-proxy"
FAIL = "The DGI register and attestation do not confirm this billing-software application."


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 7:
        raise ValueError("Select the SFE application, attestation, software ID, version, holder and approval date.")
    kind, case, certificate, software, version, holder, day = parts
    if (kind != "sfe" or not re.fullmatch(r"DOS-SFE-[0-9]{4}-[0-9]{9}", case)
            or not re.fullmatch(r"CERT-[0-9A-F]{8}", certificate)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{1,39}", software)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._ -]{0,59}", version)
            or not 1 <= len(holder) <= 180 or holder.strip() != holder or not holder.isprintable()):
        raise ValueError("Invalid DGI application selection.")
    bf_observation(day)
    return case, certificate, software, version, holder, day


def binding(reference):
    return sha256(("bf|" + reference).encode()).hexdigest()


def data_at(path):
    payload = public_json(HOST, path)
    if not isinstance(payload, dict) or payload.get("ok") is not True or not isinstance(payload.get("data"), dict):
        raise SubmissionStatusError(FAIL)
    return payload["data"]


class SoftwareApproval:
    def status(self, reference):
        case, certificate, software, version, holder, day = selector(reference)
        listing = data_at(LIST)
        rows = listing.get("items")
        if (not isinstance(rows, list) or type(listing.get("total")) is not int or len(rows) != listing["total"]
                or not all(isinstance(row, dict) for row in rows)):
            raise SubmissionStatusError(FAIL)
        matches = [row for row in rows if row.get("numero_attestation") == certificate]
        if len(matches) != 1:
            raise SubmissionStatusError(FAIL)
        row = matches[0]
        if (row.get("isf") != software or row.get("raison_sociale") != holder or row.get("type_produit") != "SFE"
                or not isinstance(row.get("logiciel_homologue"), str)
                or not row["logiciel_homologue"].endswith(" (v" + version + ")")):
            raise SubmissionStatusError(FAIL)
        detail = data_at(DETAIL + "?" + urlencode({"code": certificate}))
        dossier = detail.get("dossier")
        if not isinstance(dossier, dict) or detail.get("code") != certificate:
            raise SubmissionStatusError(FAIL)
        expected = {"numero": case, "type_produit": "SFE", "statut": "HOMOLOGUE", "detenteur": holder,
                    "nom_produit": software, "version_produit": version, "date_homologation": row.get("date_homologation")}
        if any(dossier.get(field) != value for field, value in expected.items()):
            raise SubmissionStatusError(FAIL)
        stamp = dossier.get("date_homologation")
        try:
            if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", stamp):
                raise ValueError
            actual_day = datetime.fromisoformat(stamp).date().isoformat()
        except ValueError:
            raise SubmissionStatusError(FAIL) from None
        if actual_day != day:
            raise SubmissionStatusError(FAIL)
        return {"state": BF_APPROVED, "approval_date": actual_day, "source": BF_SOURCE, "source_url": BF_URL,
                "retrieval": "live", "events": []}
