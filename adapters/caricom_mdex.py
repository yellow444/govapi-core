"""One operator's synthetic Maritime Notice v4 arrival through CARICOM MDEX TEST."""

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
from pathlib import Path
import re
import sqlite3
from uuid import UUID, uuid4
from xml.etree import ElementTree as ET

from adapters.submission_status import SubmissionStatusError, bearer_token


COUNTRIES = {"dm": "DMRSU", "gd": "GDSTG", "lc": "LCCAS"}
ALIAS = "my-mdex-test"
KIND = "CARICOM MDEX voyage arrival"
SOURCE = "CARICOM MDEX TEST"
URL = "https://api.carimdex.org/docs/"
OUTCOMES = ("SUCCESS", "INCOMPLETE", "FAILED")
NOTICE = "/submissions/voyages/notice-id"
UPLOAD = "/submissions/voyages/upload"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def utc(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise ValueError("Use UTC schedule times, including seconds and Z.")
    return datetime.fromisoformat(value)


def read_template(directory):
    path = directory / "synthetic-voyage.json"
    if path.resolve() != path or path.stat().st_size > 4096:
        raise ValueError("Use a small private synthetic-voyage.json file in the MDEX directory.")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or set(data) != {
        "destination", "voyage_number", "vessel_registration", "created_utc", "departure_utc", "arrival_utc",
        "receipt_mailbox", "voyage_operator_id", "synthetic_only", "operator_controls_all_recipients",
    } or data["synthetic_only"] is not True or data["operator_controls_all_recipients"] is not True:
        raise ValueError("Declare one synthetic voyage and a receipt account controlled by the voyage operator.")
    strings = ("destination", "voyage_number", "vessel_registration", "created_utc", "departure_utc", "arrival_utc", "receipt_mailbox")
    if (any(not isinstance(data[name], str) for name in strings) or data["destination"] not in COUNTRIES or type(data["voyage_operator_id"]) is not int
            or not 1 <= data["voyage_operator_id"] <= 2147483647
            or not re.fullmatch(r"TEST[A-Z0-9]{2,14}", data["vessel_registration"])
            or not re.fullmatch(r"TEST[A-Z0-9]{4,16}", data["voyage_number"])
            or not re.fullmatch(r"[A-Za-z0-9_+-]+(?:\.[A-Za-z0-9_+-]+)*@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}", data["receipt_mailbox"])
            or len(data["receipt_mailbox"]) > 100
            or not utc(data["created_utc"]) <= utc(data["departure_utc"]) < utc(data["arrival_utc"])):
        raise ValueError("Check the synthetic vessel, voyage, operator, destination, times and mailbox.")
    return data


def schedule(data):
    country = data["destination"]
    return {"vesselName": "GOVAPI TEST VESSEL", "vesselIdType": "REG", "vesselId": data["vessel_registration"],
            "voyageNumber": data["voyage_number"], "std": data["departure_utc"], "sta": data["arrival_utc"],
            "departCountryCode": "BB", "departPortCode": "BBBGI",
            "arriveCountryCode": country.upper(), "arrivePortCode": COUNTRIES[country]}


def elements(parent, **fields):
    for tag, value in fields.items():
        ET.SubElement(parent, tag).text = value


def manifest(data, notice):
    s = schedule(data)
    root = ET.Element("NOTICE")
    details = ET.SubElement(root, "NOTICE_DETAILS")
    elements(details, CREATED_DATETIME=data["created_utc"], NOTICE_ID=notice, NOTICE_TYPE="ARRIVAL", VERSION="4.0.0")
    elements(ET.SubElement(details, "INITIAL_SCHEDULE"), VESSEL_NAME=s["vesselName"], VESSEL_ID_TYPE="REG",
             VESSEL_ID=s["vesselId"], VOYAGE_NUMBER=s["voyageNumber"], DEPART_DATETIME=s["std"],
             DEPART_PORT_CODE=s["departPortCode"], DEPART_COUNTRY_CODE="BB", ARRIVE_DATETIME=s["sta"],
             ARRIVE_PORT_CODE=s["arrivePortCode"], ARRIVE_COUNTRY_CODE=s["arriveCountryCode"])
    contact = dict(LAST_NAME="SYNTHETIC", GIVEN_NAME="TEST", EMAIL=data["receipt_mailbox"], PHONE="12025550100")
    elements(ET.SubElement(details, "REPORTING_PARTY"), RELATIONSHIP="CA", **contact, LOCATION="BBBGI",
             COUNTRY_CODE="BB", STREET_ADDRESS="TEST", CITY="TEST")
    apis = ET.SubElement(root, "APIS")
    elements(ET.SubElement(apis, "VOYAGE"), VOYAGE_NUM=s["voyageNumber"], CARGO_ONBOARD="false",
             DANGEROUS_CARGO_ONBOARD="false", CREW_COUNT="1", NONCREW_COUNT="0")
    elements(ET.SubElement(apis, "VESSEL"), NAME=s["vesselName"], ID_TYPE="REG", ID_NUM=s["vesselId"],
             REGISTRATION_NUM=s["vesselId"], FLAG_CODE="BB", CALL_SIGN="TEST", OWNER="GOVAPI TEST OPERATOR")
    journey = ET.SubElement(apis, "SCHEDULE")
    for tag, when, port, country in (("DEPART", s["std"], s["departPortCode"], "BB"),
                                     ("ARRIVE", s["sta"], s["arrivePortCode"], s["arriveCountryCode"])):
        elements(ET.SubElement(journey, tag), DATETIME=when, PORT_CODE=port, COUNTRY_CODE=country)
    elements(ET.SubElement(apis, "CONTACT"), **contact)
    crew = ET.SubElement(ET.SubElement(apis, "CREW_LIST"), "CREW")
    elements(crew, LAST_NAME="SYNTHETIC", FIRST_NAME="TEST", BIRTH_DATE="1990-01-01", GENDER="U",
             NATIONALITY_CODE="BB", ID_TYPE="P", ID_NUM="TESTCREW1", ID_COUNTRY_CODE="BB",
             ID_EXPIRATION_DATE="2099-12-31", EMBARK_DATETIME=s["std"], EMBARK_PORT_CODE="BBBGI",
             EMBARK_COUNTRY_CODE="BB", RANK="10100", LONGSHORE_WORK_DECLARATION="false")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def post_test(operation, key, content_type, body):
    if operation not in (NOTICE, UPLOAD):
        raise ValueError("Unknown MDEX test operation.")
    with closing(HTTPSConnection("api.carimdex.org", timeout=20)) as connection:
        connection.request("POST", operation + "?sandbox=true", body, {
            "X-API-Key": key, "Content-Type": content_type, "Accept": "application/json"})
        with connection.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise SubmissionStatusError("MDEX did not confirm this TEST operation.")
            raw = response.read(65537)
    if len(raw) > 65536:
        raise SubmissionStatusError("The MDEX TEST response exceeded the size limit.")
    return json.loads(raw)


def upload(key, xml):
    boundary = "GovApi" + uuid4().hex
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="arrival.xml"\r\n'
            'Content-Type: application/xml\r\n\r\n').encode() + xml + f"\r\n--{boundary}--\r\n".encode()
    return post_test(UPLOAD, key, "multipart/form-data; boundary=" + boundary, body)


