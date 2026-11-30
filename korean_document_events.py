"""Safe public fields for one KIPRISPlus document observation."""

from datetime import date
import re

SOURCES = {"live": "KIPRISPlus API", "saved": "Retained KIPRISPlus XML", "example": "KIPRISPlus publisher example"}
LABELS = {"accepted": "Patent application accepted", "notice": "Examiner notice of reasons for refusal dispatched",
          "grant": "Decision to grant dispatched"}


def observation(value, environment):
    mode, code, day = value.split(".")
    if (mode not in SOURCES or code not in LABELS or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day)
            or date.fromisoformat(day).isoformat() != day or environment != ("demo" if mode == "example" else "prod")):
        raise ValueError("Invalid KIPRISPlus document observation.")
    return {"status": LABELS[code], "source": SOURCES[mode], "document_date": day}
