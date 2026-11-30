"""Verify one counterparty's VAT registration with the European Commission."""

from contextlib import closing
from datetime import date
from http.client import HTTPException, HTTPSConnection
import hashlib
import hmac
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from govapi_mcp.contracts import LOCAL_REFERENCE


ISSUERS = {code.lower(): code for code in
           "AT BE BG CY CZ DE DK EE ES FI FR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()}
ISSUERS.update(gr="EL", gb="XI")
EXAMPLES = {"test-valid": "100", "test-invalid": "200"}
NUMBER = re.compile(r"[0-9A-Za-z+*.]{2,12}")
DAY = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})(?:Z|[+-](?:(?:0[0-9]|1[0-3]):[0-5][0-9]|14:00))?")
SOAP = "{http://schemas.xmlsoap.org/soap/envelope/}"
VIES = "{urn:ec.europa.eu:taxud:vies:services:checkVat:types}"
HOST = "ec.europa.eu"
PATHS = {"test": "/taxation_customs/vies/test-services/checkVatTestService",
         "prod": "/taxation_customs/vies/services/checkVatService"}
SOURCE = "https://ec.europa.eu/taxation_customs/vies/"
LIMIT = 64 * 1024


class ViesUnavailable(Exception):
    """The provider supplied no usable result for the selected number."""


def _request(environment, issuer, number):
    envelope = ET.Element(SOAP + "Envelope")
    query = ET.SubElement(ET.SubElement(envelope, SOAP + "Body"), VIES + "checkVat")
    ET.SubElement(query, VIES + "countryCode").text = issuer
    ET.SubElement(query, VIES + "vatNumber").text = number
    try:
        with closing(HTTPSConnection(HOST, timeout=16)) as connection:
            connection.request("POST", PATHS[environment], body=ET.tostring(envelope, encoding="utf-8"),
                               headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": '""',
                                        "Accept": "text/xml", "User-Agent": "GovAPI-Core/1"})
            with connection.getresponse() as response:
                # VIES also uses HTTP 500 for SOAP faults.
                if response.status not in (200, 500) or response.headers.get_content_type() != "text/xml":
                    raise ViesUnavailable("VIES could not answer this check.")
                return response.status, response.read(LIMIT + 1)
    except (HTTPException, OSError):
        raise ViesUnavailable("VIES could not be reached.") from None


def _field(parent, tag):
    fields = parent.findall(tag)
    if len(fields) != 1 or len(fields[0]) or fields[0].text is None:
        raise ValueError
    return fields[0].text


def verification(http_status, raw, issuer, number, environment):
    try:
        if len(raw) > LIMIT:
            raise ValueError
        text = raw.decode("utf-8-sig")
        if "\x00" in text or "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
            raise ValueError
        root = ET.fromstring(text)
        bodies = root.findall(SOAP + "Body")
        if root.tag != SOAP + "Envelope" or len(bodies) != 1 or len(bodies[0]) != 1:
            raise ValueError
        result = bodies[0][0]
        if result.tag == SOAP + "Fault":
            raise ViesUnavailable("VIES returned a service fault. No validity result is available.")
        if (http_status != 200 or result.tag != VIES + "checkVatResponse" or
                _field(result, VIES + "countryCode") != issuer or _field(result, VIES + "vatNumber") != number):
            raise ValueError
        valid = {"true": True, "1": True, "false": False, "0": False}[_field(result, VIES + "valid")]
        matched = DAY.fullmatch(_field(result, VIES + "requestDate"))
        if not matched:
            raise ValueError
        checked = date.fromisoformat(matched[1])
    except (KeyError, ValueError, ET.ParseError):
        raise ViesUnavailable("VIES did not return a matching registration result.") from None
    return {"issuer": issuer, "environment": environment, "valid": valid, "checked_on": checked.isoformat(),
            "source": "European Commission · VIES", "source_url": SOURCE}


def _unique_pairs(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError("Duplicate key in the VIES mapping.")
    return value


class Vies:
    def __init__(self, path, plugins, key_path=None):
        self.archive_key = None
        if key_path is not None:
            key_path = key_path.resolve()
            if key_path.is_relative_to(Path(__file__).resolve().parents[1]):
                raise ValueError("Keep the VIES binding key outside the Core checkout.")
            with key_path.open("rb") as stream:
                self.archive_key = stream.read(33)
            if len(self.archive_key) != 32:
                raise ValueError("Use a private VIES binding key containing exactly 32 random bytes.")
        self.production = {country: {} for country in plugins if country in ISSUERS}
        if path is None:
            return
        path = path.resolve()
        if path.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("Keep the VIES mapping outside the Core checkout.")
        try:
            config = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_pairs)
        except (ValueError, OSError):
            raise ValueError("Could not read the private VIES mapping.") from None
        if not isinstance(config, dict):
            raise ValueError("Expected a VIES country-to-alias mapping.")
        for country, entries in config.items():
            if country not in self.production or not isinstance(entries, dict):
                raise ValueError("Load a supported issuer profile for each VIES mapping.")
            for alias, number in entries.items():
                if (not LOCAL_REFERENCE.fullmatch(alias) or alias in EXAMPLES or not isinstance(number, str)
                        or not NUMBER.fullmatch(number) or number.lower() in alias):
                    raise ValueError("Use a neutral local alias and a VAT number without the issuer prefix.")
                self.production[country][alias] = number.upper()

    def aliases(self, country):
        return [*EXAMPLES, *self.production[country]]

    def binding(self, country, alias):
        entries = self.production[country]
        issuer = ISSUERS[country]
        if alias in EXAMPLES:
            return hashlib.sha256(f"govapi-vies-example-v1|{issuer}|{alias}".encode()).hexdigest()
        number = entries[alias]
        if self.archive_key is None:
            raise ViesUnavailable("A private VIES binding key is required to archive a production check.")
        message = f"govapi-vies-archive-v1|prod|{country}|{issuer}|{alias}|{number}".encode()
        return hmac.digest(self.archive_key, message, "sha256").hex()

    def check(self, country, alias, *, watch=False):
        entries = self.production[country]
        environment = "test" if alias in EXAMPLES else "prod"
        number = EXAMPLES[alias] if environment == "test" else entries[alias]
        issuer = ISSUERS[country]
        binding = self.binding(country, alias) if watch else None
        status, raw = _request(environment, issuer, number)
        result = verification(status, raw, issuer, number, environment)
        if watch:
            result["binding"] = binding
        return result
