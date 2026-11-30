"""Read one consenting applicant's case in Japan's e-Gov verification environment."""

from datetime import datetime
from hashlib import sha256
import re

from adapters.submission_status import SubmissionStatusError, bearer_token, get_json


HOST = "api2.sbx.e-gov.go.jp"
KIND = "e-Gov verification application"
REFERENCE = re.compile(r"([0-9]{16,18})(?:\|([1-9][0-9]{0,2}))?")
STAGES = {
    "到達": "Application received",
    "到達（取下げ処理中）": "Application received, withdrawal pending",
    "審査中": "Under review",
    "審査中（取下げ処理中）": "Under review, withdrawal pending",
    "審査中（補正待ち）": "Under review, correction requested",
    "審査終了": "Review finished",
    "手続終了": "Procedure finished",
    "手続終了（取下げ済み）": "Procedure finished, application withdrawn",
    "手続終了（再提出済み）": "Procedure finished, application resubmitted",
    "手続終了（返戻）": "Procedure finished, application returned",
}


def parse_reference(value):
    match = REFERENCE.fullmatch(value)
    if not match:
        raise ValueError("Use the arrival number, optionally followed by | and a notice sequence from 1 to 999.")
    return match[1], int(match[2]) if match[2] else None


def notice_binding(reference):
    number, sequence = parse_reference(reference)
    if sequence is None:
        raise ValueError("Select a notice sequence for Bell.")
    return sha256(f"jp|verification|{number}|{sequence}".encode()).hexdigest()


class JapanEgovVerification:
    def __init__(self, token):
        self.token = bearer_token(token)

    def status(self, reference):
        number, selected = parse_reference(reference)
        response = get_json(HOST, "/shinsei/v2/apply/" + number, self.token)
        try:
            case = response["results"]
            if case["arrive_id"] != number:
                raise ValueError
            result = {"state": STAGES[case["status"]], "events": [], "environment": "test"}
            if selected is None:
                return result
            # A missing list is meaningful only when the provider explicitly reports zero notices.
            if "notice_list" not in case and (type(case.get("notice_count")) is not int or case["notice_count"] != 0):
                raise ValueError
            notices = case.get("notice_list", [])
            if not isinstance(notices, list):
                raise ValueError
            seen = set()
            for notice in notices:
                seq = notice["notice_sub_id"]
                if type(seq) is not int or not 1 <= seq <= 999 or seq in seen:
                    raise ValueError
                seen.add(seq)
                if seq == selected:
                    timestamp = notice["issue_date"]
                    if not isinstance(timestamp, str) or len(timestamp) != 19:
                        raise ValueError
                    stamp = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
                    result["notice_issue_date"] = stamp.date().isoformat()
            result["selected_notice_listed"] = selected in seen
            return result
        except (KeyError, ValueError, TypeError, AttributeError):
            raise SubmissionStatusError("e-Gov did not return the selected application or a recognized notice list.") from None
