"""Read one transaction from a retained SAMR weekly list of unconditional clearances."""

from datetime import date, datetime, timedelta
from hashlib import sha256
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import CHINA_CLEARANCE, CHINA_SOURCE


LIMIT = 2 * 1024 * 1024
COLUMN = "无条件批准经营者集中案件公示"
HEADERS = ["序号", "案件名称", "参与集中的经营者", "审结时间"]
EDITION = re.compile(r"([0-9]{4})年([0-9]{1,2})月([0-9]{1,2})日\s*[—–－-]\s*(?:([0-9]{4})年)?"
                     r"([0-9]{1,2})月([0-9]{1,2})日\s*无条件批准经营者集中案件列表")
CHINESE_DATE = re.compile(r"([0-9]{4})年([0-9]{1,2})月([0-9]{1,2})日")


def clearance_binding(reference):
    # The selected digest covers both dates as printed in the retained original.
    return sha256(f"cn|{reference}".encode()).hexdigest()


def words(value):
    return " ".join(value.split())


def read_original(raw, start, transaction, parties):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    soup = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")

    def metadata(name):
        tags = soup.find_all("meta", attrs={"name": name})
        if len(tags) != 1 or not isinstance(tags[0].get("content"), str):
            raise SubmissionStatusError("The retained SAMR page has incomplete or ambiguous metadata.")
        return words(tags[0]["content"])

    title = metadata("ArticleTitle")
    edition = EDITION.fullmatch(title)
    if (not edition or len(soup.find_all("title")) != 1 or words(soup.title.get_text()) != title
            or metadata("SiteName") != "国家市场监督管理总局" or metadata("SiteDomain") != "www.samr.gov.cn"
            or metadata("ColumnName") != COLUMN or metadata("ContentSource") != "反垄断执法二司"
            or not re.fullmatch(r"/fldes/ajgs/wtjjz/art/[0-9]{4}/art_[0-9a-f]{32}\.html", metadata("Url"))):
        raise SubmissionStatusError("Select the original SAMR weekly unconditional clearance list.")
    year, month, day, end_year, end_month, end_day = edition.groups()
    first = date(int(year), int(month), int(day))
    last = date(int(end_year) if end_year else first.year + (int(end_month) < first.month), int(end_month), int(end_day))
    publication = datetime.strptime(metadata("PubDate"), "%Y-%m-%d %H:%M").date()
    if first != start or first.weekday() != 0 or last != first + timedelta(days=6):
        raise SubmissionStatusError("The selected week differs from this publication.")

    tables = soup.select("div.zt_xilan_07 table")
    if len(tables) != 1:
        raise SubmissionStatusError("Expected one official clearance table.")
    rows = [[words(cell.get_text(" ", strip=True)) for cell in row.find_all(["th", "td"], recursive=False)]
            for row in tables[0].find_all("tr")]
    if not rows or rows[0] != HEADERS:
        raise SubmissionStatusError("The clearance table headings have changed.")
    matches = [row for row in rows[1:] if len(row) == 4 and row[1:3] == [transaction, parties]]
    if len(matches) != 1 or not re.fullmatch(r"[1-9][0-9]*", matches[0][0]):
        raise SubmissionStatusError("The table must contain one exact matching transaction and set of parties.")
    completed = CHINESE_DATE.fullmatch(matches[0][3])
    if not completed:
        raise SubmissionStatusError("The matched row lacks a supported review completion date.")
    reviewed = date(*(int(part) for part in completed.groups()))
    if not first <= reviewed <= last or publication < reviewed:
        raise SubmissionStatusError("The review and publication dates disagree with the selected edition.")
    return {"state": CHINA_CLEARANCE, "source": CHINA_SOURCE, "review_completed_date": reviewed.isoformat(),
            "publication_date": publication.isoformat(), "events": []}


class ChinaMergerClearance:
    def __init__(self, directory):
        path = Path(directory).expanduser()
        self.directory = path.resolve()
        if (not path.is_absolute() or not self.directory.is_dir()
                or any((p / ".git").exists() for p in (self.directory, *self.directory.parents))):
            raise ValueError("Choose an absolute retained-original directory outside Git.")

    def status(self, reference):
        parts = reference.split("|")
        if (len(parts) != 4 or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", parts[0])
                or not re.fullmatch(r"[a-f0-9]{64}", parts[1])
                or any(not 1 <= len(value) <= 900 or not value.isprintable() or words(value) != value for value in parts[2:])):
            raise ValueError("Configure the edition start, SHA-256, full transaction and parties.")
        selected, digest, transaction, parties = parts
        start = date.fromisoformat(selected)
        file = self.directory / (digest + ".html")
        try:
            if file.resolve() != file:
                raise ValueError("Keep the selected original inside the configured directory.")
            with file.open("rb") as stream:
                raw = stream.read(LIMIT + 1)
        except OSError:
            raise SubmissionStatusError("The SAMR original could not be read.") from None
        if len(raw) > LIMIT or sha256(raw).hexdigest() != digest:
            raise SubmissionStatusError("The selected original does not match the configured digest.")
        try:
            return read_original(raw, start, transaction, parties)
        except (ValueError, OverflowError):
            raise SubmissionStatusError("The selected original has an invalid date or encoding.") from None
