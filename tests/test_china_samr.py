"""Synthetic SAMR publications exercise exact matching and calendar semantics."""

from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from adapters.china_samr import CHINA_CLEARANCE, ChinaMergerClearance, read_original
from adapters.submission_status import SubmissionStatusError
from adapters.china_samr import clearance_binding
from public_case_watch import status_code
from serve import BellExport


MONDAY = date(2099, 1, 5)
TITLE = "2099年1月5日—1月11日 无条件批准经营者集中案件列表"
CASE = "虚构甲公司收购虚构乙公司案"
PARTIES = "虚构甲公司、虚构乙公司"
ROW = f"<tr><td>1</td><td>{CASE}</td><td>{PARTIES}</td><td>2099年1月7日</td></tr>"


def article():
    metadata = {"SiteName": "国家市场监督管理总局", "SiteDomain": "www.samr.gov.cn", "ArticleTitle": TITLE,
                "ColumnName": "无条件批准经营者集中案件公示", "PubDate": "2099-01-12 10:00",
                "ContentSource": "反垄断执法二司", "Url": "/fldes/ajgs/wtjjz/art/2099/art_" + "a"*32 + ".html"}
    tags = "".join(f'<meta name="{key}" content="{value}">' for key, value in metadata.items())
    headings = "<tr><th>序号</th><th>案件名称</th><th>参与集中的经营者</th><th>审结时间</th></tr>"
    return f'<title>{TITLE}</title>{tags}<div class="zt_xilan_07"><table>{headings}{ROW}</table></div>'


class ChinaClearanceTests(unittest.TestCase):
    def test_pinned_original_and_dates(self):
        raw = article().encode()
        digest = sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as private:
            file = Path(private, digest + ".html")
            file.write_bytes(raw)
            reader = ChinaMergerClearance(private)
            reference = f"{MONDAY}|{digest}|{CASE}|{PARTIES}"
            result = reader.status(reference)
            self.assertEqual((result["review_completed_date"], result["publication_date"], result["state"]),
                             ("2099-01-07", "2099-01-12", CHINA_CLEARANCE))
            file.write_bytes(raw + b" ")
            with self.assertRaises(SubmissionStatusError):
                reader.status(reference)

    def test_rejects_different_service_ambiguous_rows_and_inconsistent_dates(self):
        for original, replacement in [
            ("无条件批准经营者集中案件公示", "经营者集中简易案件公示"), ("审结时间", "申请时间"), (ROW, ROW * 2),
            (PARTIES, "虚构丙公司"), (CASE, CASE + "修订"), ("2099年1月7日", "2099年1月12日"),
            ("2099-01-12", "2099-01-06"), ("1月11日", "1月18日"), ("反垄断执法二司", "其它来源"),
        ]:
            with self.subTest(original=original), self.assertRaises(SubmissionStatusError):
                read_original(article().replace(original, replacement).encode(), MONDAY, CASE, PARTIES)

    def test_rejects_nonlocal_hash_and_unmatched_edition(self):
        with tempfile.TemporaryDirectory() as private:
            with self.assertRaises(ValueError):
                ChinaMergerClearance(private).status(f"{MONDAY}|../page|{CASE}|{PARTIES}")
        with self.assertRaises(SubmissionStatusError):
            read_original(article().encode(), date(2099, 1, 12), CASE, PARTIES)

    def test_archive_rejects_alias_reassigned_to_other_parties_or_original(self):
        ref = f"{MONDAY}|{'a'*64}|{CASE}|{PARTIES}"
        alias = "my-clearance"
        feed = {"schema": 1, "country": "cn", "environment": "prod", "organization": "local-office",
                "case_binding": [alias, clearance_binding(ref)],
                "items": [{"id": f"watch:{alias}:{status_code(CHINA_CLEARANCE)}",
                           "subject": f"{alias} · {CHINA_CLEARANCE}", "received_at": "2099-01-12T12:00:00+00:00"}]}
        with tempfile.TemporaryDirectory() as private:
            file = Path(private, "feed.json")
            file.write_text(json.dumps(feed), encoding="utf-8")
            def configured(reference):
                return BellExport(file, cn_provider=(None, None, None, {alias: reference}))
            self.assertEqual(configured(ref).country, "cn")
            for other in (ref.replace("a"*64, "b"*64), ref + "丙"):
                with self.assertRaises(ValueError):
                    configured(other)
