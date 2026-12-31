import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, call, patch

from adapters import singapore_gebiz as gebiz
from adapters.provider_status import ProviderStatusError, ProviderStatuses, bind_provider
from public_case_watch import gebiz_event, gebiz_snapshot, public_attribution
from serve import BellExport


TENDER = "ACR000ETT21000001"


def response(rows, total=None, resource_id=gebiz.DATASET_ID, limit=None):
    result = {"resource_id": resource_id, "records": rows}
    if total is not None:
        result["total"] = total
    if limit is not None:
        result["limit"] = limit
    return {"success": True, "result": result}


def row(status="Awarded to Suppliers", agency="Example agency", award_date="2025-01-02", **extra):
    return {"tender_no": TENDER, "agency": agency, "award_date": award_date,
            "tender_detail_status": status, "awarded_amt": "2321600",
            "supplier_name": "Example Ltd", "tender_description": "Example services", **extra}


class SingaporeGebizTests(unittest.TestCase):
    def test_filtered_results_and_changes(self):
        from public_case_watch import gebiz_changes

        source = [row(_id=1), row(_id=2)]
        for query in ("agency:Example agency", "supplier:Example Ltd"):
            results = gebiz.read_result_rows(response(source, total=2), query)
            self.assertEqual([r["row_id"] for r in results], ["1", "2"])
            for bad in ([source[0]] * 2, [row(_id=3, agency="Other", supplier_name="Other")]):
                with self.assertRaises(gebiz.GebizReadError):
                    gebiz.read_result_rows(response(bad), query)
        changed = [results[0], dict(results[1], awarded_amt="5"), dict(results[0], tender_no="NEW", row_id="3")]
        delta = gebiz_changes(results, changed)
        self.assertEqual(delta["new_tenders"], ["NEW"])
        self.assertEqual(delta["changed"][0]["row_id"], "2")
        self.assertEqual(delta["changed"][0]["fields"]["awarded_amt"]["new"], "5")

    def test_exact_query_and_whitelisted_fields(self):
        path = gebiz.search_path(TENDER)
        self.assertIn("resource_id=" + gebiz.DATASET_ID, path)
        self.assertIn("fields=tender_no%2Cagency%2Caward_date%2Ctender_detail_status%2Cawarded_amt"
                      "%2Csupplier_name%2Ctender_description&", path)
        self.assertIn("limit=100", path)
        self.assertIn("tender_no", path)
        with self.assertRaises(ValueError):
            gebiz.search_path(" " + TENDER)

    def test_supplier_and_description_stay_with_each_award(self):
        payload = response([
            row("Awarded by Items", "Agency B", "2025-01-03", supplier_name="B Ltd",
                tender_description="Service B", awarded_amt="850000"),
            row("Awarded to Suppliers", "Agency A", "2025-01-02", supplier_name="A Ltd",
                tender_description="Service A", awarded_amt="562500"),
        ], total=2)
        rows = gebiz.read_result_rows(payload, TENDER)
        self.assertEqual([item["agency"] for item in rows], ["Agency A", "Agency B"])
        self.assertEqual({item["tender_detail_status"] for item in rows},
                         {"Awarded by Items", "Awarded to Suppliers"})
        self.assertEqual([(r["supplier_name"], r["awarded_amt"], r["tender_description"]) for r in rows],
                         [("A Ltd", "562500", "Service A"), ("B Ltd", "850000", "Service B")])
        for field in ("supplier_name", "tender_description"):
            missing = row()
            del missing[field]
            with self.assertRaises(gebiz.GebizReadError):
                gebiz.read_result_rows(response([missing]), TENDER)
            self.assertIsNone(gebiz.read_result_rows(response([row(**{field: None})]), TENDER)[0][field])
        self.assertEqual(gebiz.result_summary(rows), "2 matching rows with 2 source result labels")

    def test_amounts_are_per_row_and_preserve_zero_and_null(self):
        source = [row(awarded_amt=value) for value in ("850000", "562500.10", None, 0)]
        results = gebiz.read_result_rows(response(source, total=4), TENDER)
        self.assertEqual([r["awarded_amt"] for r in results], [None, "0", "562500.1", "850000"])
        self.assertTrue(all(r["currency"] == "SGD" for r in results))
        for value in (True, "NaN", "1,000", "1e9", -1):
            with self.assertRaises(gebiz.GebizReadError):
                gebiz.read_result_rows(response([row(awarded_amt=value)]), TENDER)
        del source[0]["awarded_amt"]
        with self.assertRaises(gebiz.GebizReadError):
            gebiz.read_result_rows(response(source), TENDER)

    def test_empty_match_and_missing_source_label_are_distinct(self):
        self.assertEqual(gebiz.result_summary(gebiz.read_result_rows(response([], total=0), TENDER)),
                         "No matching row in this dataset")
        matched = gebiz.read_result_rows(response([row(status="")], total=1), TENDER)
        self.assertEqual(gebiz.result_summary(matched), "1 matching row; source result label unavailable")
        mixed = gebiz.read_result_rows(response([row(), row(status="")], total=2), TENDER)
        self.assertEqual(gebiz.result_summary(mixed),
                         "2 matching rows; source result labels incomplete (1 missing)")

    def test_rejects_mismatched_tender_and_dataset(self):
        with self.assertRaises(gebiz.GebizReadError):
            gebiz.read_result_rows(response([row() | {"tender_no": "OTHER"}], total=1), TENDER)
        with self.assertRaises(gebiz.GebizReadError):
            gebiz.read_result_rows(response([row()], total=1, resource_id="other"), TENDER)
        with self.assertRaises(gebiz.GebizReadError):
            gebiz.read_result_rows(response([row()], total=1, resource_id=None), TENDER)

    def test_completeness_and_hard_result_limit(self):
        self.assertEqual(len(gebiz.read_result_rows(response([row() for _ in range(99)], total=99), TENDER)), 99)
        self.assertEqual(len(gebiz.read_result_rows(response([row() for _ in range(100)], total=100), TENDER)), 100)
        self.assertEqual(len(gebiz.read_result_rows(response([row() for _ in range(19)], limit=20), TENDER)), 19)
        for count, total in ((99, 100), (100, None), (100, 101), (101, 101), (101, 100)):
            with self.subTest(count=count, total=total), self.assertRaises(gebiz.GebizReadError):
                gebiz.read_result_rows(response([row() for _ in range(count)], total=total), TENDER)
        for limit in (0, -1, True):
            with self.subTest(limit=limit), self.assertRaises(gebiz.GebizReadError):
                gebiz.read_result_rows(response([row()], limit=limit), TENDER)
        with self.assertRaises(gebiz.GebizReadError):
            gebiz.read_result_rows(response([row() for _ in range(20)], limit=20), TENDER)

    def test_optional_metadata_does_not_make_valid_rows_unusable(self):
        query_payload = response([row()], total=1)
        with patch.object(gebiz, "_read_json", side_effect=[query_payload, gebiz.GebizReadError("metadata unavailable")]) as read_json:
            result = gebiz.SingaporeGebiz().status(TENDER)
        self.assertEqual(read_json.call_args_list, [
            call("data.gov.sg", gebiz.search_path(TENDER), connect_timeout=3, read_timeout=7),
            call("api-production.data.gov.sg", f"/v2/public/api/datasets/{gebiz.DATASET_ID}/metadata",
                 connect_timeout=2, read_timeout=2),
        ])
        self.assertEqual(result["record_count"], 1)
        self.assertIsNone(result["dataset_updated_at"])
        self.assertEqual(result["dataset_freshness"], "Dataset refresh time unavailable")
        self.assertEqual(result["events"], [])
        self.assertIn(gebiz.DATASET_URL, result["attribution"])
        self.assertIn(gebiz.LICENSE_URL, result["attribution"])

    def test_http_timeout_is_reduced_before_response_read(self):
        connection = MagicMock()
        response_context = MagicMock()
        response_context.__enter__.return_value.status = 200
        response_context.__enter__.return_value.read.return_value = b"{}"
        connection.getresponse.return_value = response_context
        with patch.object(gebiz, "HTTPSConnection", return_value=connection) as https:
            self.assertEqual(gebiz._read_json("data.gov.sg", "/path", connect_timeout=3, read_timeout=7), {})
        https.assert_called_once_with("data.gov.sg", timeout=3)
        connection.sock.settimeout.assert_called_once_with(7)

    def test_metadata_timestamp_is_separate_and_rejects_wrong_dataset(self):
        self.assertEqual(gebiz.dataset_updated_at({"code": 1, "data": {
            "datasetId": gebiz.DATASET_ID, "lastUpdatedAt": "2026-04-26T00:00:00Z"}}),
            "2026-04-26T00:00:00Z")
        with self.assertRaises(gebiz.GebizReadError):
            gebiz.dataset_updated_at({"code": 1, "data": {
                "datasetId": "other", "lastUpdatedAt": "2026-04-26T00:00:00Z"}})
        self.assertIsNone(gebiz.dataset_updated_at({"code": 1, "data": {
            "datasetId": gebiz.DATASET_ID, "lastUpdatedAt": "bad"}}))
        with self.assertRaises(gebiz.GebizReadError):
            gebiz.dataset_updated_at({"code": 1, "data": {"lastUpdatedAt": "2026-04-26T00:00:00Z"}})

    def test_provider_binding_is_read_only(self):
        provider, error, kind = bind_provider("sg", {"tender": TENDER})
        self.assertEqual(kind, gebiz.KIND)
        self.assertIs(error, gebiz.GebizReadError)
        self.assertIsInstance(provider, gebiz.SingaporeGebiz)

    def test_configured_alias_exposes_fields_and_creates_bell_observation(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "status.json"
            path.write_text('{"sg":{"my-tender":"' + TENDER + '"}}', encoding="utf-8")
            providers = ProviderStatuses(path, {"sg": {"status_adapter": "gebiz-awarded-tender"}})
            with patch.object(gebiz, "_read_json", side_effect=[response([row()], total=1), gebiz.GebizReadError("offline")]):
                result = providers.status("sg", "my-tender")
            self.assertEqual(result["kind"], gebiz.KIND)
            self.assertEqual(result["tender_no"], TENDER)
            self.assertEqual(result["results"][0]["tender_detail_status"], "Awarded to Suppliers")
            self.assertEqual(result["results"][0]["supplier_name"], "Example Ltd")
            self.assertEqual(result["results"][0]["tender_description"], "Example services")
            with patch.object(gebiz, "_read_json", side_effect=[response([row()] * 15, total=15), None]):
                watch = providers.status("sg", "my-tender", watch=True)
            self.assertEqual(watch["binding"], gebiz.binding(TENDER))
            event = gebiz_event("1." + watch["gebiz"])
            self.assertEqual(event["record_count"], 15)
            self.assertEqual(event["results"], result["results"] * 15)
            with patch.object(gebiz, "_read_json", side_effect=[response([], total=0), None]):
                with self.assertRaises(ProviderStatusError):
                    providers.status("sg", "my-tender", watch=True)

    def test_archive_binding_and_invoice_isolation(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "feed.json"
            provider = (*bind_provider("sg", {}), {"tender": TENDER})
            item = {"id": "gebiz:tender:1.W1siQXdhcmRlZCIsbnVsbF1d",
                    "subject": "tender · GeBIZ tender result observed", "received_at": "2026-03-30T00:00:00+00:00"}
            feed = {"schema": 1, "country": "sg", "environment": "prod", "organization": "office",
                    "items": [item], "case_binding": ["tender", gebiz.binding(TENDER)]}
            feed.update(public_attribution("sg", "prod", feed["items"]))
            path.write_text(json.dumps(feed), encoding="utf-8")
            archive = BellExport(path, sg_provider=provider)
            with self.assertRaises(ValueError):
                BellExport(path)
            current = gebiz_snapshot([["Awarded", None, "Agency", "1", "Example Ltd", "Service"]])
            newest = dict(item, id="gebiz:tender:2." + current)
            feed["items"] = [newest, item]
            path.write_text(json.dumps(feed), encoding="utf-8")
            self.assertEqual(len(archive.read()["items"]), 2)
            feed["items"] = [dict(newest, id="gebiz:tender:1." + current),
                             dict(item, id=item["id"].replace(":1.", ":2."))]
            path.write_text(json.dumps(feed), encoding="utf-8")
            with self.assertRaises(ValueError):
                archive.read()
            feed["items"] = [item]
            feed["case_binding"][1] = gebiz.binding("OTHER")
            path.write_text(json.dumps(feed), encoding="utf-8")
            with self.assertRaises(ValueError):
                archive.read()
            del feed["case_binding"]
            item.update(id="receipt:invoice:invoice-received", subject="invoice · Invoice received for validation")
            path.write_text(json.dumps(feed), encoding="utf-8")
            with self.assertRaises(ValueError):
                archive.read()
            for environment in ("test", "prod"):
                feed["environment"] = environment
                path.write_text(json.dumps(feed), encoding="utf-8")
                self.assertEqual(BellExport(path, sg_provider=provider).read()["items"], [item])


if __name__ == "__main__":
    unittest.main()
