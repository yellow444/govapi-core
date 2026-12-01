"""Read one exact public Food Standards Agency hygiene rating."""

from contextlib import closing
from datetime import datetime, timezone
from http.client import HTTPException, HTTPSConnection
import json
import re


HOST = "api.ratings.food.gov.uk"
PATH = "/Establishments/{}"
SOURCE = "Food Standards Agency food hygiene ratings"
SOURCE_URL = "https://ratings.food.gov.uk/open-data"
LICENCE_URL = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
ATTRIBUTION = "Contains public food hygiene rating data from the Food Standards Agency, accessed {date}, reused under the Open Government Licence v3."
KIND = "FSA public food hygiene rating"
BODY_LIMIT = 256 * 1024
REFERENCE = re.compile(r"fhrs:([1-9][0-9]{0,9})")
FHRS_VALUES = {"0", "1", "2", "3", "4", "5", "exempt", "awaitinginspection", "awaitingpublication"}
FHIS_VALUES = {"Pass", "Pass and Eat Safe", "Improvement Required", "Awaiting Inspection", "Awaiting Publication", "Exempt"}
FHRS_KEYS = {
    *(f"fhrs_{value}_en-gb" for value in ("0", "1", "2", "3", "4", "5")),
    *(f"fhrs_{value}_cy-gb" for value in ("0", "1", "2", "3", "4", "5")),
    "fhrs_exempt_en-gb", "fhrs_exempt_cy-gb",
    "fhrs_awaitinginspection_en-gb", "fhrs_awaitinginspection_cy-gb",
    "fhrs_awaitingpublication_en-gb", "fhrs_awaitingpublication_cy-gb",
}
FHIS_KEYS = {
    "fhis_pass", "fhis_pass_and_eat_safe", "fhis_improvement_required",
    "fhis_awaiting_inspection", "fhis_awaiting_publication", "fhis_exempt",
}


class FsaRatingError(Exception):
    """The FSA did not return one valid current rating for the selected ID."""


def distinct_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def parse_reference(reference):
    match = REFERENCE.fullmatch(reference)
    if not match:
        raise ValueError("Use fhrs:<numeric FSA hygiene rating ID> under a local alias.")
    return int(match[1])


def _source_date(value):
    if value is None or value == "":
        return None
    if not isinstance(value, str) or len(value) > 40:
        raise ValueError
    try:
        # Preserve the source's date or timestamp spelling. Do not invent a timezone.
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError from None
    return value


def project_establishment(payload, expected_id, read_at):
    """Validate the requested FSA record and drop its nonessential public fields."""
    try:
        if not isinstance(payload, dict) or type(payload.get("FHRSID")) is not int:
            raise ValueError
        if payload["FHRSID"] != expected_id:
            raise ValueError
        scheme = payload.get("SchemeType")
        value = payload.get("RatingValue")
        key = payload.get("RatingKey")
        if scheme not in ("FHRS", "FHIS") or not isinstance(value, str) or len(value) > 80:
            raise ValueError
        if not isinstance(key, str) or len(key) > 80:
            raise ValueError
        if scheme == "FHRS":
            valid = value in FHRS_VALUES and key in FHRS_KEYS
            key_value = key.removeprefix("fhrs_").split("_", 1)[0]
            valid = valid and value == key_value
        else:
            valid = value in FHIS_VALUES and key in FHIS_KEYS
            expected_value = {
                "fhis_pass": "Pass", "fhis_pass_and_eat_safe": "Pass and Eat Safe",
                "fhis_improvement_required": "Improvement Required",
                "fhis_awaiting_inspection": "Awaiting Inspection",
                "fhis_awaiting_publication": "Awaiting Publication", "fhis_exempt": "Exempt",
            }.get(key)
            valid = valid and value == expected_value
        if not valid:
            raise ValueError
        rating_date = _source_date(payload.get("RatingDate"))
        pending = payload.get("NewRatingPending")
        if type(pending) is not bool:
            raise ValueError
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise FsaRatingError("The FSA returned an incomplete or unfamiliar hygiene rating record.") from None

    return {
        "kind": KIND,
        "state": "FSA rating record matched",
        "events": [],
        "environment": "public",
        "scheme": scheme,
        "rating_value": value,
        "rating_date": rating_date,
        "new_rating_pending": pending,
        "read_at": read_at,
        "source": SOURCE,
        "source_url": SOURCE_URL,
        "licence_url": LICENCE_URL,
        "attribution": ATTRIBUTION.format(date=read_at[:10]),
    }


class FsaFoodHygiene:
    def status(self, reference):
        establishment_id = parse_reference(reference)
        try:
            with closing(HTTPSConnection(HOST, timeout=8)) as connection:
                connection.request("GET", PATH.format(establishment_id), headers={
                    "Accept": "application/json",
                    "x-api-version": "2",
                    "User-Agent": "GovAPI-Core/1",
                })
                if connection.sock is not None:
                    connection.sock.settimeout(8)
                with connection.getresponse() as response:
                    if response.status != 200 or response.headers.get_content_type() != "application/json":
                        raise FsaRatingError("The FSA did not return a public hygiene rating.")
                    raw = response.read(BODY_LIMIT + 1)
            if len(raw) > BODY_LIMIT:
                raise FsaRatingError("The FSA rating response exceeded the read limit.")
            payload = json.loads(raw, object_pairs_hook=distinct_fields)
        except FsaRatingError:
            raise
        except (HTTPException, OSError, ValueError, RecursionError, UnicodeDecodeError):
            raise FsaRatingError("Could not read the public FSA hygiene rating service.") from None
        read_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        return project_establishment(payload, establishment_id, read_at)