def receipt_fields(receipt, notice, operator):
    tx = receipt["transactionId"]
    if (receipt["sandbox"] is not True or receipt["type"] != "VOYAGE" or receipt["referenceId"] != notice
            or receipt["agentId"] is not None or type(receipt["voyageOperatorId"]) is not int
            or receipt["voyageOperatorId"] != operator or receipt.get("flightOperatorId") is not None
            or type(receipt["id"]) is not int or receipt["id"] <= 0 or receipt["status"] not in OUTCOMES
            or type(receipt["receiptEmailSuccessful"]) is not bool
            or str(UUID(tx)) != tx or UUID(tx).int == 0):
        raise ValueError("Unmatched MDEX TEST receipt.")
    return tx, receipt["status"], receipt["receiptEmailSuccessful"]


class MdexPilot:
    def __init__(self, path, key=""):
        directory = Path(path).expanduser().resolve()
        self.db = directory / "mdex-test.sqlite3"
        if (not directory.is_dir() or any((p / ".git").exists() for p in (directory, *directory.parents))
                or self.db.resolve() != self.db):
            raise ValueError("Use a private MDEX directory outside Git.")
        self.template = read_template(directory)
        self.country = self.template["destination"]
        self.key = bearer_token(key) if key else ""
        self.scope = digest(self.template)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS voyage (slot INTEGER PRIMARY KEY CHECK(slot=1), scope TEXT NOT NULL, "
                       "stage TEXT NOT NULL, notice TEXT, file_sha TEXT, xml BLOB, raw_receipt TEXT, tx TEXT, outcome TEXT, email INTEGER)")
            db.execute("INSERT OR IGNORE INTO voyage(slot,scope,stage) VALUES (1,?,'prepared')", (self.scope,))
            if db.execute("SELECT scope FROM voyage WHERE slot=1").fetchone() != (self.scope,):
                raise ValueError("The MDEX journal belongs to another voyage template or operator.")

    def send_one(self):
        if not self.key:
            raise ValueError("Set the voyage operator's MDEX key to enable TEST submission.")
        with closing(sqlite3.connect(self.db)) as db:
            with db:
                claimed = db.execute("UPDATE voyage SET stage='notice-attempted' WHERE slot=1 AND scope=? "
                                     "AND stage='prepared'", (self.scope,)).rowcount
            if claimed:
                try:
                    notice = post_test(NOTICE, self.key, "application/json", json.dumps(schedule(self.template)).encode())
                    if not isinstance(notice, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9./:_-]{0,49}", notice):
                        raise ValueError("Unusable MDEX notice ID.")
                    xml = manifest(self.template, notice)
                    with db:
                        db.execute("UPDATE voyage SET stage='upload-attempted', notice=?, file_sha=?, xml=? WHERE slot=1",
                                   (notice, sha256(xml).hexdigest(), xml))
                    receipt = upload(self.key, xml)
                    with db:
                        db.execute("UPDATE voyage SET raw_receipt=? WHERE slot=1", (json.dumps(receipt),))
                    tx, outcome, email = receipt_fields(receipt, notice, self.template["voyage_operator_id"])
                    failed = receipt.get("receiptEmailFailedRecipients")
                    if failed is not None and (not isinstance(failed, list) or any(address != self.template["receipt_mailbox"] for address in failed)
                                               or email and failed):
                        raise ValueError("Unmatched MDEX receipt mailbox.")
                    with db:
                        db.execute("UPDATE voyage SET stage='receipt',tx=?,outcome=?,email=? WHERE slot=1", (tx, outcome, email))
                except (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError, SubmissionStatusError):
                    pass  # The committed attempt is final even when the response cannot be correlated.
        return self.status()

    def status(self, watch=False):
        with closing(sqlite3.connect(self.db)) as db:
            stage, notice, file_sha, tx, outcome, email = db.execute(
                "SELECT stage,notice,file_sha,tx,outcome,email FROM voyage WHERE slot=1 AND scope=?", (self.scope,)).fetchone()
        result = {"country": self.country, "kind": KIND, "environment": "test", "events": [], "source": SOURCE,
                  "source_url": URL, "mdex_receipt": False, "retrieval": "local-journal"}
        if stage != "receipt":
            if watch:
                raise SubmissionStatusError("A correlated MDEX TEST submission receipt is required.")
            return {**result, "state": {"prepared": "Prepared", "notice-attempted": "Notice ID request outcome unknown",
                                      "upload-attempted": "Manifest upload outcome unknown"}[stage]}
        result.update(state=outcome, retrieval="retained", mdex_receipt=True, receipt_email_successful=bool(email))
        if watch:
            result["binding"] = digest(["caricom-mdex-test", self.country, self.scope, notice, file_sha, tx, outcome, email])
        return result


