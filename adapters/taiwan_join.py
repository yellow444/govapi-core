"""Read one published national policy proposal from the National Development Council's JOIN site."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from http.client import HTTPException, HTTPSConnection
import json
import re

from adapters.submission_status import SubmissionStatusError
from public_case_watch import JOIN_SOURCE, JOIN_STATES


REFERENCE = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
RECORD = re.compile(r"^[ \t]*var idea = JSON\.parse\(", re.MULTILINE)
LIMIT = 2 * 1024 * 1024
TAIPEI = timezone(timedelta(hours=8))


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def proposal_status(raw, reference):
    try:
        if len(raw) > LIMIT:
            raise ValueError
        page = raw.decode("utf-8")
        match, = RECORD.finditer(page)
        payload, end = json.JSONDecoder().raw_decode(page, match.end())
        if not page.startswith(");", end) or not isinstance(payload, str):
            raise ValueError
        proposal = json.loads(payload, object_pairs_hook=unique_fields)
        if (not isinstance(proposal, dict) or proposal.get("id") != reference
                or proposal.get("isPublic") != "Y" or proposal.get("entranceType") != "ey"):
            raise ValueError
        responses = proposal["govResponses"]
        if not isinstance(responses, list):
            raise ValueError
        result = {"events": [], "source": JOIN_SOURCE}
        if proposal["status"] == "SecondFailed" and not responses:
            votes, threshold = proposal["endorseCount"], proposal["endorseGoal"]
            if type(votes) is not int or type(threshold) is not int or not 0 <= votes < threshold:
                raise ValueError
            return {**result, "state": JOIN_STATES[0]}
        if proposal["status"] != "Completed":
            raise ValueError
        dates = []
        for response in responses:
            if not isinstance(response, dict) or response.get("ideaId") != reference:
                raise ValueError
            if response.get("isReady") is False:
                continue
            stamp = response.get("responseTime")
            if response.get("isReady") is not True or type(stamp) is not int or stamp <= 0:
                raise ValueError
            dates.append(datetime.fromtimestamp(stamp // 1000, TAIPEI).date())
        return {**result, "state": JOIN_STATES[1], "latest_response_date": max(dates).isoformat()}
    except (KeyError, OSError, OverflowError, RecursionError, TypeError, ValueError):
        raise SubmissionStatusError("No supported public proposal milestone was available.") from None


class TaiwanJoin:
    def status(self, reference):
        if not REFERENCE.fullmatch(reference):
            raise ValueError("Select a public JOIN proposal and configure its lowercase UUID.")
        try:
            with closing(HTTPSConnection("join.gov.tw", timeout=10)) as connection:
                connection.request("GET", "/idea/detail/" + reference,
                                   headers={"User-Agent": "GovAPI-Core/1", "Accept": "text/html"})
                with connection.getresponse() as response:
                    if response.status != 200 or response.headers.get_content_type() != "text/html":
                        raise SubmissionStatusError("The JOIN public proposal page is unavailable.")
                    return proposal_status(response.read(LIMIT + 1), reference)
        except (HTTPException, OSError):
            raise SubmissionStatusError("Could not reach the public JOIN proposal service.") from None
