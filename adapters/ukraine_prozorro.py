"""Read one published AMCU procurement complaint and its dated milestones."""
from datetime import datetime, timezone
import re

from adapters.public_cases import public_json
from adapters.submission_status import SubmissionStatusError


STATES = {"pending", "accepted", "stopping", "satisfied", "mistaken", "invalid",
          "declined", "stopped", "resolved", "cancelled"}
MILESTONES = {"dateSubmitted": "Complaint submitted", "dateDecision": "Complaint decision recorded",
              "dateCanceled": "Complaint cancellation recorded"}
ID = re.compile(r"[0-9a-f]{32}")


class ProcurementComplaint:
    def status(self, reference):
        parts = reference.split("/")
        if len(parts) not in (2, 3) or not all(ID.fullmatch(part) for part in parts):
            raise ValueError("Use a tender, optional award and complaint ID from the public record.")
        tender, complaint = parts[0], parts[-1]
        parent = f"/api/2.5/tenders/{tender}"
        if len(parts) == 3:
            parent += "/awards/" + parts[1]
        result = public_json("public-api.prozorro.gov.ua", parent + "/complaints/" + complaint)
        row = result.get("data") if isinstance(result, dict) else None
        if (not isinstance(row, dict) or row.get("id") != complaint or row.get("type") != "complaint"
                or not isinstance(row.get("status"), str) or row["status"] not in STATES):
            raise SubmissionStatusError("Expected one published formal complaint on the configured record.")
        events = []
        for field, label in MILESTONES.items():
            raw = row.get(field)
            if raw is None:
                continue
            try:
                stamp = datetime.fromisoformat(raw)
                if stamp.utcoffset() is None:
                    raise ValueError
            except (TypeError, ValueError):
                raise SubmissionStatusError("Invalid complaint milestone timestamp.") from None
            events.append({"type": label, "timestamp": stamp.astimezone(timezone.utc).isoformat()})
        return {"state": row["status"], "events": events}
