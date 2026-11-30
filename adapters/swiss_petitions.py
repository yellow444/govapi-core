"""Read a published petition of the Swiss Federal Assembly in Curia Vista."""

from datetime import UTC, date, datetime, timedelta
import re
from urllib.parse import quote, urlencode
from uuid import UUID

from adapters.public_cases import EXAMPLE, one_record, public_json
from adapters.submission_status import SubmissionStatusError


SOURCE = "Parlamentsdienste der Bundesversammlung, Bern"
HOST = "ws.parlament.ch"
NUMBER = re.compile(r"[1-2][0-9]{7}")
FIELDS = ("ID,Language,BusinessType,BusinessTypeName,BusinessStatus,BusinessStatusText,"
          "Bills/ID,Bills/BusinessNumber,Bills/Language,Bills/Resolutions/Language,"
          "Bills/Resolutions/ResolutionDate,Bills/Resolutions/ResolutionText,"
          "Bills/Resolutions/Council,Bills/Resolutions/IdBill")


def complete_rows(collection):
    if isinstance(collection, list):
        return collection
    if isinstance(collection, dict) and not collection.get("__next") and isinstance(collection.get("results"), list):
        return collection["results"]
    return []


def last_council_decision(row):
    """Return the later date only for two explicitly matching decisions on one bill."""
    bills = complete_rows(row.get("Bills"))
    if len(bills) != 1 or not isinstance(bills[0], dict):
        return None
    bill = bills[0]
    if bill.get("BusinessNumber") != row["ID"] or bill.get("Language") != "DE":
        return None
    decisions = complete_rows(bill.get("Resolutions"))
    if len(decisions) != 2:
        return None
    days = {}
    try:
        bill_id = UUID(bill["ID"])
        for item in decisions:
            council = item["Council"]
            if (type(council) is not int or council not in (1, 2) or council in days
                    or item["Language"] != "DE" or UUID(item["IdBill"]) != bill_id
                    or item["ResolutionText"] != "Keine Folge gegeben"):
                return None
            instant = re.fullmatch(r"/Date\((-?[0-9]{1,15})\)/", item["ResolutionDate"])
            if not instant:
                return None
            whole_days, remainder = divmod(int(instant[1]), 86_400_000)
            if remainder:
                return None
            days[council] = date(1970, 1, 1) + timedelta(days=whole_days)
    except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
        return None
    return max(days.values()).isoformat()


class SwissPetition:
    def status(self, reference):
        example = reference == EXAMPLE
        if not example and not NUMBER.fullmatch(reference):
            raise ValueError("Use the eight-digit Curia Vista business ID.")
        params = {"$select": FIELDS, "$expand": "Bills/Resolutions", "$format": "json"}
        path = "/odata.svc/Business"
        if example:
            params.update({"$filter": "BusinessType eq 10 and Language eq 'DE'", "$orderby": "ID desc", "$top": "1"})
        else:
            path += f"(ID={reference},Language='DE')"
        payload = public_json(HOST, path + "?" + urlencode(params, quote_via=quote))
        data = payload.get("d") if isinstance(payload, dict) else None
        row = one_record(complete_rows(data)) if example else data
        if not isinstance(row, dict):
            raise SubmissionStatusError("The published petition is unavailable.")
        number, state = row.get("ID"), row.get("BusinessStatusText")
        if (type(number) is not int or not NUMBER.fullmatch(str(number)) or not example and str(number) != reference
                or row.get("Language") != "DE" or row.get("BusinessType") != 10 or row.get("BusinessTypeName") != "Petition"
                or type(row.get("BusinessStatus")) is not int or not isinstance(state, str)
                or not re.fullmatch(r"[\w ,./()'’–-]{1,110}", state)):
            raise SubmissionStatusError("Expected the German published status of the selected petition.")
        result = {"state": state, "events": [], "source": SOURCE, "retrieved_on": datetime.now(UTC).date().isoformat()}
        if state == "Erledigt" and (day := last_council_decision(row)):
            result["decision_date"] = day
        return result
