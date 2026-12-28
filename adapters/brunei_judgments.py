"""Read the stated decision date of a published Brunei Court of Appeal judgment."""
from contextlib import closing
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urlencode

from adapters.public_cases import EXAMPLE, one_record, public_json
from adapters.public_pdf import PDF_LIMIT, verify_pdf
from adapters.submission_status import SubmissionStatusError


def binding(reference):
    return sha256(f"bn|judiciary|{reference}".encode()).hexdigest()


def _download(path, mime, limit):
    with closing(HTTPSConnection(HOST, timeout=15)) as connection:
        connection.request("GET", path, headers={"Accept": mime})
        with connection.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != mime:
                raise SubmissionStatusError("The court did not return the expected document.")
            raw = response.read(limit + 1)
    if len(raw) > limit:
        raise SubmissionStatusError("The court document exceeds the size limit.")
    return raw


HOST = "www.judiciary.gov.bn"
COURT = "court-of-appeal-bn"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
DATE = re.compile(r"Date of Judg(?:e)?ment\s*:\s*([0-9]{1,2}) ([A-Za-z]{3}) ([0-9]{4})", re.I)
MAX_PAGE = 512 * 1024


class JudgmentPage(HTMLParser):
    def __init__(self, post_id):
        super().__init__()
        self.article_id = f"post-{post_id}"
        self.in_post = False
        self.article_count = 0
        self.heading = None
        self.dates = []
        self.pdf_paths = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article":
            self.in_post = attrs.get("id") == self.article_id
            self.article_count += int(self.in_post)
        if not self.in_post:
            return
        if tag == "h6":
            self.heading = []
        if tag == "a":
            href = attrs.get("href") or ""
            if href.startswith(f"https://{HOST}/wp-content/uploads/") and href.lower().endswith(".pdf"):
                path = href.removeprefix(f"https://{HOST}")
                if not re.fullmatch(r"/wp-content/uploads/[a-zA-Z0-9_./%-]+", path) or ".." in path:
                    raise SubmissionStatusError("Invalid court document path.")
                if "%" in path and re.search(r"%(?!20)", path):
                    raise SubmissionStatusError("Invalid court document escape.")
                self.pdf_paths.add(path)

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag):
        if tag == "h6" and self.heading is not None:
            heading = " ".join("".join(self.heading).split())
            match = DATE.fullmatch(heading)
            if match:
                self.dates.append(match.groups())
            self.heading = None
        if tag == "article":
            self.in_post = False
            self.heading = None

    def decision_date(self):
        if self.article_count != 1 or len(self.dates) != 1 or len(self.pdf_paths) != 1:
            raise SubmissionStatusError("The published judgment has no unambiguous date and court document.")
        day, month, year = self.dates[0]
        try:
            return date(int(year), MONTHS.index(month.title()) + 1, int(day)).isoformat()
        except ValueError:
            raise SubmissionStatusError("The court published an unfamiliar judgment date.") from None


class BruneiAppealJudgment:
    def status(self, reference):
        if reference != EXAMPLE and (len(reference) > 120 or not SLUG.fullmatch(reference)):
            raise ValueError("Use the final path segment of the published judgment URL.")
        category = one_record(public_json(HOST, "/wp-json/wp/v2/categories?slug=" + COURT + "&_fields=id,slug"))
        if category.get("slug") != COURT or type(category.get("id")) is not int:
            raise SubmissionStatusError("The Judiciary returned an unfamiliar court category.")
        query = {"categories": category["id"], "_fields": "id,slug,link,status,type,categories", "per_page": 1}
        if reference != EXAMPLE:
            query.update(slug=reference, per_page=2)
        post = one_record(public_json(HOST, "/wp-json/wp/v2/posts?" + urlencode(query)))
        slug = post.get("slug")
        if (type(post.get("id")) is not int or not isinstance(slug, str) or not SLUG.fullmatch(slug)
                or reference != EXAMPLE and reference != slug or post.get("status") != "publish"
                or post.get("type") != "post" or not isinstance(post.get("categories"), list)
                or category["id"] not in post["categories"] or post.get("link") != f"https://{HOST}/{slug}/"):
            raise SubmissionStatusError("No matching Court of Appeal publication was found.")
        try:
            raw = _download(f"/{slug}/", "text/html", MAX_PAGE)
            page = JudgmentPage(post["id"])
            page.feed(raw.decode("utf-8"))
            page.close()
            decision = page.decision_date()
            pdf = verify_pdf(_download(next(iter(page.pdf_paths)), "application/pdf", PDF_LIMIT))
            return {"state": "Judgment published", "decision_date": decision, **pdf, "events": []}
        except (OSError, HTTPException, UnicodeError):
            raise SubmissionStatusError("Could not read the public judgment.") from None
