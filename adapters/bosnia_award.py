"""Read the publication date of an e-Nabavke procurement award notice."""

from datetime import datetime, timezone
import re
from urllib.parse import urlencode

from adapters.public_cases import EXAMPLE, one_record, public_json
from adapters.submission_status import SubmissionStatusError


HOST = "open.ejn.gov.ba"
NOTICE_ID = re.compile(r"[1-9][0-9]{0,9}")
NOTICE_NUMBER = re.compile(r"[0-9]{1,10}(?:-[0-9]{1,10}){2,7}/[0-9]{2,4}")


class BosnianAwardNotice:
    def status(self, reference):
        params = {"$select": "Id,Number,Announced", "$top": 2}
        if reference == EXAMPLE:
            params.update({"$filter": "Announced ne null", "$orderby": "Id desc", "$top": 1})
        elif NOTICE_ID.fullmatch(reference):
            params["$filter"] = f"Id eq {reference}"
        elif NOTICE_NUMBER.fullmatch(reference):
            params["$filter"] = f"Number eq '{reference}'"
        else:
            raise ValueError("Use the ID or complete published number of an award notice.")

        data = public_json(HOST, "/AwardNoticesBase?" + urlencode(params))
        if not isinstance(data, dict) or data.get("@odata.nextLink"):
            raise SubmissionStatusError("Expected a single page of award notices.")
        row = one_record(data.get("value"))
        notice_id, number = row.get("Id"), row.get("Number")
        if (type(notice_id) is not int or notice_id < 1 or not isinstance(number, str) or not number.strip()
                or reference != EXAMPLE and reference != (str(notice_id) if reference.isdecimal() else number)):
            raise SubmissionStatusError("The published award notice does not match the reference.")
        try:
            published = datetime.fromisoformat(row["Announced"])
            if published.utcoffset() is None:
                raise ValueError
            day = published.astimezone(timezone.utc).date().isoformat()
        except (KeyError, TypeError, ValueError, OverflowError):
            raise SubmissionStatusError("The award notice has no usable publication timestamp.") from None
        return {"state": "Award notice published", "publication_date": day, "events": []}
