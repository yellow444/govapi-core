"""Read application status and Bell events from a local GovAPI Core over MCP stdio."""
import argparse
from http.client import HTTPConnection, HTTPException
import json
import re
from typing import Any, Literal
from urllib.parse import urlencode

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from govapi_mcp import __version__
from govapi_mcp.contracts import EVENT_LABELS, LOCAL_REFERENCE

APPLICATIONS = "/api/fit-connect/applications"
NOTIFICATIONS = "/api/fit-connect/notifications"
REFERENCE = re.compile(r"[0-9a-f]{8}")
BELL_SUBJECT = re.compile(r"Application ([0-9a-f]{8}) · (\w+)")
MAX_RESPONSE = 128 * 1024
SG_RESPONSE = 512 * 1024


def get_local(port, path, timeout=20, *, max_response=MAX_RESPONSE):
    connection = HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("GET", path, headers={"Accept": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise ToolError("Core could not provide the requested data. Check its local configuration.")
        body = response.read(max_response + 1)
        if len(body) > max_response:
            raise ToolError("The local Core response exceeded the read limit.")
        return json.loads(body)
    except (OSError, HTTPException, ValueError):
        raise ToolError("Could not read local Core. Check that it is running on the configured port.") from None
    finally:
        connection.close()


def short_reference(value):
    if value is None:
        return None
    normalized = value.strip().lower()
    if not REFERENCE.fullmatch(normalized):
        raise ToolError("Use the eight-character application reference shown in Core.")
    return normalized


def create_server(port):
    server = MCPServer("GovAPI Hub", version=__version__)

    @server.resource("govapi://local/capabilities", mime_type="application/json")
    def local_capabilities() -> dict[str, Any]:
        """List loaded countries, their configured read tools and any built-in public example."""
        return get_local(port, "/api/read-capabilities")

    @server.resource("govapi://catalog/countries", mime_type="application/json")
    def catalog_countries() -> dict[str, Any]:
        """List jurisdictions in the public service directory, including those with no connected plugin."""
        return get_local(port, "/api/service-directory")

    @server.resource("govapi://catalog/regional-services", mime_type="application/json")
    def catalog_regional_services() -> dict[str, Any]:
        """List regional services once, with separate member jurisdiction availability."""
        return get_local(port, "/api/regional-services")

    @server.resource("govapi://catalog/countries/{code}", mime_type="application/json")
    def catalog_services(code: str) -> dict[str, Any]:
        """Read services, roles, existing tools, pricing, sources and deferred operator checks. '?' means unconfirmed and '—' means outside that service's scope."""
        if not re.fullmatch(r"[A-Za-z]{3}", code):
            raise ToolError("Use a three-letter jurisdiction code from govapi://catalog/countries.")
        return get_local(port, "/api/service-directory/" + code.upper())

    @server.tool(annotations=ToolAnnotations(
        read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True,
    ))
    def get_application_status(reference: str | None = None, country: Literal["de", "pl", "gb"] = "de") -> dict[str, Any]:
        """Read Germany FIT-Connect, Poland KSeF or UK HMRC VAT TEST by local reference."""
        if country == "gb":
            if reference is not None and not re.fullmatch(r"vat-[a-f0-9]{20}", reference):
                raise ToolError("Use the HMRC sandbox operation alias shown in Core.")
            record = get_local(port, "/api/hmrc-vat-test/return" + ("/" + reference if reference else ""))
            return {"country": "gb", "environment": "test", "application": record["operation"],
                    "status": record["state"], "events": record["events"]}
        if country == "pl":
            endpoint = "/api/ksef-test/applications"
            if reference is None:
                records = get_local(port, endpoint)
                if not records:
                    raise ToolError("No local KSeF TEST operation was found.")
                record = records[0]
            else:
                if not LOCAL_REFERENCE.fullmatch(reference):
                    raise ToolError("Use the local KSeF TEST alias shown in Core.")
                record = get_local(port, endpoint + "/" + reference)
            return {"country": "pl", "environment": "test", "application": record["operation"],
                    "status": record["state"], "recorded_at": record["completed_utc"]}
        selected = short_reference(reference)
        applications = get_local(port, APPLICATIONS)
        candidates = [app for app in applications if app["reference"][:8] == selected] if selected else applications[:1]
        if not candidates:
            raise ToolError("No matching recent Germany TEST application was found.")
        if len(candidates) > 1:
            raise ToolError("The short reference matches more than one recent application. Check the status in Core.")
        application = candidates[0]["reference"]
        status = get_local(port, f"{APPLICATIONS}/{application}")
        return {
            "environment": "test",
            "application": application[:8],
            "status": status["state"],
            "events": [{"type": event["type"], "timestamp": event["timestamp"]} for event in status["events"]],
        }

    @server.tool(annotations=ToolAnnotations(
        read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False,
    ))
    def list_notifications(limit: int = 10, reference: str | None = None,
                           country: Literal[
                               "ad", "ae", "ag", "al", "am", "at", "au", "az", "ba", "bb", "bd", "be", "bf", "bg", "bh",
                               "bj", "bn", "bo", "br", "bs", "bt", "bw", "bx", "by", "bz", "ca", "cd", "cg", "ch", "ci", "cl",
                               "cm", "cn", "co", "cu", "cv", "cy", "cz", "de", "dj", "dk", "dm", "do", "dz", "ee", "eg", "em", "es", "et",
                               "fi", "fm", "fr", "gb", "gd", "ge", "gh", "gm", "gr", "gy", "hk", "hn", "hr", "hu", "id", "ie",
                               "il", "in", "ir", "is", "it", "jm", "jo", "jp", "ke", "kg", "kh", "ki", "kp", "kr", "kw", "kz",
                               "la", "lb", "lc", "li", "lk", "lr", "ls", "lt", "lu", "lv", "ma", "mc", "md", "me", "mg", "mh",
                               "mk", "mn", "mo", "mt", "mu", "mv", "mw", "mx", "my", "mz", "na", "ne", "ng", "ni", "nl", "no",
                               "np", "nz", "oa", "om", "pa", "pe", "pg", "ph", "pk", "pl", "pt", "pw", "qa", "ro", "rs", "ru",
                               "rw", "sb", "sc", "se", "sg", "si", "sk", "sl", "sm", "sn", "so", "ss", "st", "sy", "sz", "th", "tj",
                               "tl", "tm", "tn", "to", "tr", "tt", "tv", "tw", "tz", "ua", "ug", "us", "uy", "uz", "vc",
                               "ve", "vn", "vu", "ws", "xk", "za", "zm", "zw",
                           ] = "de",
                           source: Literal["country", "vies", "madrid"] = "country") -> dict[str, Any]:
        """Read a local Bell archive. For VIES or Madrid, specify the source and local alias. Use the regional office code for a regional Madrid record."""
        if not 1 <= limit <= 25:
            raise ToolError("Choose a notification limit from 1 to 25.")
        if source in ("vies", "madrid"):
            if reference is None or not LOCAL_REFERENCE.fullmatch(reference):
                raise ToolError("This archive needs one configured local alias.")
            return get_local(port, "/api/bell-archive?" + urlencode(
                {"country": country, "reference": reference, "limit": limit, "source": source}))
        if country != "de":
            params = {"country": country, "limit": limit}
            if reference is not None:
                if not LOCAL_REFERENCE.fullmatch(reference):
                    raise ToolError("Use the local alias configured in Core.")
                params["reference"] = reference
            endpoint = "/api/notify-archive?" if country in ("gb", "ca") else "/api/bell-archive?"
            if country == "sg":
                return get_local(port, endpoint + urlencode(params), max_response=SG_RESPONSE)
            return get_local(port, endpoint + urlencode(params))
        selected = short_reference(reference)
        feed = get_local(port, NOTIFICATIONS)
        notifications = []
        for item in feed["items"]:
            match = BELL_SUBJECT.fullmatch(item["subject"])
            if match is None:
                continue
            application, state = match.groups()
            if state in EVENT_LABELS.values() and (selected is None or selected == application):
                notifications.append({"application": application, "status": state, "timestamp": item["received_at"]})
        return {"environment": "test", "notifications": notifications[:limit]}

    @server.tool(annotations=ToolAnnotations(
        read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True,
    ))
    def get_vat_registration(country: str, alias: str) -> dict[str, Any]:
        """Check EU cross-border VAT registration for a configured counterparty or an official test example.
        Use the issuing country profile (gr for Greece, gb for Northern Ireland) and a local alias.
        """
        if not re.fullmatch(r"[a-z]{2}", country) or not LOCAL_REFERENCE.fullmatch(alias):
            raise ToolError("Use the issuing country profile and a configured local VIES alias.")
        return get_local(port, "/api/vies?" + urlencode({"country": country, "alias": alias}), timeout=20)

    @server.tool(annotations=ToolAnnotations(
        read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True,
    ))
    def get_provider_status(country: str, alias: str) -> dict[str, Any]:
        """Read a status by the country code and local alias configured in Core."""
        if not re.fullmatch(r"[a-z]{2}", country) or not LOCAL_REFERENCE.fullmatch(alias):
            raise ToolError("Use a supported country and the local alias configured in Core.")
        query = urlencode({"country": country, "reference": alias})
        status = get_local(port, "/api/provider-status?" + query, timeout={"hk": 40, "lr": 60, "cm": 150, "ss": 75, "dj": 65, "bn": 65, "dm": 45, "nr": 45, "mz": 45, "gm": 45, "sc": 45, "hn": 150, "ae": 60, "kw": 45, "lc": 60, "ph": 35, "pg": 150, "to": 90}.get(country, 20),
                           max_response=SG_RESPONSE if country == "sg" else MAX_RESPONSE)
        output = {"country": country, "kind": status["kind"], "status": status["state"], "events": status["events"]}
        if country == "za":
            output.update((key, status[key]) for key in ("ocid", "tender_id", "submission_start",
                          "submission_deadline", "awards", "contracts", "source"))
            return output
        if country == "ni":
            from public_case_watch import NI_DETAILS

            output.update((key, status[key]) for key in ("issue", "publication_date", "errata", *NI_DETAILS))
        if country == "lu" and "filing_date" in status:
            from public_case_watch import LU_FIELDS

            output.update((key, status[key]) for key in LU_FIELDS)
        if country == "gb" and status["kind"] == "FSA public food hygiene rating":
            output.update((key, status[key]) for key in (
                "scheme", "rating_value", "rating_date", "new_rating_pending", "read_at",
                "source", "source_url", "licence_url", "attribution", "environment",
            ))
            return output
        if country == "sg" and status["kind"] == "GeBIZ published tender result":
            output.update((key, status[key]) for key in (
                "tender_no", "filter", "tender_count", "record_count", "results", "source", "source_url", "licence_url",
                "dataset_updated_at", "dataset_freshness", "read_at", "attribution", "retrieval", "environment",
            ) if key in status)
            return output
        if status["kind"] == "WIPO Madrid designation":
            output.update((key, status[key]) for key in ("actions", "extract_date", "source", "source_url", "retrieval", "environment"))
            return output
        if country in ("dm", "gd", "lc") and status["kind"] == "CARICOM MDEX voyage arrival":
            output.update((key, status[key]) for key in ("environment", "retrieval", "source", "source_url", "mdex_receipt", "receipt_email_successful") if key in status)
            return output
        if country == "ls":
            output.update((key, status[key]) for key in ("source", "source_url", "environment", "environment_source",
                                                         "retrieval", "server_signed_local", "file_processing_status") if key in status)
        if country == "us" and "retrieval" in status:
            output.update((key, status[key]) for key in ("source", "source_url", "retrieval", "created_date_local",
                                                        "last_modified_date_local", "closed_date_local") if key in status)
        if country == "sl":
            output.update((key, status[key]) for key in ("source", "source_url", "environment", "retrieval", "contract_signed_on"))
        if country in ("qa", "fm", "pw", "so", "tj", "tm", "tv", "ve"):
            output.update((key, status[key]) for key in ("source", "source_url", "environment", "retrieval", "decision_date") if key in status)
        if country == "et":
            output.update((key, status[key]) for key in ("source", "source_url", "environment", "retrieval"))
        if country == "dm":
            output.update((key, status[key]) for key in ("source", "source_url", "retrieval", "decision_date", "decision_date_printed") if key in status)
        if country == "ki":
            output.update((key, status[key]) for key in ("award_year", "approved_value_aud", "source", "source_url", "retrieval"))
        if country == "nr":
            output.update((key, status[key]) for key in ("source", "source_url", "retrieval", "decision_date", "publication_date"))
        if country == "ga":
            output.update((key, status[key]) for key in ("source", "decision_date", "publication_date", "application_dated_on") if key in status)
        if country == "ir":
            if status.get("submission_acknowledged") is True:
                output["submission_acknowledged"] = True
            output.update((key, status[key]) for key in ("environment", "environment_source", "retrieval", "source", "source_url"))
            output.update((key, status[key]) for key in ("processing_status", "invoice_status", "article6_status") if key in status)
        if country == "tn":
            output.update((key, status[key]) for key in ("source", "environment", "environment_source", "reference_date_printed"))
        if country in ("rw", "ne"):
            output.update((key, status[key]) for key in ("source", "environment", "environment_source", "receipt_issued_local"))
        if country == "rs":
            output["environment"] = "test"
            if "change_date" in status:
                output["change_date"] = status["change_date"]
        if country in ("bj", "cd", "cy", "gr", "hu", "pl"):
            output.update((key, status[key]) for key in ("source", "environment") if key in status)
        if country == "kr":
            output.update(document_date=status["document_date"], source=status["source"], environment=status["environment"])
        if country == "jp":
            output.update((key, status[key]) for key in ("environment", "selected_notice_listed", "notice_issue_date") if key in status)
        if country in ("bo", "cg", "no", "it") and "environment" in status:
            output["environment"] = status["environment"]
        if country == "bg":
            output.update((key, status[key]) for key in ("environment", "opened_at") if key in status)
        if country in ("vu", "ws"):
            output.update((key, status[key]) for key in ("environment", "source", "sdc_time"))
        if country == "pt":
            output.update((key, status[key]) for key in ("environment", "message_status", "message_date", "message_source") if key in status)
        if country == "ro" and "receipt_matched" in status:
            output.update(environment=status["environment"], receipt_matched=status["receipt_matched"])
        if country == "pe" and "cdr_state" in status:
            output.update((key, status[key]) for key in ("environment", "cdr_state", "cdr_date") if key in status)
        if country == "sa":
            output.update(environment=status["environment"], source=status["source"])
        if country == "fi" and "updated_datetime" in status:
            output.update(updated_datetime=status["updated_datetime"], source=status["source"],
                          source_url=status["source_url"], environment="prod")
        if country == "fi" and "trade_register_status_code" in status:
            output.update((key, status[key]) for key in (
                "trade_register_status_code", "business_id_status_code", "company_situations",
                "registration_date", "end_date", "record_last_modified", "read_at", "source",
                "source_url", "licence_url", "attribution", "environment",
            ))
        if country == "mk":
            output.update(contract_date=status["contract_date"], bureau_dispatch_date=status["bureau_dispatch_date"],
                          source=status["source"])
        if country == "ph" and status.get("environment") == "test":
            output.update(source=status["source"], environment="test", response_time_local=status["response_time_local"])
        if country == "ph" and "retrieved_on" in status:
            output.update(source=status["source"], retrieved_on=status["retrieved_on"])
        if country == "bd" and "notification_date" in status:
            output.update(notification_date=status["notification_date"], contract_signing_date=status["contract_signing_date"],
                          source=status["source"], retrieval=status["retrieval"])
        if country in ("pg", "sb"):
            output.update(source=status["source"], registration_date=status["registration_date"])
        if country == "to":
            output.update(source=status["source"], ct_commencement_date=status["ct_commencement_date"],
                          classification_register_as_of=status["classification_register_as_of"])
        if country == "sc":
            output.update((key, status[key]) for key in ("source", "retrieval", "surrender_effective_on", "notice_published_on"))
        if country == "az":
            output.update({k: status[k] for k in ("source", "retrieval", "licence_issue_date", "licence_revocation_date") if k in status})
        if country == "mh":
            output.update(source=status["source"], existence_date=status["existence_date"], report_as_of=status["report_as_of"])
        if country == "mz":
            output.update((key, status[key]) for key in ("licence_category", "licence_rows", "register_edition", "source", "source_url", "retrieval"))
        if country == "bf":
            output.update((key, status[key]) for key in ("approval_date", "source", "source_url", "retrieval"))
        if country == "gd":
            output.update((key, status[key]) for key in ("registration_expired_on", "cancellation_effective_on", "notice_dated_on", "source", "source_url", "retrieval")
                          if key in status)
        if country == "lb":
            output.update((key, status[key]) for key in ("published_history", "source", "source_url", "retrieval", "environment"))
        if country == "ad":
            output.update((key, status[key]) for key in ("report_year", "published_history", "source", "source_url", "retrieval"))
        if country == "sn":
            output.update((key, status[key]) for key in ("source", "filing_received_on", "decision_date", "retrieval"))
        if country in ("sz", "tl"):
            output.update(source=status["source"], notice_published_on=status["notice_published_on"], retrieval=status["retrieval"])
        if country == "uz":
            output.update(source=status["source"], order_date=status["order_date"],
                          licence_issue_date=status["licence_issue_date"], retrieval=status["retrieval"])
        if country == "lr" and "decision" in status:
            output.update(kind="Liberia PPCC award decision", source=status["source"], source_url=status["source_url"],
                          retrieval=status["retrieval"], decision=status["decision"])
        elif country == "lr" and "buyer_search" in status:
            output.update(kind="Liberia PPCC buyer tenders", source=status["source"], source_url=status["source_url"],
                          retrieval=status["retrieval"], buyer_search=status["buyer_search"])
        elif country == "lr" and "buyer_awards" in status:
            output.update(kind="Liberia PPCC buyer awards", source=status["source"], source_url=status["source_url"],
                          retrieval=status["retrieval"], buyer_awards=status["buyer_awards"])
        elif country == "lr" and "supplier_history" in status:
            output.update(source=status["source"], source_url=status["source_url"],
                          retrieval=status["retrieval"], supplier_history=status["supplier_history"])
        elif country == "lr" and "tender" in status:
            output.update(source=status["source"], source_url=status["source_url"],
                          retrieval=status["retrieval"], tender=status["tender"])
        elif country == "lr":
            output.update(source=status["source"], award_at=status["award_at"],
                          package_published_at=status["package_published_at"], retrieval=status["retrieval"])
        if country == "lc":
            output.update(source=status["source"], source_url=status["source_url"], retrieval=status["retrieval"],
                          class_of_business=status["class_of_business"], register_as_of=status["register_as_of"])
        if country == "by":
            fields = ("registration_date",) if "registration_date" in status else ("environment", "environment_source", "receipt_time_local")
            output.update((key, status[key]) for key in fields)
        if country in ("by", "gm", "kh", "kw"):
            output.update(source=status["source"], source_url=status["source_url"], retrieval=status["retrieval"])
        if country == "li":
            output.update(source=status["source"], retrieval=status["retrieval"],
                          licence_change_date=status["licence_change_date"], report_as_of=status["report_as_of"])
        if country == "kg":
            output.update(source=status["source"], award_date=status["award_date"], retrieval=status["retrieval"],
                          compiled_release_date=status["compiled_release_date"])
        if country == "bs":
            output.update(source=status["source"], register_as_of=status["register_as_of"], retrieval=status["retrieval"])
        if country == "xk":
            output.update(source=status["source"], award_date=status["award_date"], retrieval=status["retrieval"])
        if country == "sb":
            output["retrieval"] = status["retrieval"]
        if country == "vc":
            output.update(source=status["source"], licence_period_start=status["licence_period_start"],
                          licence_period_end=status["licence_period_end"])
        if country == "la":
            output.update(source=status["source"], authorization_date=status["authorization_date"], expiry_date=status["expiry_date"])
        if country == "ae":
            output.update(source=status["source"], certificate_issued_date=status["certificate_issued_date"],
                          certificate_expiry_date=status["certificate_expiry_date"])
        if country == "ma":
            output.update(source=status["source"], approval_issued_date=status["approval_issued_date"], register_as_of=status["register_as_of"])
        if country == "ng":
            output.update(approval_date=status["approval_date"], source=status["source"])
        if country == "cn":
            output["review_completed_date"] = status["review_completed_date"]
        if country == "cm":
            output.update((key, status[key]) for key in ("tender_number", "buyer", "invitation_id", "decisions",
                                                         "source", "source_url", "retrieval", "environment"))
        if country == "ss":
            output.update((key, status[key]) for key in ("source", "source_url", "retrieval", "environment"))
            if "registration" in status:
                output.update(registration=status["registration"])
            else:
                output.update(record_id=status["record_id"], bid_number=status["bid_number"])
                if "bid" in status:
                    output.update(bid=status["bid"], pdf_url=status["pdf_url"])
                else:
                    output["contract"] = status["contract"]
        if country == "dj":
            output.update(number=status["number"], source_url=status["source_url"], lots=status["lots"])
        if country == "ba":
            fields = ("record_id", "last_updated", "publication_date", "announced", "number", "procedure_id",
                      "contract_date", "contracting_authority_id", "supplier_group_id", "value",
                      "procedure_status", "procurement_notice_id", "submission_deadline", "bid_opening",
                      "outcome_notices")
            output.update({key: status[key] for key in fields if key in status})
        if country in ("cn", "gy", "hr", "sm"):
            output["publication_date"] = status["publication_date"]
        if country in ("sm", "bn"):
            output.update(pdf_pages=status["pdf_pages"], pdf_sha256=status["pdf_sha256"])
        if country in ("bt", "mo", "gh", "bw", "na", "ie", "hk", "ch", "jm", "bn", "ph", "mc", "lk", "ke", "ug", "in", "tr", "hr") and "decision_date" in status:
            output["decision_date"] = status["decision_date"]
        if country == "hk" and "history" in status:
            output["history"] = status["history"]
        if country == "be" and "notification_date" in status:
            output["notification_date"] = status["notification_date"]
        if country == "th":
            output["award_date"] = status["award_date"]
        if country == "tw" and "latest_response_date" in status:
            output["latest_response_date"] = status["latest_response_date"]
        if country == "vn" and "processing_date" in status:
            output["processing_date"] = status["processing_date"]
        if country == "tt":
            output["status_date"] = status["status_date"]
        if country == "na":
            output.update(received_date=status["received_date"], source=status["source"])
        if country == "bb":
            output.update(received_at=status["received_at"], source=status["source"])
        if country in ("bh", "bt", "bw", "ch", "cn", "gh", "mo", "gy", "hk", "hn", "hr", "id", "in", "mn", "th", "tr", "tt", "tw", "vn"):
            output["source"] = status["source"]
        if country == "ch":
            output["retrieved_on"] = status["retrieved_on"]
        return output

    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-port", type=int, default=8765, help="Local Core HTTP port.")
    args = parser.parse_args()
    if not 1 <= args.core_port <= 65535:
        parser.error("--core-port must be between 1 and 65535.")
    create_server(args.core_port).run(transport="stdio")


if __name__ == "__main__":
    main()
