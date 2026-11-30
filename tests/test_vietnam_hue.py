import unittest

from adapters.submission_status import SubmissionStatusError
from adapters.vietnam_hue import HueFieldReport, LIMIT, published_status
from public_case_watch import HUE_SOURCE, HUE_STATES


class HueFieldReportTests(unittest.TestCase):
    reference = "9" * 9
    received = '<div class="ChiTiet_TrangThai">Phản ánh đã được tiếp nhận</div>'
    reply = '<div class="ChiTiet_TraLoi"><p>private response</p></div>'
    due = '<div class="ChiTiet_NgayXL">Hạn xử lý: 11/10/2025</div>'
    date = '<div class="ChiTiet_NgayXL">Ngày xử lý: 13/10/2025</div>'

    def card(self, title, fields):
        return (f'<form id="form1" action="./-a{self.reference}.html"><div id="ctl04_divDanhSach">'
                '<div class="ChiTiet_Vien"><div class="ChiTiet_NoiDung">private complaint</div>'
                f'<div class="ChiTiet_XuLy_Vien"><div class="ChiTiet_TieuDe">{title}</div>'
                '<div class="ChiTiet_DonVi">private example contact</div>' + fields + '</div></div></div></form>')

    def test_processing_date_uses_only_the_city_handling_field(self):
        page = self.card("Kết quả xử lý", self.reply + self.due + self.date)
        status = published_status(page.encode(), self.reference)
        self.assertEqual(status, {"state": HUE_STATES[1], "processing_date": "2025-10-13",
                                  "source": HUE_SOURCE, "events": []})

    def test_received_report_has_no_assumed_processing_date(self):
        status = published_status(self.card("Xử lý", self.received).encode(), self.reference)
        self.assertEqual(status, {"state": HUE_STATES[0], "source": HUE_SOURCE, "events": []})

    def test_declined_intake_has_a_published_reason_and_no_processing_date(self):
        page = self.card("Lý do không tiếp nhận", self.reply).replace(
            '<div class="ChiTiet_DonVi">private example contact</div>', "")
        self.assertEqual(published_status(page.encode(), self.reference),
                         {"state": HUE_STATES[2], "source": HUE_SOURCE, "events": []})
        with self.assertRaises(SubmissionStatusError):
            published_status(page.replace(self.reply, "").encode(), self.reference)

    def test_unavailable_for_mismatched_records_ambiguous_dates_and_unfamiliar_stages(self):
        valid = self.card("Kết quả xử lý", self.reply + self.date)
        cases = [valid.replace(self.reference, "8" * 9), valid + valid, valid.replace("13/10/2025", "32/10/2025"),
                 self.card("Kết quả xử lý", self.reply + self.due), self.card("Kết quả xử lý", self.date),
                 self.card("Kết quả xử lý", self.reply + self.date * 2),
                 self.card("Other", self.received), self.card("Xử lý", self.received.replace("đã", "chưa")),
                 valid.replace("ctl04_divDanhSach", "sidebar"), " " * (LIMIT + 1)]
        for i, html in enumerate(cases):
            with self.subTest(i=i), self.assertRaises(SubmissionStatusError):
                published_status(html.encode(), self.reference)
        with self.assertRaises(ValueError):
            HueFieldReport().status("https://elsewhere.invalid/")
