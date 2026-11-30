import unittest

from adapters.submission_status import SubmissionStatusError
from adapters.zurich_reports import selected_status


def reply(members):
    return (f'<w:FeatureCollection xmlns:w="http://www.opengis.net/wfs" xmlns:g="http://www.opengis.net/gml" '
            f'xmlns:c="http://www.qgis.org/gml">{members}</w:FeatureCollection>').encode()


ROW = ('<g:featureMember><c:zwn_meldungen_p g:id="zwn_meldungen_p.9"><c:service_request_id>007</c:service_request_id>'
       '<c:status>external</c:status></c:zwn_meldungen_p></g:featureMember>')


class ZurichReportTests(unittest.TestCase):
    def test_preserves_source_label(self):
        self.assertEqual(selected_status(reply(ROW), "007", "zwn_meldungen_p.9"), "external")

    def test_reindexed_feature_or_ambiguous_result(self):
        for records, number, feature in ((ROW, "008", "9"), (ROW, "007", "8"), (ROW + ROW, "007", "9"),
                                         ("", "007", "9"), (ROW.replace("external", "unexpected"), "007", "9")):
            with self.subTest(number=number, feature=feature), self.assertRaises(SubmissionStatusError):
                selected_status(reply(records), number, "zwn_meldungen_p." + feature)
