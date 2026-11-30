"""Read a selected municipal infrastructure report from Zürich's official WFS."""

from contextlib import closing
from datetime import UTC, datetime
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from adapters.submission_status import SubmissionStatusError
from adapters.swiss_petitions import SwissPetition
from public_case_watch import ZURICH_STATES


GML = "{http://www.opengis.net/gml}"
QGIS = "{http://www.qgis.org/gml}"
LAYER = "zwn_meldungen_p"


def selected_status(raw, report_number, feature):
    if len(raw) > 65536 or b"<!" in raw or b"\0" in raw:
        raise SubmissionStatusError("Unexpected municipal response format.")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise SubmissionStatusError("The municipal response was unreadable.") from None
    members = root.findall(GML + "featureMember")
    if (root.tag != "{http://www.opengis.net/wfs}FeatureCollection" or len(members) != 1
            or len(members[0]) != 1):
        raise SubmissionStatusError("Expected exactly one municipal report.")
    row = members[0][0]
    if (row.tag != QGIS + LAYER or row.get(GML + "id") != feature
            or len(row.findall(QGIS + "service_request_id")) != 1
            or row.findtext(QGIS + "service_request_id") != report_number
            or len(row.findall(QGIS + "status")) != 1):
        raise SubmissionStatusError("The report and municipal feature no longer match.")
    state = row.findtext(QGIS + "status")
    if state not in ZURICH_STATES:
        raise SubmissionStatusError("The city published an unrecognized report status.")
    return state


class SwissPublicRecord:
    def status(self, reference):
        if not reference.startswith("zuerich:"):
            return SwissPetition().status(reference)
        match = re.fullmatch(r"zuerich:([0-9]{1,18})\|([0-9]{1,18})", reference)
        if not match:
            raise ValueError("Use a Zürich service request ID and its current WFS feature number.")
        feature = LAYER + "." + match[2]
        query = urlencode({"SERVICE": "WFS", "VERSION": "1.1.0", "REQUEST": "GetFeature", "typeName": LAYER,
                           "featureID": feature, "propertyName": "service_request_id,status", "maxFeatures": 2})
        try:
            with closing(HTTPSConnection("www.ogd.stadt-zuerich.ch", timeout=12)) as connection:
                connection.request("GET", "/wfs/geoportal/Zueri_wie_neu?" + query)
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("The city report service is unavailable.")
                    state = selected_status(response.read(65537), match[1], feature)
        except (OSError, HTTPException):
            raise SubmissionStatusError("Could not read the municipal report.") from None
        return {"state": state, "events": [], "kind": "Zürich municipal infrastructure report",
                "source": "Stadt Zürich · Züri wie neu (CC0)", "retrieved_on": datetime.now(UTC).date().isoformat()}
