from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adapters.rwanda_vsdc import STATE, VsdcReceipt
from adapters.submission_status import SubmissionStatusError


def synthetic_sale():
    tin, mrc, sdc = "0" * 9, "TSTAA" + "0" * 6, "SDC" + "0" * 9
    internal, sign = "A" * 26, "B" * 16
    items = [{"itemSeq": seq, "itemCd": f"TEST{seq}", "itemClsCd": "TEST", "itemNm": f"Example service {seq}",
              "pkgUnitCd": "NT", "pkg": 1, "qtyUnitCd": "U", "qty": 1, "prc": amount, "splyAmt": amount,
              "dcRt": 0, "dcAmt": 0, "taxTyCd": "A", "taxblAmt": amount, "taxAmt": 0, "totAmt": amount}
             for seq, amount in enumerate((1000, 500), 1)]
    request = {"tin": tin, "bhfId": "00", "invcNo": 18, "orgInvcNo": 0, "salesTyCd": "N", "pmtTyCd": "01",
               "rcptTyCd": "S", "salesSttsCd": "02", "salesDt": "20900315", "cfmDt": "20900315115600",
               "totItemCnt": 2, "totTaxblAmt": 1500, "totTaxAmt": 0, "totAmt": 1500, "itemList": items,
               "prchrAcptcYn": "N", "receipt": {"rptNo": 1, "prchrAcptcYn": "N"},
               "regrId": "fixture", "regrNm": "Fixture", "modrId": "fixture", "modrNm": "Fixture"}
    response = {"resultCd": "000", "resultDt": "20900101000000",
                "data": {"sdcId": sdc, "mrcNo": mrc, "rcptNo": 7, "totRcptNo": 13, "intrlData": internal,
                         "rcptSign": sign, "vsdcRcptPbctDate": "20900315115617"}}
    printed = {"seller_tin": tin, "cis_invoice_number": "18", "receipt_counter": "7/13 NS",
               "mrc": mrc, "total_rwf": "1500.00", "environment": "test",
               "qr_text": f"15032090#115617#{sdc}#7#{internal}#{sign}"}
    return request, response, printed


def retain(directory, records):
    digests = []
    for obj in records:
        raw = json.dumps(obj).encode() if isinstance(obj, dict) else obj
        digest = sha256(raw).hexdigest()
        (directory / (digest + ".json")).write_bytes(raw)
        digests.append(digest)
    return "|".join(digests)


class RwandaReceiptTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.records = synthetic_sale()
        self.client = VsdcReceipt(self.path, self.records[0]["tin"], "00")

    def test_two_counters_and_independent_device_stamp(self):
        ref = retain(self.path, self.records)
        result = self.client.status(ref)
        self.assertEqual((result["state"], result["receipt_issued_local"]), (STATE, "2090-03-15T11:56:17"))
        self.assertEqual(result["events"], [])
        self.assertEqual(result["environment_source"], "operator-declared")
        original_binding = self.client.binding(ref)
        self.records[2]["qr_text"] = self.records[2]["qr_text"].replace("#7#", "#7/13#")
        updated = retain(self.path, self.records)
        self.assertNotEqual(self.client.binding(updated), original_binding)
        self.assertEqual(self.client.status(updated), result)

    def test_mismatched_evidence_refund_copy_and_forged_clock_fail(self):
        mutations = [(0,"invcNo",19), (0,"bhfId","01"), (0,"tin","1"*9), (0,"salesTyCd","T"),
                     (0,"salesTyCd","C"), (0,"rcptTyCd","R"), (0,"orgInvcNo",3), (0,"salesSttsCd","04"),
                     (0,"totItemCnt",1), (0,"totAmt",1500.01), (0,"itemList",[{"totAmt":800},{"totAmt":800}]),
                     (1,"resultCd","999"), (2,"environment","prod"), (2,"total_rwf","1499.99"),
                     (2,"receipt_counter","7/14 NS"), (2,"mrc","WRONG"), (2,"cis_invoice_number","19")]
        for index, field, value in mutations:
            with self.subTest(field=field):
                records = synthetic_sale()
                records[index][field] = value
                with self.assertRaises(SubmissionStatusError):
                    self.client.status(retain(self.path, records))
        for i in range(6):
            records = synthetic_sale()
            parts = records[2]["qr_text"].split("#")
            parts[i] += "1"
            records[2]["qr_text"] = "#".join(parts)
            with self.subTest(qr=i), self.assertRaises(SubmissionStatusError):
                self.client.status(retain(self.path, records))
        for field in ("vsdcRcptPbctDate","sdcId","intrlData","rcptSign","totRcptNo","rcptNo"):
            records = synthetic_sale()
            records[1]["data"][field] = "invalid"
            with self.subTest(response=field), self.assertRaises(SubmissionStatusError):
                self.client.status(retain(self.path, records))

    def test_edited_or_duplicated_raw_input_and_external_path(self):
        ref = retain(self.path, self.records)
        (self.path / (ref.split("|")[1] + ".json")).write_bytes(b"{}")
        with self.assertRaises(SubmissionStatusError):
            self.client.status(ref)
        req, res, paper = self.records
        raw = json.dumps(res).replace('"resultCd": "000"', '"resultCd": "999","resultCd": "000"')
        with self.assertRaises(SubmissionStatusError):
            self.client.status(retain(self.path, (req, raw.encode(), paper)))
        with self.assertRaises(ValueError):
            self.client.status("../outside")
