"""Read the public outcome of one Nigerian registered drug approval."""

from datetime import date
import hashlib
import re
from urllib.parse import urlencode

from adapters.public_cases import one_record, public_json
from adapters.submission_status import SubmissionStatusError
from public_case_watch import GREENBOOK_ACTIVE, GREENBOOK_SOURCE


HOST = "greenbook.nafdac.gov.ng"
REFERENCE = re.compile(
    r"([1-9][0-9]{0,9})\|([A-Z0-9]{1,8}-[A-Z0-9]{1,12}(?:-[A-Z0-9]{1,8})?)\|([0-9]{4}-[0-9]{2}-[0-9]{2})"
)


def registration_binding(reference):
    return hashlib.sha256(f"ng|{reference.lower()}".encode()).hexdigest()


class NigeriaGreenbook:
    def status(self, reference):
        match = REFERENCE.fullmatch(reference)
        if match is None:
            raise ValueError("Use the Greenbook record number, exact registration number and approval date.")
        record, number, approval = match.groups()
        date.fromisoformat(approval)
        query = urlencode({
            "draw": "1", "start": "0", "length": "2",
            "columns[0][data]": "NAFDAC", "columns[0][name]": "NAFDAC",
            "columns[0][searchable]": "true", "columns[0][search][value]": number,
            "columns[0][search][regex]": "false",
        })
        response = public_json(HOST, "/?" + query, extra_headers={"X-Requested-With": "XMLHttpRequest"})
        if (not isinstance(response, dict) or type(response.get("recordsFiltered")) is not int
                or response["recordsFiltered"] != 1 or "error" in response):
            raise SubmissionStatusError("The Greenbook search did not return one matching registration.")
        row = one_record(response.get("data"))
        if (type(row.get("product_id")) is not int or row["product_id"] != int(record)
                or row.get("NAFDAC") != number or row.get("approval_date") != approval):
            raise SubmissionStatusError("The Greenbook registration or approval date did not match.")
        category = row.get("product_category")
        if not isinstance(category, dict) or category.get("name") != "Drugs" or row.get("status") != "Active":
            raise SubmissionStatusError("The selected approval has no supported active drug registration record.")
        return {"state": GREENBOOK_ACTIVE, "approval_date": approval, "source": GREENBOOK_SOURCE, "events": []}
