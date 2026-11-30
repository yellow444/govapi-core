"""Read a published field report from the City of Huế."""

from contextlib import closing
from datetime import datetime
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import HUE_SOURCE, HUE_STATES


HOST = "tuongtac.hue.gov.vn"
LIMIT = 1024 * 1024
FIELDS = {"ChiTiet_TieuDe": "heading", "ChiTiet_TrangThai": "status", "ChiTiet_NgayXL": "date",
          "ChiTiet_TraLoi": "reply", "ChiTiet_DonVi": "agency"}


class ReportPage(HTMLParser):
    def __init__(self, reference):
        super().__init__()
        self.action = f"./-a{reference}.html"
        self.forms = []
        self.in_form = False
        self.divs = []
        self.results = 0
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.in_form = attrs.get("id") == "form1" and attrs.get("action") == self.action
            self.forms.append(self.in_form)
        if tag != "div" or not self.in_form:
            return
        parent = self.divs[-1] if self.divs else None
        classes = attrs.get("class", "").split()
        role = None
        if attrs.get("id") == "ctl04_divDanhSach":
            role = "details"
        elif parent == "details" and "ChiTiet_Vien" in classes:
            role = "report"
        elif parent == "report" and "ChiTiet_XuLy_Vien" in classes:
            role = "result"
            self.results += 1
        elif parent == "result":
            for css, name in FIELDS.items():
                if css in classes:
                    role = name
                    self.fields.setdefault(name, []).append("")
                    break
        elif parent in ("reply", "agency"):
            role = parent
        self.divs.append(role)

    def handle_endtag(self, tag):
        if tag == "form":
            self.in_form = False
        if tag == "div" and self.in_form and self.divs:
            self.divs.pop()

    def handle_data(self, data):
        if self.in_form and self.divs and (role := self.divs[-1]) in self.fields:
            if role in ("reply", "agency"):
                if data.strip():
                    self.fields[role][-1] = "present"
            else:
                self.fields[role][-1] += data

    def result(self):
        if self.forms != [True] or self.results != 1:
            raise ValueError
        heading, = self.fields["heading"]
        status = [v.strip() for v in self.fields.get("status", [])]
        if (heading.strip() == "Lý do không tiếp nhận" and self.fields.get("reply") == ["present"]
                and not status and "date" not in self.fields):
            return {"state": HUE_STATES[2], "source": HUE_SOURCE, "events": []}
        if self.fields.get("agency") != ["present"]:
            raise ValueError
        if heading.strip() == "Xử lý" and status == ["Phản ánh đã được tiếp nhận"] and "reply" not in self.fields:
            return {"state": HUE_STATES[0], "source": HUE_SOURCE, "events": []}
        if heading.strip() != "Kết quả xử lý" or status or self.fields.get("reply") != ["present"]:
            raise ValueError
        dates = [m[1] for field in self.fields.get("date", [])
                 if (m := re.fullmatch(r"Ngày xử lý:\s*([0-9]{2}/[0-9]{2}/[0-9]{4})", field.strip()))]
        day, = dates
        return {"state": HUE_STATES[1], "processing_date": datetime.strptime(day, "%d/%m/%Y").date().isoformat(),
                "source": HUE_SOURCE, "events": []}


def published_status(raw, reference):
    try:
        if len(raw) > LIMIT:
            raise ValueError
        page = ReportPage(reference)
        page.feed(raw.decode("utf-8-sig"))
        page.close()
        return page.result()
    except (AssertionError, KeyError, ValueError):
        raise SubmissionStatusError("No supported public Huế report milestone was available.") from None


class HueFieldReport:
    def status(self, reference):
        if not re.fullmatch(r"[1-9][0-9]{0,9}", reference):
            raise ValueError("Configure a decimal Huế public field-report identifier.")
        try:
            with closing(HTTPSConnection(HOST, timeout=10)) as connection:
                connection.request("GET", f"/phan-anh/-a{reference}.html",
                                   headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
                with connection.getresponse() as response:
                    if response.status != 200 or response.headers.get_content_type() != "text/html":
                        raise SubmissionStatusError("The public Huế report page is unavailable.")
                    return published_status(response.read(LIMIT + 1), reference)
        except (HTTPException, OSError):
            raise SubmissionStatusError("Could not reach the Huế public field-report service.") from None