def verify_archive(pilot, feed, scope):
    if (pilot is None or feed.keys() != {"schema", "service", "country", "environment", "organization", "case_binding", "items"}
            or type(feed["schema"]) is not int or feed["schema"] != 1 or feed["service"] != "caricom-mdex"
            or feed["country"] != pilot.country or feed["environment"] != "test"
            or not isinstance(feed["organization"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", feed["organization"])
            or scope and scope != (pilot.country, feed["organization"], "test")
            or not isinstance(feed["items"], list) or len(feed["items"]) != 1):
        raise ValueError("Load one MDEX TEST receipt export and its matching private journal.")
    try:
        status = pilot.status(watch=True)
    except (SubmissionStatusError, sqlite3.Error) as error:
        raise ValueError("The local journal has no correlated MDEX TEST receipt.") from error
    suffix = "email-yes" if status["receipt_email_successful"] else "email-no"
    item, = feed["items"]
    if (feed["case_binding"] != [ALIAS, status["binding"]] or not isinstance(item, dict)
            or item.keys() != {"id", "subject", "received_at"} or item["id"] != f"mdex:{status['state']}:{suffix}"
            or item["subject"] != f"MDEX TEST receipt recorded · {status['state']}"
            or not isinstance(item["received_at"], str) or len(item["received_at"]) > 40):
        raise ValueError("The MDEX observation does not match the transaction and outcome in the private journal.")
    stamp = datetime.fromisoformat(item["received_at"])
    if stamp.tzinfo is None or stamp.utcoffset() != timezone.utc.utcoffset(None):
        raise ValueError("The MDEX first observation requires a UTC timestamp.")
    return {k: v for k, v in feed.items() if k != "case_binding"}
