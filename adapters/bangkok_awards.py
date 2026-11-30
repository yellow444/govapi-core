"""Read one award date in an operator-supplied Bangkok OCP compiled-release archive."""
from datetime import datetime, timedelta, timezone
import gzip
import json
from pathlib import Path
import re
import zlib

from adapters.submission_status import SubmissionStatusError


REFERENCE = re.compile(r"(ocds-bq4ldt-[A-Za-z0-9-]{1,75})\|([A-Za-z0-9_-]{1,32})")
BANGKOK = timezone(timedelta(hours=7))
CREDIT = "Bangkok Metropolitan Administration (CC BY 4.0), compiled by Open Contracting Partnership"
MAX_ARCHIVE = 64 * 1024 * 1024
MAX_EXPANDED = 384 * 1024 * 1024
MAX_LINE = 1024 * 1024


class BangkokAward:
    def __init__(self, path):
        self.archive = Path(path).expanduser().resolve()
        if self.archive.is_relative_to(Path(__file__).resolve().parents[1]) or not self.archive.is_file():
            raise ValueError("Select an external Bangkok JSON Lines gzip archive.")

    def status(self, reference):
        match = REFERENCE.fullmatch(reference)
        if not match:
            raise ValueError("Use the Bangkok contracting process ID and award ID separated by a vertical bar.")
        process_id, award_id = match.groups()
        try:
            if self.archive.stat().st_size > MAX_ARCHIVE:
                raise SubmissionStatusError("The local Bangkok archive exceeds the size limit.")
            matched = None
            expanded = 0
            with gzip.open(self.archive, "rb") as archive:
                while line := archive.readline(MAX_LINE + 1):
                    expanded += len(line)
                    if len(line) > MAX_LINE or expanded > MAX_EXPANDED:
                        raise SubmissionStatusError("The expanded Bangkok archive exceeds the size limit.")
                    row = json.loads(line)
                    if not isinstance(row, dict) or not isinstance(row.get("ocid"), str):
                        raise ValueError
                    if row["ocid"] == process_id:
                        if matched is not None:
                            raise SubmissionStatusError("The archive contains more than one release for this process.")
                        matched = row
            if matched is None or not isinstance(matched.get("awards"), list):
                raise SubmissionStatusError("The process has no published award entries in this archive.")
            awards = [item for item in matched["awards"] if isinstance(item, dict) and item.get("id") == award_id]
            if len(awards) != 1 or not isinstance(awards[0].get("date"), str):
                raise SubmissionStatusError("A single dated award entry did not match the reference.")
            instant = datetime.fromisoformat(awards[0]["date"])
            if instant.utcoffset() is None:
                raise ValueError
            return {"state": "Dated award entry published", "award_date": instant.astimezone(BANGKOK).date().isoformat(),
                    "source": CREDIT, "events": []}
        except (OSError, EOFError, ValueError, OverflowError, RecursionError, zlib.error):
            raise SubmissionStatusError("The local Bangkok archive does not contain a readable dated result.") from None
