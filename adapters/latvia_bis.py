"""Read a published construction case from Latvia's official CKAN DataStore."""
import json
import re
from urllib.parse import urlencode
from uuid import UUID

from adapters.public_cases import EXAMPLE, one_record, public_json
from adapters.submission_status import SubmissionStatusError


HOST = "data.gov.lv"
BASE = "/dati/api/3/action/"
DATASET = "bis_jlyakg7hgslonjnwyrwc6w"
REGISTRY = "buvniecibas-valsts-kontroles-birojs"
NUMBER = "Buvniecibas_lietas_numurs"
STAGE = "Aktuala_stadija"
CASE = re.compile(r"(?:BIS(?:-BL)?|TMP)-[0-9]{1,12}-[0-9]{1,12}")
STAGES = {"Iecere": "Construction proposal", "Projektēšanas nosacījumu izpilde": "Design conditions stage",
          "Būvdarbu uzsākšanas nosacījumu izpilde": "Pre-construction conditions stage",
          "Būvdarbi": "Construction work", "Nodošana ekspluatācijā": "Commissioning",
          "Ekspluatācija": "In service", "Izbeigta": "Proceedings ended"}


def action(name, params):
    response = public_json(HOST, BASE + name + "?" + urlencode(params))
    if not isinstance(response, dict) or response.get("success") is not True or not isinstance(response.get("result"), dict):
        raise SubmissionStatusError("The Latvian construction register is unavailable.")
    return response["result"]


class ConstructionCase:
    def status(self, reference):
        if reference != EXAMPLE and not CASE.fullmatch(reference):
            raise ValueError("Use the complete BIS case number from the published register.")
        package = action("package_show", {"id": DATASET})
        owner = package.get("organization")
        resources = package.get("resources")
        if (package.get("name") != DATASET or not isinstance(owner, dict) or owner.get("name") != REGISTRY
                or not isinstance(resources, list)):
            raise SubmissionStatusError("Expected the State Construction Control Bureau's published case list.")
        dataset = one_record([r for r in resources if isinstance(r, dict) and r.get("format") == "CSV"
                              and r.get("datastore_active") is True and isinstance(r.get("name"), str)
                              and r["name"].strip() == "Būvniecības lietas un to sastāvs"])
        try:
            resource = str(UUID(str(dataset.get("id"))))
        except ValueError:
            raise SubmissionStatusError("The registry has no usable DataStore resource.") from None
        params = {"resource_id": resource, "fields": NUMBER + "," + STAGE, "include_total": "false"}
        if reference == EXAMPLE:
            params.update({"filters": json.dumps({STAGE: "Būvdarbi"}), "sort": "_id desc", "limit": 1})
        else:
            params.update({"filters": json.dumps({NUMBER: reference}), "distinct": "true", "limit": 2})
        result = action("datastore_search", params)
        row = one_record(result.get("records"))
        number, stage = row.get(NUMBER), row.get(STAGE)
        if (result.get("resource_id") != resource or not isinstance(number, str) or not CASE.fullmatch(number)
                or reference != EXAMPLE and number != reference or not isinstance(stage, str) or stage not in STAGES):
            raise SubmissionStatusError("No matching published construction stage was found.")
        return {"state": STAGES[stage], "events": []}
