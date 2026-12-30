from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from adapters.bosnia_award import BosnianAwardNotice, binding
from adapters.public_cases import EXAMPLE
from adapters.submission_status import SubmissionStatusError


class AwardNoticeTests(TestCase):
    def setUp(self):
        self.reader = BosnianAwardNotice()
        self.row = {"Id": 27, "Number": "1-2-3-4/20", "Announced": "2020-08-02T01:00:00+02:00",
                    "ProcedureId": 15, "LastUpdated": "2020-08-02T01:01:00.1234567+02:00"}

    def test_converts_publication_to_utc(self):
        with patch("adapters.bosnia_award.public_json", return_value={"value": [self.row]}) as read:
            for ref in ("27", self.row["Number"], EXAMPLE):
                with self.subTest(ref=ref):
                    result = self.reader.status(ref)
                    self.assertEqual(result["state"], "Award notice published")
                    self.assertEqual(result["publication_date"], "2020-08-01")
                    self.assertEqual(result["last_updated"], "2020-08-01T23:01:00.1234567Z")
                    host, path = read.call_args.args
                    self.assertEqual((host, urlsplit(path).path), ("open.ejn.gov.ba", "/AwardNoticesBase"))
                    query = parse_qs(urlsplit(path).query)
                    if ref == EXAMPLE:
                        self.assertEqual(query["$top"], ["1"])
                    else:
                        self.assertIn(ref, query["$filter"][0])

    def test_partial_award_allows_publication_lookup_only(self):
        row = {key: self.row[key] for key in ("Id", "Number", "Announced")}
        with patch("adapters.bosnia_award.public_json", return_value={"value": [row]}):
            self.assertEqual(self.reader.status("27")["publication_date"], "2020-08-01")
            with self.assertRaises(SubmissionStatusError):
                self.reader.status("27", watch=True)

    def test_termination_and_contract_use_distinct_resources(self):
        contract = {"Id": 27, "ContractDate": "2026-12-22T23:00:00Z", "Value": Decimal("246.00"),
                    "ContractingAuthorityId": 47866, "SupplierGroupId": 2053311,
                    "LastUpdated": "2026-12-25T14:33:04.8642124Z"}
        with patch("adapters.bosnia_award.public_json") as read:
            read.return_value = {"value": [self.row]}
            result = self.reader.status("termination:27")
            self.assertEqual(result["state"], "Termination notice published")
            self.assertEqual(urlsplit(read.call_args.args[1]).path, "/TerminationNoticesBase")
            read.return_value = {"value": [contract]}
            result = self.reader.status("contract:27")
            self.assertEqual(urlsplit(read.call_args.args[1]).path, "/LotContractsBase")
            self.assertEqual(result["value"], "246")
            self.assertNotIn("publication_date", result)
            self.assertEqual(len({binding(ref) for ref in ("27", "termination:27", "contract:27")}), 3)
            for key, bad in (("Value", True), ("Id", 28), ("LastUpdated", None), ("SupplierGroupId", -1)):
                read.return_value = {"value": [dict(contract, **{key: bad})]}
                with self.assertRaises(SubmissionStatusError):
                    self.reader.status("contract:27")
        with self.assertRaises(ValueError):
            binding(self.row["Number"])

    def test_rejects_ambiguous_unmatched_and_undated_notices(self):
        for response in ({"value": []}, {"value": [self.row, self.row]}, {"value": [dict(self.row, Id=28)]},
                         {"value": [dict(self.row, Announced="2020-08-01")]},
                         {"value": [self.row], "@odata.nextLink": "/more"}):
            with self.subTest(response=response), patch("adapters.bosnia_award.public_json", return_value=response):
                with self.assertRaises(SubmissionStatusError):
                    self.reader.status("27")
        with patch("adapters.bosnia_award.public_json") as read:
            with self.assertRaises(ValueError):
                self.reader.status("27 or Id gt 0")
            read.assert_not_called()

    def test_procedure_keeps_all_outcomes_in_stable_order(self):
        procedure = {"Id": 15, "Status": "PostAnnounced", "LastUpdated": self.row["LastUpdated"]}
        notice = {"Id": 16, "ProcedureId": 15, "ApplicationDeadlineDateTime": self.row["Announced"],
                  "BidOpeningDateTime": None}
        awards = [self.row, dict(self.row, Id=9)]
        pages = [{"value": rows} for rows in ([procedure], [notice], awards, [self.row])]
        with patch("adapters.bosnia_award.public_json", side_effect=pages) as read:
            result = self.reader.status("procedure:15", watch=True)
            self.assertEqual(result["procedure_status"], "PostAnnounced")
            self.assertEqual(result["submission_deadline"], "2020-08-01T23:00:00.0000000Z")
            self.assertIsNone(result["bid_opening"])
            self.assertEqual([(x["kind"], x["record_id"]) for x in result["outcome_notices"]],
                             [("award", "9"), ("award", "27"), ("termination", "27")])
            self.assertEqual([parse_qs(urlsplit(c.args[1]).query)["$filter"][0] for c in read.call_args_list],
                             ["Id eq 15"] + ["ProcedureId eq 15"] * 3)
        awards.reverse()
        with patch("adapters.bosnia_award.public_json", side_effect=pages):
            self.assertEqual(self.reader.status("procedure:15"), result)
        for bad in ({"value": [self.row, self.row]}, {"value": [dict(self.row, ProcedureId=16)]},
                    {"value": [], "@odata.nextLink": "/more"}, {"value": [self.row] * 101}):
            with self.subTest(bad=bad), patch("adapters.bosnia_award.public_json", side_effect=pages[:2] + [bad, pages[3]]):
                with self.assertRaises(SubmissionStatusError):
                    self.reader.status("procedure:15")
