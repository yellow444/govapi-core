from base64 import b64encode
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from adapters.fiji_taxcore import SHARED_HOST, SHARED_SOURCE, TaxCoreSandbox
from adapters.provider_status import COUNTRY_ADAPTERS, ProviderStatuses, ProviderStatusError
from adapters.submission_status import SubmissionStatusError
from serve import BellExport


def sample(country):
    client = TaxCoreSandbox.__new__(TaxCoreSandbox)
    client.host, client.country = SHARED_HOST, country
    client.context, client.issuer, client.pac = object(), "sandbox-issuer", "fixture"
    return client


def fixture():
    invoice = "AAAAAAAA-BBBBBBBB-1"
    return {"requestedBy": "AAAAAAAA", "signedBy": "BBBBBBBB", "invoiceNumber": invoice, "totalCounter": 1,
            "signature": b64encode(b"synthetic bytes").decode(), "tin": "sandbox-issuer", "sdcDateTime": "2099-02-01T01:02:03+03:00"}


class SharedTaxCore(unittest.TestCase):
    def test_exact_invoice_issuer_and_sdc_time(self):
        for country in ("ws", "vu"):
            client = sample(country)
            example = fixture()
            ref = "my request|" + example["invoiceNumber"]
            for mutation in ({}, {"tin": "other"}, {"signedBy": "CCCCCCCC"}, {"totalCounter": True},
                             {"invoiceNumber": "CCCCCCCC-BBBBBBBB-1"}, {"sdcDateTime": "2099-02-30T08:00:00"},
                             {"signature": ""}):
                with self.subTest(country=country, changed=list(mutation)), patch("adapters.fiji_taxcore.HTTPSConnection") as net:
                    response = MagicMock(status=200)
                    response.read.return_value = json.dumps({**example, **mutation}).encode()
                    net.return_value.getresponse.return_value.__enter__.return_value = response
                    if mutation:
                        with self.assertRaises(SubmissionStatusError):
                            client.status(ref)
                    else:
                        result = client.status(ref)
                        self.assertEqual((result["source"], result["environment"], result["sdc_time"]),
                                         (SHARED_SOURCE, "test", example["sdcDateTime"]))
                        self.assertNotIn(client.issuer, str(result))
                    net.assert_called_once_with(SHARED_HOST, context=client.context, timeout=15)
                    net.return_value.request.assert_called_once_with("GET", "/api/v3/invoices/my%20request",
                        headers={"Accept": "application/json", "PAC": "fixture", "Accept-Language": "en-" + country.upper()})
        self.assertNotEqual(sample("ws").binding(ref), sample("vu").binding(ref))

    def test_production_origin_refused_before_loading_credentials(self):
        for country in ("ws", "vu"):
            with self.assertRaisesRegex(ValueError, "sandbox origin"):
                TaxCoreSandbox("https://vsdc.tims.revenue.gov.ws", "local", "", "", country=country, issuer="local")

    def test_archive_survives_key_retirement_and_keeps_its_issuer_and_case(self):
        alias, reference = "my-receipt", "request|AAAAAAAA-BBBBBBBB-1"
        item = {"id": f"taxcore:{alias}:signed", "subject": f"{alias} · Signed invoice returned · 2099-01-01T12:00:00Z",
                "received_at": "2099-01-02T00:00:00+00:00"}
        with TemporaryDirectory() as directory:
            mapping, feed = (Path(directory) / name for name in ("mapping.json", "feed.json"))
            for country in ("ws", "vu"):
                plugin = {country: {"status_adapter": COUNTRY_ADAPTERS[country]}}
                prefix = "GOVAPI_" + country.upper() + "_STATUS_"
                mapping.write_text(json.dumps({country: {alias: reference}}))
                feed.write_text(json.dumps({"schema": 1, "country": country, "organization": "my-office",
                    "environment": "test", "case_binding": [alias, sample(country).binding(reference)], "items": [item]}))
                for retired in ({}, {"ORIGIN": f"https://{SHARED_HOST}", "PAC": "fixture",
                                     "CERT_FILE": str(Path(directory) / "retired.pem"),
                                     "KEY_FILE": str(Path(directory) / "retired.key")}):
                    environment = {prefix + name: value for name, value in {"ISSUER": "sandbox-issuer", **retired}.items()}
                    with (self.subTest(country=country, retired=bool(retired)),
                          patch.dict("os.environ", environment, clear=True),
                          patch("adapters.fiji_taxcore.HTTPSConnection") as net):
                        providers = ProviderStatuses(mapping, plugin)
                        archive = BellExport(feed, taxcore_providers=providers.providers)
                        self.assertEqual(archive.read()["items"], [item])
                        for watch in (False, True):
                            with self.assertRaises(ProviderStatusError):
                                providers.status(country, alias, watch=watch)
                        net.assert_not_called()
                for other_alias, mapped, issuer in ((alias, reference, "other-issuer"),
                                                    ("my-other", reference, "sandbox-issuer"),
                                                    (alias, "other|" + fixture()["invoiceNumber"], "sandbox-issuer")):
                    mapping.write_text(json.dumps({country: {other_alias: mapped}}))
                    with (self.subTest(country=country, alias=other_alias, issuer=issuer),
                          patch.dict("os.environ", {prefix + "ISSUER": issuer}, clear=True)):
                        providers = ProviderStatuses(mapping, plugin)
                        with self.assertRaisesRegex(ValueError, "different provider record"):
                            BellExport(feed, taxcore_providers=providers.providers)
