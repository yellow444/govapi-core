"""Read a single application's status through an operator's local public EPGU TEST gateway."""

from contextlib import closing
from http.client import HTTPConnection, HTTPException
import json
import re

from adapters.submission_status import BODY_LIMIT, SubmissionStatusError


ESIA_TEST = "https://esia-portal1.test.gosuslugi.ru"
EPGU_TEST = "https://svcdev-gostapi.test.gosuslugi.ru"


class EpguTestGateway:
    def __init__(self, port, session):
        if not re.fullmatch(r"[1-9][0-9]{0,4}", port) or int(port) > 65535:
            raise ValueError("Use the direct loopback port of the dedicated EPGU TEST gateway.")
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", session):
            raise ValueError("Use a local public gateway session cookie.")
        self.port = int(port)
        self.cookie = "epgu_session=" + session

    def _get(self, path):
        try:
            with closing(HTTPConnection("127.0.0.1", self.port, timeout=12)) as connection:
                connection.request("GET", path, headers={"Cookie": self.cookie, "Accept": "application/json"})
                with connection.getresponse() as response:
                    if response.status != 200:
                        raise SubmissionStatusError("The local gateway could not complete the request.")
                    raw = response.read(BODY_LIMIT + 1)
            if len(raw) > BODY_LIMIT:
                raise SubmissionStatusError("The local gateway response exceeded the size limit.")
            payload = json.loads(raw)
        except (HTTPException, OSError, ValueError, RecursionError):
            raise SubmissionStatusError("Could not read the local EPGU gateway response.") from None
        if not isinstance(payload, dict):
            raise SubmissionStatusError("Expected an object from the local EPGU gateway.")
        return payload

    def status(self, reference):
        if not re.fullmatch(r"[1-9][0-9]{0,18}", reference):
            raise ValueError("Use a positive decimal EPGU TEST order number.")
        config = self._get("/version")
        hosts = config.get("hosts")
        if (config.get("environment") != "test" or not isinstance(hosts, dict)
                or hosts.get("esia_host") not in (ESIA_TEST, ESIA_TEST + "/")
                or hosts.get("svcdev_host") not in (EPGU_TEST, EPGU_TEST + "/")):
            raise SubmissionStatusError("The local gateway must use the direct TEST environment.")
        page = self._get(f"/getOrdersStatus?pageNum=0&pageSize=1&orderIds={reference}")
        rows = page.get("content")
        if (type(page.get("count")) is not int or page["count"] != 1
                or type(page.get("totalCount")) is not int or page["totalCount"] != 1
                or not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict)):
            raise SubmissionStatusError("Expected one EPGU status record.")
        row = rows[0]
        if str(row.get("orderId")) != reference or row.get("orderSearchStatus") != "FOUND":
            raise SubmissionStatusError("The gateway did not find a matching EPGU order.")
        status = row.get("status")
        code = status.get("statusId") if isinstance(status, dict) else None
        if type(code) is not int or not 0 <= code <= 2_147_483_647:
            raise SubmissionStatusError("The gateway returned an invalid EPGU status code.")
        return {"state": f"EPGU application status {code}", "events": []}
