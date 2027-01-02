"""Serve the GovAPI Hub public workspace on loopback."""
import argparse
from datetime import datetime, timezone
import hashlib
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import sqlite3
from sdk_api import Problem, ReadAPI
from urllib.parse import parse_qs, urlsplit
from service_directory import country_list, service_directory
from madrid_regions import REGIONS, office_profile, regional_directory
from adapters.vies_archive import ViesArchive
from adapters.sierra_leone_contracts import binding as sl_contract_binding
from adapters.madrid_designations import MadridDesignations
from adapters.madrid_archive import MadridArchive
from adapters.eu_vies import ISSUERS, Vies, ViesUnavailable

from adapters.fit_connect import FitConnectError, TestAdapter
from adapters.fit_connect_bell import FitConnectBell
from adapters.demarches_numeriques import EVENTS as DOSSIER_EVENTS
from adapters.isds_status import EVENT_TYPES as ISDS_EVENTS, PILOT_ALIAS, PILOT_REFERENCE, REGISTRY_REPLY_EVENT, IsdsStatusError, IsdsTestSender
from adapters.message_status import FI_OUTBOUND
from adapters.slovak_edesk import NOTICE_RECEIVED
from adapters.slovenian_edavki import REPLY_DEPOSITED
from adapters.notify_status import HOSTS as NOTIFY_HOSTS, STATUSES as NOTIFY_STATES
from adapters.japan_egov import notice_binding
from adapters.korea_kipris import document_binding as korean_binding
from adapters.china_samr import clearance_binding
from adapters.bhutan_acceptance import binding as bhutan_acceptance_binding
from adapters.macao_dsal import binding as macao_award_binding
from adapters.ghana_award import award_binding
from adapters.kiribati_award import binding as ki_binding
from adapters.vincent_insurers import insurance_binding, selector as insurance_selector
from adapters.lao_laoreg import registration_binding as lao_registration_binding
from adapters.uae_ecas import certificate_binding
from adapters.morocco_onssa import permit_binding
from adapters.tonga_consumption_tax import ct_binding
from adapters.mongolia_petition import petition_binding
from adapters.nigeria_greenbook import registration_binding
from adapters.hungary_nav import STATES as NAV_STATES, NavStatusError
from adapters.drc_edef import ALIAS as CD_ALIAS, KIND as CD_KIND, PILOT as CD_PILOT, EdefTest
from adapters.benin_emecef import ALIAS as BJ_ALIAS, CONFIRMED as BJ_CONFIRMED, KIND as BJ_KIND, PILOT as BJ_PILOT, EmecefTest
from adapters.cyprus_notify import ACCEPTED as CY_ACCEPTED, ALIAS as CY_ALIAS, KIND as CY_KIND, PILOT as CY_PILOT, CyprusNotifyPilot
from adapters.hungary_nav_pilot import ALIAS as NAV_ALIAS, PILOT as NAV_PILOT, NavPilot
from korean_document_events import observation as korean_observation
from adapters.rwanda_vsdc import STATE as RW_RECEIPT
from adapters.tunisia_sftp import SOURCE as TN_SOURCE, STATE as TN_STATE, printed_date as tn_date
from adapters.niger_secef import SOURCE as NE_SOURCE, STATE as NE_RECEIPT
from adapters.serbia_sef import STATES as SEF_STATES, invoice_binding, provider_time
from adapters.serbia_sef_pilot import ALIAS as SEF_ALIAS, PILOT as SEF_PILOT, SefPilot
from adapters.provider_status import COUNTRY_ADAPTERS, ProviderStatusError, ProviderStatuses, bind_provider
from adapters.public_cases import EXAMPLE, EXAMPLE_ALIAS
from adapters.bangladesh_award import award_binding as bppa_binding
from adapters.philippines_eis import STATES as EIS_STATES, binding as eis_binding
from adapters.azerbaijan_payments import binding as cbar_binding, selected as cbar_selected
from adapters.seychelles_fsa import binding as fsa_dealer_binding, selection as fsa_dealer_selection
from public_case_watch import az_observation, sc_observation
from adapters.marshall_entity_report import binding as mh_binding, selector as mh_selector
from adapters.belarus_taxpayer import case_binding as by_binding, selector as by_selector
from adapters.burkina_sfe import binding as bf_binding, selector as bf_selector
from adapters.ethiopia_receipt_order import binding as et_order_binding
from adapters.grenada_broker_notice import binding as gd_binding, selector as gd_selector
from adapters.andorra_ombudsman import binding as ad_binding
from adapters.guinea_bissau_procurement import binding as gw_binding
from adapters.south_sudan_contract import binding as ss_binding
from public_case_watch import ss_event
from adapters.cameroon_procurement import binding as cm_binding
from public_case_watch import cm_changes, cm_event
from adapters.bosnia_award import binding as ba_binding, selector as ba_selector
from adapters.luxembourg_petitions import binding as lu_binding
from adapters.djibouti_cnmp import binding as dj_binding
from public_case_watch import check_cnmp_identity, cnmp_event
from public_case_watch import ba_event
from public_case_watch import gebiz_changes, gebiz_event
from adapters.singapore_gebiz import binding as gebiz_binding, selector as gebiz_selector
from public_case_watch import gw_event
from public_case_watch import SEQUENCED_SOURCES, sequenced_event
from adapters.brunei_judgments import binding as bn_binding
from adapters.san_marino_land import binding as sm_binding
from adapters.jamaica_gojep import binding as jm_binding
from adapters.hong_kong_planning import binding as hk_binding, matches_quarter
from public_case_watch import be_event
from adapters.brussels_permits import binding as be_binding
from public_case_watch import mz_event
from adapters.mozambique_intic import binding as mz_binding
from adapters.nicaragua_gaceta import binding as ni_binding
from public_case_watch import ni_event
from adapters.lebanon_procurement import binding as lb_binding
from public_case_watch import ad_observation, lb_observation
from adapters.senegal_procurement_appeal import binding as sn_binding, selector as sn_selector
from adapters.timor_bank_licence import binding as tl_binding, selector as tl_selector
from adapters.eswatini_intention import binding as sz_binding, selector as sz_selector
from adapters.uzbekistan_napp import binding as napp_binding
from public_case_watch import SL_SIGNED, sl_signed_on, mh_observation, mh_report_key, BY_SPT_ENVIRONMENTS, by_receipt_time, by_registration, bf_observation, gd_observation, WIPO_CASES, wipo_observation, sn_observation, sz_publication, tl_publication, uz_observation
from adapters.liberia_award import binding as liberia_binding
from public_case_watch import LIBERIA_AWARD, LIBERIA_BUDGET_FIELDS, LIBERIA_PROCUREMENT_FIELDS, LIBERIA_SCOPE_FIELDS
from public_case_watch import liberia_observation_times, liberia_tender_event
from public_case_watch import LIBERIA_DECISION, liberia_buyer_event, liberia_decision_event, liberia_supplier_event
from public_case_watch import liberia_buyer_awards_event
from adapters.saint_lucia_fsra import binding as lc_insurer_binding, selector as lc_insurer_selector
from public_case_watch import lc_observation
from adapters.kuwait_cbk import binding as kw_company_binding
from adapters.iran_invoice_live import invoice_binding as ir_invoice_binding
from adapters.iran_invoice_lifecycle import is_lifecycle as ir_is_lifecycle
from adapters.submission_status import SubmissionStatusError as InquiryReadError
from adapters.cambodia_qip import binding as kh_evidence_binding, document_state as kh_state, selector as kh_selection
from adapters.gambia_clearing_agents import binding as gm_agent_binding
from adapters.liechtenstein_fma import binding as fma_trust_binding
from adapters.kyrgyz_procurement import binding as kyrgyz_award_binding
from adapters.bahamas_central_bank import binding as bahamas_institution_binding
from public_case_watch import bs_observation
from adapters.kosovo_procurement import binding as kosovo_award_binding
from public_case_watch import li_trust_observation, KG_AWARD, kg_award_dates, VC_INSURANCE, vc_period, KOSOVO_AWARD, LAOREG_LISTED, laoreg_dates, BANGLADESH_AWARD, bppa_dates, public_attribution, PUBLIC_STATES, fixed_alias
from adapters.ksef_test_status import KsefTestStore
from adapters.ksef_buyer import SOURCE as KSEF_BUYER_SOURCE, STATE as KSEF_BUYER_STATE
from adapters.hmrc_vat import EVENT as VAT_EVENT, VatError, VatSandbox
from adapters.norway_correspondence import ALIAS as NO_ALIAS, PILOT as NO_PILOT, PUBLISHED as NO_PUBLISHED, CorrespondencePilot
from adapters.bg_pilot import ALIAS as BG_ALIAS, PILOT as BG_PILOT, OPENED as BG_OPENED, SsevPilot, valid_stamp
from adapters.bg_delivery import BulgarianDeliveryError
from adapters.fiji_taxcore import SHARED_SOURCE as TAXCORE_SOURCE, receipt_time as taxcore_time
from adapters.feap_pilot import FeapPilot, ALIAS as PT_ALIAS, PILOT as PT_PILOT, PROCESS as PT_PROCESS, QUEUE_SOURCE
from adapters.portugal_feap import STATES as PT_MESSAGES
from adapters.mydata_pilot import ALIAS as GR_ALIAS, PILOT as GR_PILOT, MATCHED as GR_MATCHED, MyDataPilot
from adapters.anaf_pilot import ALIAS as RO_ALIAS, PILOT as RO_PILOT, KIND as RO_KIND, MATCHED as RO_MATCHED, AnafPilot
from adapters.caricom_mdex import ALIAS as MDEX_ALIAS, MdexPilot, verify_archive as mdex_archive
from adapters.sfec_pilot import ALIAS as CG_ALIAS, PILOT as CG_PILOT, CERTIFIED as CG_CERTIFIED, SfecPilot
from adapters.italy_io_pilot import ALIAS as IO_ALIAS, PILOT as IO_PILOT, CREATED as IO_CREATED, AppIoPilot
from adapters.myinvois_pilot import ALIAS as MY_ALIAS, PILOT as MY_PILOT, VALIDATED as MY_VALIDATED, MyInvoisPilot
from adapters.mnotify import MNotifyTestStore, STATUSES as MNOTIFY_STATUSES
from adapters.submission_status import SubmissionStatusError
from adapters.peru_sunat import cdr_observation

WEB = Path(__file__).resolve().parent / "web"
FISCAL_RECEIPT_COUNTRIES = {"al", "me"}
MILESTONE_LABELS = {"cg": {CG_CERTIFIED}, "no": {NO_PUBLISHED}, "it": {IO_CREATED}, "my": {MY_VALIDATED}, "fr": {label for _, label in DOSSIER_EVENTS}, "cz": {*ISDS_EVENTS.values(), REGISTRY_REPLY_EVENT},
                    "ua": {"Complaint submitted", "Complaint decision recorded", "Complaint cancellation recorded"},
                    "at": {"ERV delivery confirmed"},
                    **{country: {"Supplier listed on active procurement award"} for country in ("do", "uy", "zm")},
                    "fi": set(FI_OUTBOUND), "sk": {NOTICE_RECEIVED}, "si": {REPLY_DEPOSITED}, "nl": {"Case status created"},
                    **{country: {"Invoice registration acknowledged"} for country in FISCAL_RECEIPT_COUNTRIES}}
RECEIPT_LABELS = {
    "gr": {"invoice-matched": GR_MATCHED},
    "ro": {"original-matched": RO_MATCHED},
    "bo": {"pending": "Batch validation pending", "observations": "Batch validation has observations", "validated": "Batch validated"},
    "jp": {"notice-listed": "Selected application notice listed"},
    "za": {"active-award-observed": "Active award observed in South African National Treasury data"},
    "es": {"invoice-registered": "Invoice registered at FACe", "accounting-register": "Invoice entered in the accounting register",
           "obligation-recognized": "Payment obligation recognized", "invoice-paid": "Invoice reported paid",
           "invoice-rejected": "Invoice rejected", "invoice-cancelled": "Invoice cancelled"},
    "se": {"distribution-pending": "Distribution pending", "mailbox-delivered": "Delivered to mailbox operator",
           "delivery-failed": "Digital delivery failed"},
    "ci": {"sales-invoice-certified": "FNE sales invoice certification recorded"},
    "pl": {"upo-matched": "Invoice receipt matched"},
    "ie": {"submission-accepted": "Submission accepted for processing",
           "transaction-already-accepted": "Transaction previously accepted", "submission-rejected": "Submission rejected"},
    "is": {"reference-registered": "Document reference registered", "registration-rejected": "Document registration rejected"},
    "sg": {"invoice-received": "Invoice received for validation", "invoice-processing": "Invoice processing",
           "invoice-rejected": "Invoice rejected", "invoice-paid": "Invoice reported paid"},
    "mu": {"invoice-fiscalised": "Invoice fiscalised", "invoice-fiscalisation-failed": "Invoice fiscalisation failed"},
    "pa": {"invoice-use-authorized": "Invoice use authorized"},
    "pk": {"invoice-number-issued": "FBR invoice number issued"},
    "np": {"bill-report-succeeded": "Bill reporting succeeded", "bill-number-already-exists": "Bill number already exists"},
    "jo": {"invoice-submitted": "Invoice submitted to JoFotara",
           "invoice-already-submitted": "Invoice previously submitted to JoFotara"},
}
FIT_CONNECT_ADAPTERS = {"fit-connect", "fit-connect-v2"}
FIT_CONNECT_DLLS = {
    2: WEB.parent / "adapters/fit-connect/bin/Release/net10.0/GovApi.FitConnect.dll",
    3: WEB.parent / "adapters/fit-connect-v3/bin/Release/net10.0/GovApi.FitConnect.V3.dll",
}
ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/service-directory.js": ("service-directory.js", "text/javascript"),
    "/bz-manifest.js": ("bz-manifest.js", "text/javascript"),
    "/manifest-xml.js": ("manifest-xml.js", "text/javascript"),
    "/ag-degroupage.js": ("ag-degroupage.js", "text/javascript"),
}


def require(valid):
    if not valid:
        raise ValueError('Invalid manifest fields.')


def load_plugins(paths):
    plugins = {}
    for path in paths:
        try:
            profile = json.loads(path.read_text(encoding="utf-8-sig"))
            country = profile["id"]
            require(type(profile["schema"]) is int and profile["schema"] == 1)
            require(re.fullmatch(r"[a-z]{2}", country) and country not in plugins)
            require(all(isinstance(profile[key], str) and profile[key].strip()
                       for key in ("country", "platform", "summary")))
            require(type(profile["bell"]) is bool and profile["steps"] and profile["fields"])
            require("test_adapter" not in profile or
                    (country == "de" and profile["test_adapter"] in FIT_CONNECT_ADAPTERS) or
                    (country == "pl" and profile["test_adapter"] == "ksef-fa3"))
            require("status_adapter" not in profile or
                    (country in COUNTRY_ADAPTERS and profile["status_adapter"] == COUNTRY_ADAPTERS[country]))
            require(isinstance(profile["steps"], list) and isinstance(profile["fields"], dict))
            require(all(re.fullmatch(r"[a-z][a-z_]{0,39}", field) and
                       isinstance(label, str) and label.strip()
                       for field, label in profile["fields"].items()))
            for step in profile["steps"]:
                require(all(isinstance(step[key], str) and step[key].strip()
                           for key in ("title", "detail", "source", "url")))
                url = urlsplit(step["url"])
                require(url.scheme == "https" and url.hostname and not url.username)
        except (KeyError, TypeError, ValueError, OSError) as error:
            raise ValueError(f"Invalid or duplicate plugin: {path}") from error
        plugins[country] = profile
    return plugins


def demo_receipt(profile, fields):
    if not isinstance(fields, dict) or fields.keys() != profile["fields"].keys():
        raise ValueError("Fill in the demo scenario fields.")
    if any(not isinstance(value, str) or not 1 <= len(value.strip()) <= 120
           for value in fields.values()):
        raise ValueError("Each field must contain 1 to 120 characters.")
    canonical = json.dumps({key: value.strip() for key, value in fields.items()}, sort_keys=True)
    digest = hashlib.sha256(f"{profile['id']}:{canonical}".encode()).hexdigest()
    return {"mode": "demo", "country": profile["id"], "receipt": f"DEMO-{digest[:12].upper()}"}


def read_capabilities(server):
    applications = {"de": server.fit_connect, "pl": server.ksef_test, "gb": server.vat_sandbox}
    countries = []
    for country in sorted(server.plugins):
        tools = []
        entry = {"country": country, "tools": tools}
        provider = server.provider_statuses.providers.get(country)
        mdex = getattr(server.provider_statuses, "mdex", None)
        madrid = getattr(server.provider_statuses, "madrid", None)
        if provider is not None or mdex and country == mdex.country or madrid and madrid.aliases(country):
            tools.append("get_provider_status")
            if provider and provider[3].get(EXAMPLE_ALIAS) == EXAMPLE:
                entry["public_example"] = EXAMPLE_ALIAS
        if applications.get(country) is not None:
            tools.append("get_application_status")
        bell_connected = server.fit_connect_bell is not None if country == "de" else country in server.bell_exports
        if (bell_connected or country in getattr(server, "mdex_exports", {})
                or any(cc == country for cc, _ in getattr(server, "vies_archives", {}))
                or any(cc == country for cc, _ in getattr(server, "madrid_archives", {}))):
            tools.append("list_notifications")
        if country in server.vies.production:
            tools.append("get_vat_registration")
            entry["vat_test_aliases"] = ["test-valid", "test-invalid"]
        countries.append(entry)
    result = {"countries": countries}
    if (madrid := getattr(server.provider_statuses, "madrid", None)) and any(madrid.aliases(office) for office in REGIONS):
        result["regional_offices"] = [
            {"office": office, "region": REGIONS[office]["name"],
             "tools": ["get_provider_status", *(["list_notifications"] if any(
                 code == office for code, _ in getattr(server, "madrid_archives", {})) else [])]}
            for office in REGIONS if madrid.aliases(office)
        ]
    return result


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def json_response(self, status, value):
        self.respond(status, json.dumps(value, ensure_ascii=False).encode(), "application/json")

    def check_host(self):
        port = self.server.server_port
        if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            self.json_response(HTTPStatus.FORBIDDEN, {"error": "Open the local application address."})
            return False
        return True

    def do_GET(self):
        url = urlsplit(self.path)
        if re.match(r"/api/v[0-9]+(?:/|$)", url.path):
            try:
                port = self.server.server_port
                if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
                    raise Problem(403, "access_denied")
                result = self.server.read_api.read(self.server, url)
            except Problem as error:
                self.respond(error.status, json.dumps(error.document()).encode(), "application/problem+json")
            except Exception:
                failure = Problem(500, "internal_error")
                self.respond(failure.status, json.dumps(failure.document()).encode(), "application/problem+json")
            else:
                self.json_response(HTTPStatus.OK, result)
            return
        if not self.check_host():
            return
        if url.path in ASSETS:
            name, content_type = ASSETS[url.path]
            self.respond(HTTPStatus.OK, (WEB / name).read_bytes(), content_type)
        elif url.path == "/api/read-capabilities":
            self.json_response(HTTPStatus.OK, read_capabilities(self.server))
        elif url.path == "/api/regional-services":
            self.json_response(HTTPStatus.OK, regional_directory())
        elif url.path == "/api/service-directory" or url.path.startswith("/api/service-directory/"):
            try:
                directory = service_directory()
            except (KeyError, OSError, ValueError):
                self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The bundled service directory could not be read."})
                return
            if url.path == "/api/service-directory":
                self.json_response(HTTPStatus.OK, country_list(directory))
            else:
                entry = directory.get(url.path.removeprefix("/api/service-directory/").upper())
                if entry is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "Unknown jurisdiction code."})
                else:
                    self.json_response(HTTPStatus.OK, entry)
        elif url.path == "/api/plugins":
            profiles = {key: {**profile, "test_enabled": False, "ksef_test_enabled": False}
                        for key, profile in self.server.plugins.items()}
            if (adapter := self.server.fit_connect) is not None:
                profiles["de"].update(test_enabled=True, test_api_version=adapter.api_version)
            if self.server.ksef_test is not None and "pl" in profiles:
                profiles["pl"].update(ksef_test_enabled=True)
            if getattr(self.server, "no_pilot", None) is not None:
                profiles["no"]["correspondence_test_enabled"] = True
            if getattr(self.server, "ssev_pilot", None) is not None:
                profiles["bg"]["ssev_test_enabled"] = True
            if getattr(self.server, "feap_pilot", None) is not None:
                profiles["pt"]["feap_test_enabled"] = True
            if getattr(self.server, "mydata_pilot", None) is not None:
                profiles["gr"]["mydata_dev_enabled"] = True
            if getattr(self.server, "anaf_pilot", None) is not None:
                profiles["ro"]["anaf_test_enabled"] = True
            if getattr(self.server, "sfec_pilot", None) is not None:
                profiles["cg"]["sfec_test_enabled"] = True
            if getattr(self.server, "cd_pilot", None) and self.server.cd_pilot.token:
                profiles["cd"]["edef_test_enabled"] = True
            if getattr(self.server, "bj_pilot", None) and self.server.bj_pilot.token:
                profiles["bj"]["emecef_test_enabled"] = True
            if getattr(self.server, "cy_pilot", None) and self.server.cy_pilot.password:
                profiles["cy"]["cy_notify_test_enabled"] = True
            if getattr(self.server, "io_pilot", None) is not None:
                profiles["it"]["io_test_enabled"] = True
            if getattr(self.server, "nav_pilot", None) is not None:
                profiles["hu"]["nav_test_enabled"] = True
            if getattr(self.server, "sef_pilot", None) is not None:
                profiles["rs"]["sef_test_enabled"] = True
            if self.server.myinvois_pilot is not None:
                profiles["my"]["myinvois_test_enabled"] = True
            if self.server.vat_sandbox is not None:
                profiles["gb"]["vat_test_enabled"] = True
            if self.server.isds_test is not None and "cz" in profiles:
                profiles["cz"].update(isds_test_enabled=True)
            mdex = getattr(self.server.provider_statuses, "mdex", None)
            if mdex:
                profiles[mdex.country].update(status_enabled=True, mdex_test_enabled=bool(mdex.key),
                                                mdex_archive_enabled=mdex.country in self.server.mdex_exports)
            for country in self.server.provider_statuses.providers:
                profiles[country]["status_enabled"] = True
            if madrid := getattr(self.server.provider_statuses, "madrid", None):
                for country in madrid.cases:
                    if country in REGIONS:
                        profiles[country] = office_profile(country)
                    else:
                        profiles[country]["status_enabled"] = True
            if self.server.mnotify_test is not None and "md" in profiles:
                profiles["md"].update(mnotify_test_enabled=self.server.mnotify_test_send_enabled)
            for country in self.server.vies.production:
                profiles[country]["vies_issuer"] = ISSUERS[country]
            for country, alias in getattr(self.server, "madrid_archives", {}):
                profiles[country].setdefault("madrid_archives", []).append(alias)
            self.json_response(HTTPStatus.OK, list(profiles.values()))
        elif url.path == "/api/hmrc-vat-test/return" or url.path.startswith("/api/hmrc-vat-test/return/"):
            ref = url.path.removeprefix("/api/hmrc-vat-test/return").lstrip("/")
            if self.server.vat_sandbox is None:
                self.json_response(HTTPStatus.NOT_FOUND, {"error": "The HMRC sandbox pilot is disabled."})
                return
            try:
                result = self.server.vat_sandbox.status(ref or None)
            except KeyError:
                self.json_response(HTTPStatus.NOT_FOUND, {"error": "Unknown VAT pilot alias."})
            except (VatError, OSError, sqlite3.Error):
                self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Could not match the local return and HMRC sandbox response."})
            else:
                self.json_response(HTTPStatus.OK, result)
        elif url.path == "/api/vies":
            self.vies_response(parse_qs(url.query, keep_blank_values=True))
        elif url.path == "/api/provider-status":
            self.provider_status_response(parse_qs(url.query, keep_blank_values=True))
        elif url.path == "/api/ksef-test/applications":
            self.ksef_test_response()
        elif url.path.startswith("/api/ksef-test/applications/"):
            self.ksef_test_response(url.path.removeprefix("/api/ksef-test/applications/"))
        elif url.path == "/api/mnotify-test/notifications":
            self.mnotify_test_response()
        elif url.path == "/api/isds-test/state":
            self.isds_test_response()
        elif url.path in ("/api/notify-archive", "/api/bell-archive"):
            self.bell_archive_response(parse_qs(url.query, keep_blank_values=True))
        elif url.path == "/api/fit-connect/applications":
            self.fit_connect_response()
        elif url.path.startswith("/api/fit-connect/applications/"):
            self.fit_connect_response(url.path.removeprefix("/api/fit-connect/applications/"))
        elif url.path == "/api/fit-connect/notifications":
            if not self.server.fit_connect_bell:
                self.json_response(HTTPStatus.NOT_FOUND, {"error": "Germany TEST Bell is disabled."})
                return
            try:
                feed = self.server.fit_connect_bell.read()
            except FitConnectError:
                self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The Bell archive is unavailable."})
            else:
                self.json_response(HTTPStatus.OK, feed)
        elif url.path == "/api/feed":
            country = parse_qs(url.query).get("country", [""])[0]
            profile = self.server.plugins.get(country)
            if not profile or not profile["bell"]:
                self.json_response(HTTPStatus.NOT_FOUND, {"error": "Notifications are unavailable for this country."})
                return
            path = self.server.feeds.get(country)
            try:
                if country == "de" and self.server.fit_connect_bell:
                    feed = self.server.fit_connect_bell.refresh()
                elif country in getattr(self.server, "mdex_exports", {}) and country not in self.server.bell_exports:
                    feed = self.server.mdex_exports[country].read()
                elif country in self.server.bell_exports:
                    feed = self.server.bell_exports[country].read()
                else:
                    feed = read_feed(path, country) if path else None
            except (OSError, ValueError, TypeError, KeyError, OverflowError, FitConnectError, sqlite3.Error):
                self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The Bell feed is unavailable."})
                return
            self.json_response(HTTPStatus.OK, feed)
        else:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})

    def do_POST(self):
        if not self.check_host():
            return
        live = self.path == "/api/fit-connect/applications"
        ksef_test = self.path == "/api/ksef-test/applications"
        mnotify_test = self.path == "/api/mnotify-test/notifications"
        isds_test = self.path == "/api/isds-test/send"
        no_test = self.path == "/api/altinn-tt02/send"
        ssev = self.path == "/api/ssev-test/send"
        feap = self.path == "/api/feap-test/upload"
        mydata = self.path == "/api/mydata-dev/send"
        anaf = self.path == "/api/anaf-test/upload"
        mdex = re.fullmatch(r"/api/mdex-test/(dm|gd|lc)/submit", self.path)
        sfec = self.path == "/api/sfec-test/certify"
        fiscal_sale = {
            "/api/emecef-test/create": ("bj_pilot", "emecef", "create"),
            "/api/emecef-test/confirm": ("bj_pilot", "emecef", "confirm"),
            "/api/edef-test/create": ("cd_pilot", "edef", "create"),
            "/api/edef-test/confirm": ("cd_pilot", "edef", "confirm"),
        }.get(self.path)
        cy_test = self.path == "/api/cy-notify-test/send"
        io_test = self.path == "/api/io-test/send"
        myinvois = self.path == "/api/myinvois-test/submit"
        vat = self.path == "/api/hmrc-vat-test/submit"
        sef = self.path == "/api/sef-demo/submit"
        nav = self.path == "/api/nav-test/submit"
        pilot = any((live, ksef_test, mnotify_test, isds_test, myinvois, fiscal_sale, cy_test, io_test, vat, sef, no_test, sfec, nav, anaf, ssev, feap, mydata, mdex))
        if not pilot and self.path != "/api/mock":
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
            return
        origin = self.headers.get("Origin")
        if (pilot or origin) and origin != "http://" + self.headers["Host"]:
            self.json_response(HTTPStatus.FORBIDDEN, {"error": "The request came from a different origin."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json_response(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Expected JSON."})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 1 <= size <= 8192:
                raise ValueError("The request size must be 1 to 8192 bytes.")
            request = json.loads(self.rfile.read(size))
            if ssev:
                if request != {"confirm": "send-one-ssev-test-message"}:
                    raise ValueError("Confirm one synthetic SSeV TEST message.")
                if self.server.ssev_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The SSeV TEST sender is disabled."})
                    return
                try:
                    result = self.server.ssev_pilot.send_one()
                except (OSError, sqlite3.Error, BulgarianDeliveryError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the TEST recipient, certificate and local journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if feap:
                if request != {"confirm": "send-one-feap-test-invoice"}:
                    raise ValueError("Confirm the FE-AP preproduction invoice upload.")
                if self.server.feap_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The FE-AP preproduction sender is disabled."})
                    return
                try:
                    result = self.server.feap_pilot.send_one()
                except (OSError, sqlite3.Error):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the private FE-AP journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if mydata:
                if request != {"confirm": "send-one-mydata-dev-invoice"}:
                    raise ValueError("Confirm the synthetic myDATA development invoice.")
                if self.server.mydata_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The myDATA development sender is disabled."})
                    return
                try:
                    result = self.server.mydata_pilot.send_one()
                except (OSError, sqlite3.Error):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the private myDATA journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if anaf:
                if request != {"confirm": "upload-one-anaf-test-invoice"}:
                    raise ValueError("Confirm one synthetic ANAF TEST upload.")
                if self.server.anaf_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The ANAF TEST sender is disabled."})
                    return
                try:
                    result = self.server.anaf_pilot.send_one()
                except (OSError, sqlite3.Error):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the local ANAF journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if nav:
                if request != {"confirm": "submit-one-nav-test-report"}:
                    raise ValueError("Confirm one NAV TEST invoice report.")
                if self.server.nav_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The NAV TEST sender is disabled."})
                    return
                try:
                    result = self.server.nav_pilot.send_one()
                except (NavStatusError, OSError, sqlite3.Error, ValueError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check NAV TEST access and the private journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if sef:
                if request != {"confirm": "submit-one-sef-demo-invoice"}:
                    raise ValueError("Confirm the prepared DEMO invoice.")
                if self.server.sef_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The SEF DEMO pilot is disabled."})
                    return
                try:
                    result = self.server.sef_pilot.send_one()
                except (sqlite3.Error, OSError, ValueError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the original SEF journal and invoice."})
                else:
                    self.json_response(HTTPStatus.OK, result)
                return
            if vat:
                if request != {"confirm": "submit-synthetic-vat"}:
                    raise ValueError("Confirm one synthetic VAT return.")
                if self.server.vat_sandbox is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The HMRC sandbox pilot is disabled."})
                    return
                try:
                    result = self.server.vat_sandbox.send_one()
                except VatError as error:
                    self.json_response(HTTPStatus.CONFLICT, {"error": str(error)})
                except (OSError, sqlite3.Error):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the local VAT journal."})
                else:
                    self.json_response(HTTPStatus.OK, result)
                return
            if ksef_test:
                if (not isinstance(request, dict) or set(request) != {"confirm", "attempt"}
                        or request["confirm"] != "send-one-fa3" or not isinstance(request["attempt"], str)
                        or not re.fullmatch(r"[a-f0-9]{32}", request["attempt"])):
                    raise ValueError("Confirm one deliberate synthetic FA(3) TEST operation.")
                if self.server.ksef_test is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "Poland KSeF TEST is disabled."})
                    return
                try:
                    result = self.server.ksef_test.send(request["attempt"])
                except RuntimeError as error:
                    self.json_response(HTTPStatus.CONFLICT, {"error": str(error)})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if mnotify_test:
                if (not isinstance(request, dict) or set(request) != {"confirm"}
                        or request["confirm"] != "send-one-email"):
                    raise ValueError("Confirm one synthetic MNotify TEST Email operation.")
                if self.server.mnotify_test is None or not self.server.mnotify_test_send_enabled:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "MNotify TEST is not configured."})
                    return
                try:
                    result = self.server.mnotify_test.send_one("operator-test")
                except (OSError, SubmissionStatusError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The local MNotify TEST operation is unavailable."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if no_test:
                if request != {"confirm": "send-one-altinn-tt02-message"}:
                    raise ValueError("Confirm one message to the configured synthetic TT02 organization.")
                if self.server.no_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The Altinn TT02 sender is disabled."})
                    return
                try:
                    result = self.server.no_pilot.send_one()
                except (OSError, sqlite3.Error, SubmissionStatusError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check TT02 access and the local journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if mdex:
                sender = self.server.provider_statuses.mdex
                if not sender or not sender.key or sender.country != mdex[1]:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The MDEX TEST sender is disabled for this destination."})
                    return
                if request != {"confirm": "send-one-mdex-test-arrival"}:
                    raise ValueError("Confirm one synthetic MDEX voyage arrival in TEST.")
                try:
                    result = sender.send_one()
                except (OSError, sqlite3.Error):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the private MDEX journal."})
                else:
                    self.json_response(HTTPStatus.OK, result)
                return
            if sfec:
                if request != {"confirm": "certify-one-sfec-test-invoice"}:
                    raise ValueError("Confirm one synthetic SFEC sandbox sales invoice.")
                if self.server.sfec_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The SFEC sandbox sender is disabled."})
                    return
                try:
                    result = self.server.sfec_pilot.send_one()
                except (sqlite3.Error, OSError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the local SFEC journal."})
                else:
                    self.json_response(HTTPStatus.OK, result)
                return
            if fiscal_sale:
                attribute, service, action = fiscal_sale
                confirmation = f"{action}-one-{service}-test-sale"
                if request != {"confirm": confirmation}:
                    raise ValueError("Confirm the selected step for one synthetic DGI TEST sale.")
                pilot = getattr(self.server, attribute, None)
                if not pilot or not pilot.token:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The selected DGI TEST sender is disabled."})
                    return
                try:
                    result = pilot.draft() if action == "create" else pilot.confirm()
                except (SubmissionStatusError, OSError, sqlite3.Error, ValueError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the DGI TEST access, matching sale and private journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if cy_test:
                if request != {"confirm": "send-one-controlled-cy-test-email"}:
                    raise ValueError("Confirm one synthetic email to the controlled TEST mailbox.")
                if self.server.cy_pilot is None or not self.server.cy_pilot.password:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The CY Notify TEST sender is disabled."})
                    return
                try:
                    result = self.server.cy_pilot.send_one()
                except (ValueError, OSError, sqlite3.Error):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the local CY Notify journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if io_test:
                if request != {"confirm": "send-one-io-sandbox-message"}:
                    raise ValueError("Confirm one standard message to the App IO sandbox citizen.")
                if self.server.io_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "The App IO sandbox sender is disabled."})
                    return
                try:
                    result = self.server.io_pilot.send_one()
                except (OSError, sqlite3.Error, SubmissionStatusError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check sandbox sender access and the local journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if myinvois:
                if request != {"confirm": "submit-one-my-invoice"}:
                    raise ValueError("Confirm one synthetic MyInvois sandbox submission.")
                if self.server.myinvois_pilot is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "MyInvois sandbox submission is disabled."})
                    return
                try:
                    result = self.server.myinvois_pilot.send_one()
                except (OSError, sqlite3.Error):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Check the local pilot directory and journal."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if isds_test:
                if not isinstance(request, dict) or set(request) != {"confirm"} or request["confirm"] != "send-one-isds":
                    raise ValueError("Confirm one synthetic ISDS TEST operation.")
                if self.server.isds_test is None:
                    self.json_response(HTTPStatus.NOT_FOUND, {"error": "ISDS TEST send is not configured."})
                    return
                try:
                    result = self.server.isds_test.send_one(confirmed=True)
                except (OSError, ValueError, IsdsStatusError):
                    self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Could not read or reserve the local ISDS TEST operation."})
                    return
                self.json_response(HTTPStatus.OK, result)
                return
            if live:
                self.fit_connect_response(request=request)
                return
            profile = self.server.plugins[request["country"]]
            receipt = demo_receipt(profile, request.get("fields"))
        except (json.JSONDecodeError, UnicodeDecodeError, TypeError, KeyError, AttributeError):
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": "Check the country and request structure."})
            return
        except ValueError as error:
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            return
        self.json_response(HTTPStatus.OK, receipt)

    def ksef_test_response(self, alias=None):
        if self.server.ksef_test is None:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "Poland KSeF TEST is disabled."})
            return
        try:
            results = self.server.ksef_test.list()
            if alias is None:
                self.json_response(HTTPStatus.OK, results)
            elif record := next((row for row in results if row["operation"] == alias), None):
                self.json_response(HTTPStatus.OK, record)
            else:
                self.json_response(HTTPStatus.NOT_FOUND, {"error": "Unknown local KSeF TEST reference."})
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The local KSeF TEST state is unavailable."})

    def mnotify_test_response(self):
        if self.server.mnotify_test is None:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "MNotify TEST is not configured."})
            return
        try:
            self.json_response(HTTPStatus.OK, self.server.mnotify_test.status("operator-test"))
        except (OSError, ValueError, TypeError, KeyError, SubmissionStatusError):
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The local MNotify TEST operation is unavailable."})

    def isds_test_response(self):
        if self.server.isds_test is None:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "ISDS TEST send is not configured."})
            return
        try:
            self.json_response(HTTPStatus.OK, self.server.isds_test.status())
        except (OSError, ValueError, TypeError, KeyError, IsdsStatusError):
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The local ISDS TEST operation is unavailable."})

    def fit_connect_response(self, ref=None, request=None):
        adapter = self.server.fit_connect
        if adapter is None:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "FIT-Connect TEST is disabled."})
            return
        try:
            if self.command == "POST":
                if not isinstance(request, dict) or request.keys() != {"reference", "message"}:
                    raise ValueError("Expected an application reference and synthetic message.")
                result = adapter.send(request["reference"], request["message"])
            else:
                result = adapter.applications() if ref is None else adapter.status(ref)
        except ValueError as error:
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": str(error)})
        except KeyError:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "Local application reference not found."})
        except (FitConnectError, sqlite3.Error):
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "The TEST request could not be confirmed. Check the application list before sending again."
            })
        else:
            self.json_response(HTTPStatus.OK, result)

    def bell_archive_response(self, params):
        try:
            if (params.keys() - {"country", "reference", "limit", "source"} or any(len(v) != 1 for v in params.values())
                    or "source" in params and (params["source"][0] not in ("vies", "madrid") or "reference" not in params)):
                raise ValueError
            limit = int(params.get("limit", ["10"])[0])
            if not 1 <= limit <= 25:
                raise ValueError
            reference = params.get("reference", [None])[0]
            if reference is not None and not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", reference):
                raise ValueError
        except ValueError:
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": "Use a local alias and a limit from 1 to 25."})
            return
        if "source" in params:
            source = params["source"][0]
            is_vies = source == "vies"
            service = "VIES" if is_vies else "Madrid"
            archives = self.server.vies_archives if is_vies else getattr(self.server, "madrid_archives", {})
            archive = archives.get((params.get("country", [""])[0], reference))
            if archive is None:
                self.json_response(HTTPStatus.NOT_FOUND, {"error": (
                    "No VIES archive is connected for this counterparty." if is_vies
                    else "No Madrid archive is connected for this registration and office.")})
                return
            try:
                result = archive.read(limit)
            except (ValueError, KeyError, OSError, TypeError, ViesUnavailable):
                self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": f"The local {service} archive could not be verified."})
            else:
                self.json_response(HTTPStatus.OK, result)
            return
        country = params.get("country", [""])[0]
        regional = getattr(self.server, "mdex_exports", {}).get(country)
        archive = regional if regional and reference == MDEX_ALIAS else self.server.bell_exports.get(country) or regional
        if archive is None:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "This Bell archive is not connected."})
            return
        try:
            feed = archive.read()
        except (ValueError, OSError, TypeError, KeyError, OverflowError):
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The local Bell archive is unavailable."})
            return
        if feed.get("service") == "caricom-mdex":
            outcome, email = feed["items"][0]["id"].split(":")[1:]
            item = {"alias": MDEX_ALIAS, "status": outcome, "receipt_email_successful": email == "email-yes",
                    "observed_at": feed["items"][0]["received_at"], "source": "CARICOM MDEX TEST"}
            self.json_response(HTTPStatus.OK, {"country": feed["country"], "environment": "test", "service": "caricom-mdex",
                                              "notifications": [item] if reference in (None, MDEX_ALIAS) else []})
            return
        notifications = []
        if feed["country"] == "sg" and feed["items"] and feed["items"][0]["id"].startswith("gebiz:"):
            gebiz_history = {event["sequence"]: event for event in
                             (gebiz_event(item["id"].split(":")[-1]) for item in feed["items"])}
        if feed["country"] == "cm":
            decisions = {event["sequence"]: event for event in
                         (cm_event(item["id"].split(":")[-1]) for item in feed["items"])}
        if feed["country"] == "ss":
            contracts = {event["sequence"]: event for event in
                         (ss_event(item["id"].split(":")[-1]) for item in feed["items"])}
        if feed["country"] == "lr" and feed["items"] and feed["items"][0]["id"].startswith("ppcc-tender:"):
            tenders = {event["sequence"]: event for event in
                       (liberia_tender_event(item["id"].split(":")[-1]) for item in feed["items"])}
        if feed["country"] == "lr" and feed["items"] and feed["items"][0]["id"].startswith("ppcc-decision:"):
            decisions = {event["sequence"]: event for event in
                         (liberia_decision_event(item["id"].split(":")[-1]) for item in feed["items"])}
        if feed["country"] == "lr" and feed["items"] and feed["items"][0]["id"].startswith("ppcc-buyer:"):
            searches = {event["sequence"]: event for event in
                        (liberia_buyer_event(item["id"].split(":")[-1]) for item in feed["items"])}
        if feed["country"] == "lr" and feed["items"] and feed["items"][0]["id"].startswith("ppcc-buyer-awards:"):
            histories = {event["sequence"]: event for event in
                         (liberia_buyer_awards_event(item["id"].split(":")[-1]) for item in feed["items"])}
        if feed["country"] == "lr" and feed["items"] and feed["items"][0]["id"].startswith("ppcc-supplier:"):
            histories = {event["sequence"]: event for event in
                         (liberia_supplier_event(item["id"].split(":")[-1]) for item in feed["items"])}
        for item in feed["items"]:
            source, alias, value = item["id"].split(":")
            if reference is None or alias == reference:
                if source == "kipris":
                    notifications.append({"alias": alias, **korean_observation(value, feed["environment"]),
                                          "observed_at": item["received_at"]})
                elif source == "ksef-buyer":
                    notifications.append({"alias": alias, "status": KSEF_BUYER_STATE, "source": KSEF_BUYER_SOURCE,
                                          "observed_at": item["received_at"]})
                elif source == "taxcore":
                    notifications.append({"alias": alias, "status": "Signed invoice returned", "source": TAXCORE_SOURCE,
                                          "sdc_time": item["subject"].split(" · ")[2], "observed_at": item["received_at"]})
                elif source == "feap":
                    notifications.append({"alias": alias, **feap_observation(value), "observed_at": item["received_at"]})
                elif source == "sunat":
                    notifications.append({"alias": alias, **cdr_observation(value), "observed_at": item["received_at"]})
                elif source == "ssev":
                    notifications.append({"alias": alias, "status": BG_OPENED, "opened_at": item["subject"].split(" · ")[2],
                                          "observed_at": item["received_at"]})
                elif source == "teif":
                    notifications.append({"alias": alias, "status": TN_STATE, "reference_date_printed": value,
                                          "observed_at": item["received_at"]})
                elif source in ("vsdc", "secef"):
                    state = NE_RECEIPT if source == "secef" else RW_RECEIPT
                    notifications.append({"alias": alias, "status": state, "receipt_issued_local":
                                          datetime.strptime(value, "%Y%m%d%H%M%S").isoformat(), "observed_at": item["received_at"]})
                elif source == "sef":
                    _, state, stamp = item["subject"].split(" · ")
                    notifications.append({"alias": alias, "status": state, "provider_time": stamp,
                                          "observed_at": item["received_at"]})
                elif source == "receipt" and feed["country"] in ("bo", "gr", "ro"):
                    notifications.append({"alias": alias, "status": RECEIPT_LABELS[feed["country"]][value], "observed_at": item["received_at"]})
                elif source in ("notify", "receipt"):
                    notifications.append({"alias": alias, "status": value, "observed_at": item["received_at"]})
                elif source == "eis":
                    notifications.append({"alias": alias, "status": EIS_STATES[value], "observed_at": item["received_at"]})
                elif source in ("emecef", "edef"):
                    notifications.append({"alias": alias, "status": BJ_CONFIRMED, "observed_at": item["received_at"]})
                elif source == "cy-notify":
                    notifications.append({"alias": alias, "status": CY_ACCEPTED, "observed_at": item["received_at"]})
                elif source in ("vc-general", "vc-long-term"):
                    notifications.append({"alias": alias, "status": VC_INSURANCE[source[3:]], **vc_period(value),
                                          "observed_at": item["received_at"]})
                elif source == "fsa-dealer":
                    notifications.append({"alias": alias, **sc_observation(value), "observed_at": item["received_at"]})
                elif source == "cbar-licence":
                    notifications.append({"alias": alias, **az_observation(value), "observed_at": item["received_at"]})
                elif source == "rmi-report":
                    notifications.append({"alias": alias, **mh_observation(value), "observed_at": item["received_at"]})
                elif source == "spt-import":
                    notifications.append({"alias": alias, **by_receipt_time(value), "observed_at": item["received_at"]})
                elif source == "grp-taxpayer":
                    notifications.append({"alias": alias, **by_registration(value), "observed_at": item["received_at"]})
                elif source == "dgi-sfe":
                    notifications.append({"alias": alias, **bf_observation(value), "observed_at": item["received_at"]})
                elif source == "garfin-broker":
                    notifications.append({"alias": alias, **gd_observation(value), "observed_at": item["received_at"]})
                elif source == "nppa-contract":
                    notifications.append({"alias": alias, "status": SL_SIGNED, "contract_signed_on": sl_signed_on(value),
                                          "observed_at": item["received_at"]})
                elif source == f"wipo-{feed['country']}" and feed["country"] in WIPO_CASES:
                    notifications.append({"alias": alias, **wipo_observation(feed["country"], value), "observed_at": item["received_at"]})
                elif source == "armp":
                    event = cm_event(value)
                    previous = decisions.get(event["sequence"] - 1)
                    changes = cm_changes(previous, event) if previous else {}
                    notifications.append({"alias": alias, **event, "changes": changes,
                                          "observed_at": item["received_at"]})
                elif source == "ppdaa":
                    event = ss_event(value)
                    previous = contracts.get(event["sequence"] - 1)
                    changes = {field: {"old": previous[field], "new": event[field]}
                               for field in event if field not in ("sequence", "dates_match",
                                                                    "pdf_matches_list", "pdf_matches_card")
                               if previous is not None and previous[field] != event[field]}
                    notifications.append({"alias": alias, **event, "changes": changes,
                                          "observed_at": item["received_at"]})
                elif source == "gebiz":
                    event = gebiz_event(value)
                    previous = gebiz_history.get(event["sequence"] - 1)
                    if previous and "row_id" in event["results"][0]:
                        event["changes"] = gebiz_changes(previous["results"], event["results"])
                    notifications.append({"alias": alias, **event, "observed_at": item["received_at"]})
                elif source == "cnmp":
                    notifications.append({"alias": alias, **cnmp_event(value), "observed_at": item["received_at"]})
                elif source == "ejn":
                    notifications.append({"alias": alias, **ba_event(value), "observed_at": item["received_at"]})
                elif source == SEQUENCED_SOURCES.get(feed["country"]):
                    notifications.append({"alias": alias, **sequenced_event(feed["country"], value), "observed_at": item["received_at"]})
                elif source == "openpermits":
                    notifications.append({"alias": alias, **be_event(value), "observed_at": item["received_at"]})
                elif source == "intic":
                    notifications.append({"alias": alias, **mz_event(value), "observed_at": item["received_at"]})
                elif source == "dgcp":
                    notifications.append({"alias": alias, **gw_event(value), "observed_at": item["received_at"]})
                elif source == "la-gaceta":
                    notifications.append({"alias": alias, **ni_event(value), "observed_at": item["received_at"]})
                elif source == "lb-ppa":
                    notifications.append({"alias": alias, **lb_observation(value), "observed_at": item["received_at"]})
                elif source == "raonador":
                    notifications.append({"alias": alias, **ad_observation(value), "observed_at": item["received_at"]})
                elif source == "arcop-appeal":
                    notifications.append({"alias": alias, **sn_observation(value), "observed_at": item["received_at"]})
                elif source == "bctl-grant":
                    notifications.append({"alias": alias, **tl_publication(value), "observed_at": item["received_at"]})
                elif source == "esppra-intention":
                    notifications.append({"alias": alias, **sz_publication(value), "observed_at": item["received_at"]})
                elif source == "napp-reissue":
                    notifications.append({"alias": alias, **uz_observation(value), "observed_at": item["received_at"]})
                elif source == "ppcc-tender":
                    event = liberia_tender_event(value)
                    previous = tenders.get(event["sequence"] - 1)
                    changes = {field: {"old": previous[field], "new": event[field]}
                               for field in ("status", "deadline", "amendments", "documents")
                               if previous is not None and previous[field] != event[field]}
                    if previous is not None and previous["number_of_tenderers"] is not None and event["number_of_tenderers"] is not None:
                        fields = ("value", "enquiry_period", "number_of_tenderers", "tenderers")
                        if "buyer" in previous and "buyer" in event:
                            fields += LIBERIA_PROCUREMENT_FIELDS
                        if "items" in previous and "items" in event:
                            fields += tuple(field for field in LIBERIA_SCOPE_FIELDS if field != "items")
                        if "budget" in previous and "budget" in event:
                            fields += LIBERIA_BUDGET_FIELDS + ("budget_matches_value",)
                        for field in fields:
                            if previous[field] != event[field]:
                                changes[field] = {"old": previous[field], "new": event[field]}
                    for field in ("awards", "items"):
                        if previous is None or previous.get(field) is None or event.get(field) is None:
                            continue
                        before = {row["id"]: row for row in previous[field]}
                        after = {row["id"]: row for row in event[field]}
                        changed = {key: {"old": before.get(key), "new": after.get(key)}
                                   for key in sorted(before.keys() | after.keys()) if before.get(key) != after.get(key)}
                        if changed:
                            changes[field] = changed
                    notifications.append({"alias": alias, **event, "changes": changes,
                                          "observed_at": item["received_at"]})
                elif source == "ppcc-decision":
                    event = liberia_decision_event(value)
                    previous = decisions.get(event["sequence"] - 1)
                    changes = {}
                    if previous is not None:
                        changes = {field: {"old": previous[field], "new": event[field]}
                                   for field in ("value", "status", "description") if previous[field] != event[field]}
                    notifications.append({"alias": alias, **event, "changes": changes,
                                          "observed_at": item["received_at"]})
                elif source == "ppcc-buyer":
                    event = liberia_buyer_event(value)
                    previous = searches.get(event["sequence"] - 1)
                    changes = {}
                    if previous is not None:
                        before, after = previous["deadlines"], event["deadlines"]
                        changes = {
                            "added": sorted(after.keys() - before.keys()),
                            "removed": sorted(before.keys() - after.keys()),
                            "deadlines": {key: {"old": before[key], "new": after[key]}
                                          for key in sorted(before.keys() & after.keys()) if before[key] != after[key]},
                        }
                    notifications.append({"alias": alias, **event, "changes": changes,
                                          "observed_at": item["received_at"]})
                elif source in ("ppcc-supplier", "ppcc-buyer-awards"):
                    event = histories[int(value.split(".", 1)[0])]
                    previous = histories.get(event["sequence"] - 1)
                    changes = {}
                    if previous is not None:
                        def key(row):
                            return row["id"] if source == "ppcc-buyer-awards" else row["tender_id"] + "/" + row["id"]

                        before = {key(row): row for row in previous["awards"]}
                        after = {key(row): row for row in event["awards"]}
                        changes = {key: {"old": before.get(key), "new": after.get(key)}
                                   for key in sorted(before.keys() | after.keys()) if before.get(key) != after.get(key)}
                    notifications.append({"alias": alias, **event, "changes": {"awards": changes} if changes else {},
                                          "observed_at": item["received_at"]})
                elif source == "ppcc-award":
                    notifications.append({"alias": alias, "status": LIBERIA_AWARD, **liberia_observation_times(value),
                                          "observed_at": item["received_at"]})
                elif source == "fsra":
                    notifications.append({"alias": alias, **lc_observation(value), "observed_at": item["received_at"]})
                elif source == "fma-trust":
                    notifications.append({"alias": alias, **li_trust_observation(value), "observed_at": item["received_at"]})
                elif source == "kg-award":
                    notifications.append({"alias": alias, "status": KG_AWARD, **kg_award_dates(value),
                                          "observed_at": item["received_at"]})
                elif source == "cbob":
                    notifications.append({"alias": alias, **bs_observation(value), "observed_at": item["received_at"]})
                elif source == "pprc-award":
                    notifications.append({"alias": alias, "status": KOSOVO_AWARD, "award_date": value,
                                          "observed_at": item["received_at"]})
                elif source == "laoreg":
                    notifications.append({"alias": alias, "status": LAOREG_LISTED, **laoreg_dates(value),
                                          "observed_at": item["received_at"]})
                elif source == "bppa":
                    notifications.append({"alias": alias, "status": BANGLADESH_AWARD, **bppa_dates(value),
                                          "observed_at": item["received_at"]})
                elif source == "watch":
                    notifications.append({"alias": alias, "status": PUBLIC_STATES[feed["country"]][value],
                                          "observed_at": item["received_at"]})
                else:
                    notifications.append({"alias": alias, "event": item["subject"].split(" · ", 1)[1],
                                          "timestamp": item["received_at"]})
                if len(notifications) == limit:
                    break
        output = {"country": feed["country"], "environment": feed["environment"], "notifications": notifications}
        output.update(public_attribution(feed["country"], feed["environment"], feed["items"]))
        if feed["country"] == "za":
            output["source"] = {"publisher": "National Treasury (South Africa)",
                                "url": "https://data.etenders.gov.za/Home/ReleasesFiles"}
        if feed["country"] == "tn":
            output["source"] = TN_SOURCE
        if feed["country"] == "ne":
            output["source"] = NE_SOURCE
        if feed["country"] in ("ir", "ls", "np", "rw", "ne", "tn"):
            output["environment_source"] = feed["environment_source"]
        self.json_response(HTTPStatus.OK, output)

    def vies_response(self, params):
        if (set(params) not in ({"country"}, {"country", "alias"}, {"country", "alias", "watch"})
                or "watch" in params and params["watch"] != ["1"]
                or any(len(values) != 1 for values in params.values())):
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": "Choose one issuer and an optional local alias."})
            return
        country = params["country"][0]
        try:
            if "alias" in params:
                result = self.server.vies.check(country, params["alias"][0], watch="watch" in params)
            else:
                result = {"issuer": ISSUERS[country], "aliases": self.server.vies.aliases(country)}
                archives = [alias for cc, alias in self.server.vies_archives if cc == country]
                if archives:
                    result["archives"] = archives
        except KeyError:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "The issuer or VIES alias is unavailable."})
        except ViesUnavailable as error:
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": str(error)})
        else:
            self.json_response(HTTPStatus.OK, result)

    def provider_status_response(self, params):
        if (params.keys() - {"country", "reference", "watch"} or any(len(values) != 1 for values in params.values())
                or "watch" in params and (params["watch"] != ["1"] or "reference" not in params)):
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": "Use one country and an optional local alias."})
            return
        country = params.get("country", [""])[0]
        provider = self.server.provider_statuses
        try:
            result = (provider.status(country, params["reference"][0], watch="watch" in params)
                      if "reference" in params else provider.list(country))
        except KeyError:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "This provider or local alias is unavailable."})
        except ProviderStatusError as error:
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": str(error)})
        else:
            self.json_response(HTTPStatus.OK, result)

    def log_request(self, code="-", size="-"):
        if re.match(r"/api/v[0-9]+(?:/|[?]|$)", self.path):
            self.log_message("GovAPI SDK %s %s", self.command, code)
        elif self.path.startswith("/api/fit-connect/"):
            self.log_message("FIT-Connect TEST %s %s", self.command, code)
        elif self.path.startswith(("/api/vies", "/api/provider-status", "/api/notify-archive", "/api/bell-archive",
                                   "/api/ksef-test/", "/api/hmrc-vat-test/")):
            self.log_message("Provider status %s %s", self.command, code)
        else:
            super().log_request(code, size)

def read_feed(path, country):
    feed = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(feed, dict) or feed.get("country") != country or
            type(feed.get("schema")) is not int or feed["schema"] != 1 or
            feed.get("environment") != "demo" or
            not isinstance(feed.get("organization"), str) or
            not isinstance(feed.get("items"), list) or
            any(not isinstance(item, dict) or
                any(not isinstance(item.get(key), str) for key in ("id", "subject", "received_at"))
                for item in feed["items"])):
        raise ValueError(f"Invalid demo feed: {path}")
    return feed


def feap_observation(value):
    if value in PT_PROCESS:
        return {"status": PT_PROCESS[value], "source": "FE-AP processing monitor"}
    code, separator, day = value.partition("-")
    if code not in PT_MESSAGES or not separator or datetime.fromisoformat(day).date().isoformat() != day:
        raise ValueError("Invalid FE-AP message date or code.")
    return {"status": PT_MESSAGES[code], "source": QUEUE_SOURCE, "message_date": day}


class BellExport:
    """Read Bell's atomic export, binding it to the initial country, organization and environment."""

    def __init__(self, path, myinvois_pilot=None, jp_references=None, io_pilot=None, rs_references=None, sef_pilot=None, no_pilot=None, kr_references=None, bo_provider=None, sfec_pilot=None, nav_provider=None, ng_provider=None, cn_provider=None, rw_provider=None, bh_provider=None, anaf_pilot=None, ki_provider=None, gh_provider=None, mn_provider=None, bd_provider=None, pe_provider=None, cy_pilot=None, ma_provider=None, ssev_pilot=None, feap_pilot=None, mydata_pilot=None, ae_provider=None, ph_provider=None, taxcore_providers=None, la_provider=None, mo_provider=None, bj_pilot=None, cd_pilot=None, company_providers=None, to_provider=None, ne_provider=None, vc_provider=None, bt_provider=None, xk_provider=None, lr_provider=None, kg_provider=None, bs_provider=None, li_provider=None, uz_provider=None, mh_provider=None, sz_provider=None, kw_provider=None, lc_provider=None, az_provider=None, sc_provider=None, tn_provider=None, pl_provider=None, gm_provider=None, tl_provider=None, ls_provider=None, gd_provider=None, sn_provider=None, kh_provider=None, by_provider=None, ir_provider=None, us_provider=None, bf_provider=None, et_provider=None, ad_provider=None, mdex=None, qa_provider=None, wipo_providers=None, sl_provider=None, lb_provider=None, ni_provider=None, gw_provider=None, mz_provider=None, be_provider=None, hk_provider=None, jm_provider=None, sm_provider=None, ba_provider=None, sg_provider=None, bn_provider=None, dj_provider=None, ss_provider=None, cm_provider=None, lu_provider=None):
        self.path = path.resolve()
        if self.path.is_relative_to(WEB.parent):
            raise ValueError("Keep Bell exports outside the Core checkout.")
        self.scope = None
        self.mdex = mdex
        self.mdex_export = None
        self.pl_buyer_feed = None
        self.pl_provider = pl_provider
        self.pilots = {"bj": bj_pilot, "cd": cd_pilot, "cy": cy_pilot, "cg": sfec_pilot, "no": no_pilot, "it": io_pilot, "my": myinvois_pilot}
        self.pilot_binding = None
        self.case_sources = {"kr": (kr_references, korean_binding),
                             "jp": (jp_references, notice_binding),
                             "rs": (rs_references, sef_pilot.reference_binding if sef_pilot else invoice_binding)}
        self.tn_reader = tn_provider[0] if tn_provider else None
        self.case_sources["tn"] = (tn_provider[3], self.tn_reader.binding) if tn_provider else (None, None)
        self.ne_reader = ne_provider[0] if ne_provider else None
        self.case_sources["ne"] = (ne_provider[3], self.ne_reader.binding) if ne_provider else (None, None)
        self.rw_reader = rw_provider[0] if rw_provider else None
        self.case_sources["rw"] = (rw_provider[3], self.rw_reader.binding) if rw_provider else (None, None)
        self.ph_references = ph_provider[3] if ph_provider else None
        self.ssev_pilot = ssev_pilot
        self.case_sources["bg"] = ({BG_ALIAS: BG_PILOT}, ssev_pilot.reference_binding) if ssev_pilot else (None, None)
        for code in ("pg", "sb"):
            provider = (company_providers or {}).get(code)
            self.case_sources[code] = (provider[3], provider[0].binding) if provider else (None, None)
        self.case_sources["vc"] = (vc_provider[3] if vc_provider else None, insurance_binding)
        self.case_sources["to"] = (to_provider[3] if to_provider else None, ct_binding)
        for code in ("ws", "vu"):
            provider = (taxcore_providers or {}).get(code)
            self.case_sources[code] = (provider[3], provider[0].binding) if provider else (None, None)
        self.case_sources["pt"] = ({PT_ALIAS: PT_PILOT}, feap_pilot.binding) if feap_pilot else (None, None)
        self.mydata_pilot = mydata_pilot
        self.case_sources["gr"] = ({GR_ALIAS: GR_PILOT}, mydata_pilot.reference_binding) if mydata_pilot else (None, None)
        self.case_sources["ro"] = ({RO_ALIAS: RO_PILOT}, anaf_pilot.reference_binding) if anaf_pilot else (None, None)
        self.case_sources["bo"] = (bo_provider[3], bo_provider[0].binding) if bo_provider else (None, None)
        self.case_sources["pe"] = (pe_provider[3], pe_provider[0].binding) if pe_provider else (None, None)
        self.case_sources["cn"] = (cn_provider[3] if cn_provider else None, clearance_binding)
        self.case_sources["la"] = (la_provider[3] if la_provider else None, lao_registration_binding)
        self.case_sources["ae"] = (ae_provider[3] if ae_provider else None, certificate_binding)
        self.case_sources["ma"] = (ma_provider[3] if ma_provider else None, permit_binding)
        self.case_sources["bt"] = (bt_provider[3] if bt_provider else None, bhutan_acceptance_binding)
        self.case_sources["sc"] = (sc_provider[3] if sc_provider else None, fsa_dealer_binding)
        self.case_sources["az"] = (az_provider[3] if az_provider else None, cbar_binding)
        self.uz_reader = uz_provider[0] if uz_provider else None
        self.case_sources["mh"] = (mh_provider[3] if mh_provider else None, mh_binding)
        self.by_provider = by_provider[0] if by_provider else None
        self.case_sources["by"] = (by_provider[3] if by_provider else None, by_binding)
        from adapters.chicago_311 import live_binding as chicago_binding

        self.case_sources["us"] = (us_provider[3] if us_provider else None, chicago_binding)
        self.case_sources["bf"] = (bf_provider[3] if bf_provider else None, bf_binding)
        self.case_sources["et"] = (et_provider[3] if et_provider else None, et_order_binding)
        self.case_sources["gd"] = (gd_provider[3] if gd_provider else None, gd_binding)
        self.case_sources["sl"] = (sl_provider[3] if sl_provider else None, sl_contract_binding)
        configured_wipo = dict(wipo_providers or {})
        if qa_provider:
            configured_wipo["qa"] = qa_provider
        for country in WIPO_CASES:
            provider = configured_wipo.get(country)
            self.case_sources[country] = (provider[3], provider[0].binding) if provider else (None, None)
        self.ad_reader = ad_provider[0] if ad_provider else None
        self.case_sources["ss"] = (ss_provider[3] if ss_provider else None, ss_binding)
        self.case_sources["cm"] = (cm_provider[3] if cm_provider else None, cm_binding)
        self.case_sources["dj"] = (dj_provider[3] if dj_provider else None, dj_binding)
        self.case_sources["ba"] = (ba_provider[3] if ba_provider else None, ba_binding)
        self.case_sources["lu"] = (lu_provider[3] if lu_provider else None, lu_binding)
        self.sg_references = sg_provider[3] if sg_provider else None
        self.case_sources["gw"] = (gw_provider[3] if gw_provider else None, gw_binding)
        self.case_sources["mz"] = (mz_provider[3] if mz_provider else None, mz_binding)
        self.case_sources["be"] = (be_provider[3] if be_provider else None, be_binding)
        self.case_sources["bn"] = (bn_provider[3] if bn_provider else None, bn_binding)
        self.case_sources["sm"] = (sm_provider[3] if sm_provider else None, sm_binding)
        self.case_sources["jm"] = (jm_provider[3] if jm_provider else None, jm_binding)
        self.case_sources["hk"] = (hk_provider[3] if hk_provider else None, hk_binding)
        self.case_sources["ni"] = (ni_provider[3] if ni_provider else None, ni_binding)
        self.lb_reader = lb_provider[0] if lb_provider else None
        self.case_sources["lb"] = (lb_provider[3] if lb_provider else None, lb_binding)
        self.case_sources["ad"] = (ad_provider[3] if ad_provider else None, ad_binding)
        self.case_sources["sn"] = (sn_provider[3] if sn_provider else None, sn_binding)
        self.case_sources["tl"] = (tl_provider[3] if tl_provider else None, tl_binding)
        self.case_sources["sz"] = (sz_provider[3] if sz_provider else None, sz_binding)
        self.case_sources["uz"] = (uz_provider[3] if uz_provider else None, napp_binding)
        self.lr_reader = lr_provider[0] if lr_provider else None
        self.case_sources["lr"] = (lr_provider[3] if lr_provider else None, liberia_binding)
        self.bs_reader = bs_provider[0] if bs_provider else None
        self.case_sources["bs"] = (bs_provider[3] if bs_provider else None, bahamas_institution_binding)
        self.xk_reader = xk_provider[0] if xk_provider else None
        self.case_sources["lc"] = (lc_provider[3] if lc_provider else None, lc_insurer_binding)
        from adapters.lesotho_lekuka_receipt import binding as lekuka_binding
        self.ls_reader = ls_provider[0] if ls_provider else None
        self.case_sources["ls"] = (ls_provider[3] if ls_provider else None, lekuka_binding)
        self.ir_reader = ir_provider[0] if ir_provider else None
        self.case_sources["ir"] = (ir_provider[3] if ir_provider else None, ir_invoice_binding)
        self.case_sources["kh"] = (kh_provider[3] if kh_provider else None, kh_evidence_binding)
        self.case_sources["gm"] = (gm_provider[3] if gm_provider else None, gm_agent_binding)
        self.case_sources["kw"] = (kw_provider[3] if kw_provider else None, kw_company_binding)
        self.li_reader = li_provider[0] if li_provider else None
        self.case_sources["li"] = (li_provider[3] if li_provider else None, fma_trust_binding)
        self.kg_reader = kg_provider[0] if kg_provider else None
        self.case_sources["kg"] = (kg_provider[3] if kg_provider else None, kyrgyz_award_binding)
        self.case_sources["xk"] = (xk_provider[3] if xk_provider else None, kosovo_award_binding)
        self.case_sources["mo"] = (mo_provider[3] if mo_provider else None, macao_award_binding)
        self.case_sources["ki"] = (ki_provider[3] if ki_provider else None, ki_binding)
        self.case_sources["gh"] = (gh_provider[3] if gh_provider else None, award_binding)
        self.case_sources["mn"] = (mn_provider[3] if mn_provider else None, petition_binding)
        self.case_sources["ng"] = (ng_provider[3] if ng_provider else None, registration_binding)
        self.case_sources["hu"] = (nav_provider[3], nav_provider[0].reference_binding) if nav_provider else (None, None)
        self.case_sources["bd"] = (bd_provider[3] if bd_provider else None, bppa_binding)
        self.case_sources["bh"] = (bh_provider[3], bh_provider[0].reference_binding) if bh_provider else (None, None)
        self.case_binding = None
        feed = self.read()
        self.country = feed["country"]
        self.scope = (self.country, feed["organization"], feed["environment"])

    def read(self):
        feed = json.loads(self.path.read_text(encoding="utf-8-sig"))
        country, organization, environment = (feed[key] for key in ("country", "organization", "environment"))
        if feed.get("service") == "vies":
            raise ValueError("Connect VIES archives with --vies-feed.")
        is_mdex = feed.get("service") == "caricom-mdex"
        if self.mdex_export is not None and self.mdex_export != is_mdex:
            raise ValueError("The Bell export changed services.")
        self.mdex_export = is_mdex
        if is_mdex:
            return mdex_archive(self.mdex, feed, self.scope)
        # The original Polish export has only sender UPO events and no binding.
        buyer_feed = country == "pl" and "case_binding" in feed
        if country == "pl" and self.pl_buyer_feed is not None and self.pl_buyer_feed != buyer_feed:
            raise ValueError("The Polish archive changed between issuer and buyer records.")
        if buyer_feed:
            reader = getattr(self.pl_provider[0], "buyer", None) if self.pl_provider else None
            if reader is None or len(feed["items"]) != 1:
                raise ValueError("Load the matched buyer FA(3) and its single observation.")
            self.case_sources["pl"] = (self.pl_provider[3], reader.binding)
        gebiz_feed = country == "sg" and "case_binding" in feed
        if country == "sg" and self.scope is not None and gebiz_feed != ("sg" in self.case_sources):
            raise ValueError("The Singapore archive changed services.")
        if gebiz_feed:
            self.case_sources["sg"] = (self.sg_references, gebiz_binding)
        eis_feed = country == "ph" and environment == "test"
        public_feed = country == "ss" or country in PUBLIC_STATES and (country not in ("ph", "fi") or environment == "prod")
        if country == "sg":
            public_feed = gebiz_feed
        observations = country in ("ws", "vu", "bg", "bj", "cd", "cy", "md", "pe", "pt", "rs", "rw", "tn", "ne", "kr", "hu") or country in NOTIFY_HOSTS or country in RECEIPT_LABELS or public_feed or eis_feed
        if country == "np" and feed.get("environment_source") != "operator-declared":
            raise ValueError("Missing CBMS environment declaration.")
        if country == "ne" and (feed.get("environment_source") != "operator-declared" or len(feed["items"]) != 1):
            raise ValueError("The SECeF archive requires one matched device observation and a declared environment.")
        if country in ("rw", "tn") and (feed.get("environment_source") != "operator-declared" or len(feed["items"]) != 1):
            raise ValueError("Expected one operator-declared TEST receipt.")
        if country == "ls":
            allowed_envs = ("specimen", "test", "prod")
            if feed.get("environment_source") != "operator-declared" or len(feed["items"]) != 1:
                raise ValueError("A Lekuka receipt archive requires one observation and a declared environment.")
        elif country == "ir":
            allowed_envs = ("specimen", "test", "prod")
            source = feed.get("environment_source")
            if not 1 <= len(feed["items"]) <= 9 or not (source == "operator-declared" or
                                               source == "provider-endpoint" and environment == "prod"):
                raise ValueError("An Iranian invoice archive requires one observation and a matching environment.")
        elif country == "kr":
            allowed_envs = ("prod", "demo")
            if len(feed.get("items", [])) != 1:
                raise ValueError("Expected one Korean patent document observation.")
        elif country in ("pg", "sb", "kw"):
            allowed_envs = ("prod",)
            if not feed.get("items"):
                raise ValueError("Expected an observation for one company.")
        elif country == "to":
            allowed_envs = ("prod",)
            if len(feed.get("items", [])) != 1:
                raise ValueError("Expected a single CT register observation.")
        elif country == "vc":
            allowed_envs = ("prod",)
            if not feed.get("items"):
                raise ValueError("Expected an observed FSA licence period.")
        elif country == "la":
            allowed_envs = ("prod",)
            if not feed.get("items"):
                raise ValueError("Expected a public LAOREG product observation.")
        elif gebiz_feed:
            allowed_envs = ("prod",)
            attribution = public_attribution(country, environment, feed["items"])
            if not self.sg_references or not attribution or any(feed.get(k) != v for k, v in attribution.items()):
                raise ValueError("Load the original GeBIZ alias and attributed archive.")
        elif country in ("cm", "ss", "dj", "ba", "gw", "mz", "be", *SEQUENCED_SOURCES):
            allowed_envs = ("prod",)
            if (not feed.get("items") or
                    any(feed.get(k) != v for k, v in public_attribution(country, "prod", feed["items"]).items())):
                raise ValueError("Expected attributed public register observations.")
        elif country == "ni":
            allowed_envs = ("prod",)
            if (not feed.get("items") or
                    any(feed.get(k) != v for k, v in public_attribution(country, "prod").items())):
                raise ValueError("Expected attributed La Gaceta observations.")
        elif country == "lb":
            allowed_envs = ("prod",)
            if (not 1 <= len(feed.get("items", [])) <= 2 or
                    any(feed.get(k) != v for k, v in public_attribution(country, "prod").items())):
                raise ValueError("Expected the attributed PPA award and any contract signature.")
        elif country == "ad":
            allowed_envs = ("prod",)
            if not 1 <= len(feed.get("items", [])) <= 2:
                raise ValueError("Expected one observation per selected Ombudsman report edition.")
        elif country == "us":
            allowed_envs = ("prod",)
            if not 1 <= len(feed.get("items", [])) <= len(PUBLIC_STATES["us"]):
                raise ValueError("Expected a Chicago 311 observation for each distinct recorded status.")
        elif country == "sl":
            allowed_envs = ("prod",)
            if len(feed.get("items", [])) != 1 or any(feed.get(k) != v for k, v in public_attribution(country, "prod").items()):
                raise ValueError("Expected one attributed NPPA signed contract.")
        elif country in WIPO_CASES:
            allowed_envs = ("prod",)
            if len(feed.get("items", [])) != 1 or any(feed.get(k) != v for k, v in public_attribution(country, "prod").items()):
                raise ValueError("Expected one attributed WIPO case observation.")
        elif country == "et":
            allowed_envs = ("prod",)
            if not 1 <= len(feed["items"]) <= 2 or any(feed.get(k) != v for k, v in public_attribution("et", "prod").items()):
                raise ValueError("Expected one or two attributed ministry receipt-order observations.")
        elif country == "by":
            allowed_envs = BY_SPT_ENVIRONMENTS
            if len(feed.get("items", [])) != 1:
                raise ValueError("Expected one Belarus taxpayer or receipt observation.")
        elif country in ("gm", "kh", "sc", "lc", "az", "ae", "bd", "bh", "cn", "bt", "ki", "gh", "kg", "li", "ma", "mn", "mo", "ng", "lr", "xk", "bs", "uz", "sz", "mh", "tl", "sn", "gd", "bf"):
            allowed_envs = ("prod",)
            if country == "lr" and feed.get("items") and all(
                    isinstance(item, dict) and str(item.get("id")).startswith(
                        ("ppcc-tender:", "ppcc-supplier:", "ppcc-decision:", "ppcc-buyer:", "ppcc-buyer-awards:"))
                    for item in feed["items"]):
                if any(feed.get(k) != v for k, v in public_attribution(country, "prod", feed["items"]).items()):
                    raise ValueError("Expected the attributed PPCC archive.")
            elif len(feed.get("items", [])) != 1:
                raise ValueError("Expected one selected public record observation.")
            if country == "ki" and any(feed.get(k) != v for k, v in public_attribution(country, "prod").items()):
                raise ValueError("Expected an attributed Kiribati CPU award observation.")
        elif eis_feed:
            allowed_envs = ("test",)
            if self.ph_references is None or len(feed.get("items", [])) > 1:
                raise ValueError("Load the BIR certification selector for this one invoice.")
        elif country in ("bj", "cd"):
            allowed_envs = ("test",)
            if self.pilots[country] is None or len(feed.get("items", [])) != 1:
                raise ValueError("Load the original DGI TEST journal and its single matched confirmation receipt.")
        elif country == "cy":
            allowed_envs = ("test",)
            if self.pilots["cy"] is None or len(feed.get("items", [])) != 1:
                raise ValueError("Load the matching CY Notify TEST journal and its single acceptance observation.")
        elif country == "ne":
            allowed_envs = ("demo", "test", "prod")
        elif country in self.case_sources:
            allowed_envs = ("test",)
        elif country == "fi":
            allowed_envs = ("test", "prod")
        elif country in ("do", "fr", "jo", "ua", "uy", "za", "zm") or public_feed:
            allowed_envs = ("prod",)
        elif country not in ("ci", "es", "md", "pk", "pl", "se") and (observations or country in FISCAL_RECEIPT_COUNTRIES or country in ("at", "nl")):
            allowed_envs = ("test", "prod")
        else:
            allowed_envs = ("test",)
        if (not observations and country not in MILESTONE_LABELS or environment not in allowed_envs
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", organization)
                or type(feed.get("schema")) is not int or feed["schema"] != 1 or not isinstance(feed["items"], list)
                or self.scope is not None and self.scope != (country, organization, environment)):
            raise ValueError("Invalid Bell archive context.")
        if country in self.pilots:
            binding = feed.get("case_binding")
            if not isinstance(binding, str) or not re.fullmatch(r"[0-9a-f]{64}", binding):
                raise ValueError("Re-export the pilot feed from its original Bell database with --read and --output.")
            if (self.pilot_binding is not None and self.pilot_binding != binding
                    or self.pilots[country] is not None and self.pilots[country].archive_binding() != binding):
                raise ValueError("The Bell archive belongs to a different pilot record.")
            if country == "cg" and len(feed["items"]) != 1:
                raise ValueError("The SFEC archive requires its single certification event.")
            if country == "no" and len(feed["items"]) > 1:
                raise ValueError("The TT02 archive can contain only one publication.")
        if country in self.case_sources or eis_feed:
            references, make_binding = (self.ph_references, eis_binding) if eis_feed else self.case_sources[country]
            if country == "us" and references is None:
                raise ValueError("Load the live Chicago 311 reference for this archive.")
            if country == "ne" and (references is None or self.ne_reader.environment != environment):
                raise ValueError("Load the matching SECeF capture and its original environment.")
            if country in ("ws", "vu") and (references is None or len(feed["items"]) != 1):
                raise ValueError("Load the original shared V-SDC sandbox receipt mapping for this archive.")
            if country == "tn" and references is None:
                raise ValueError("Load the original private TTN invoice mapping for this archive.")
            if country == "pt" and references is None:
                raise ValueError("Load the original FE-AP preproduction journal for this archive.")
            if country == "pe" and (references is None or len(feed["items"]) > 1):
                raise ValueError("Select one authorized SUNAT summary for this archive.")
            if country == "bg" and (references is None or len(feed["items"]) > 1):
                raise ValueError("Load the SSeV TEST journal for this message.")
            if country == "gr" and (references is None or len(feed["items"]) > 1
                                    or feed["items"] and not self.mydata_pilot.archived_match()):
                raise ValueError("Load the original myDATA journal and its matched invoice.")
            if country == "ro" and (references is None or len(feed["items"]) > 1):
                raise ValueError("Load the ANAF journal for the selected TEST receipt.")
            if country == "lc" and references is None:
                raise ValueError("Load the original FSRA insurer selection for this archive.")
            if country == "ls" and references is None:
                raise ValueError("Load the original Lekuka receipt request, response and trusted signer.")
            if country == "ir" and references is None:
                raise ValueError("Load the original taxpayer invoice mapping and retained inquiry.")
            if country == "kh" and references is None:
                raise ValueError("Load the original CDC document and verification capture mapping for this archive.")
            if country == "gm" and references is None:
                raise ValueError("Load the clearing agent code and name mapped to the original alias.")
            if country == "kw" and references is None:
                raise ValueError("Load the original CBK company alias for this archive.")
            if country in ("pg", "sb") and references is None:
                raise ValueError("Load the matching company number and legal name for this archive.")
            if country == "to" and references is None:
                raise ValueError("Load the CT company selection for this archive.")
            if country == "vc" and references is None:
                raise ValueError("Load the insurer and its selected licence class for this archive.")
            if country == "la" and references is None:
                raise ValueError("Load the original LAOREG product and licence owner mapping.")
            if country == "ae" and references is None:
                raise ValueError("Load the matching ECAS certificate, organization and product type for this archive.")
            if country == "ma" and references is None:
                raise ValueError("Load the ONSSA approval alias for this register observation.")
            if country == "bt" and references is None:
                raise ValueError("Load the Ministry letter alias for the archived supplier and tender.")
            if country == "sc" and references is None:
                raise ValueError("Configure the securities dealer notice used for this archive.")
            if country == "az" and references is None:
                raise ValueError("Configure the payment licence alias for the archived Central Bank event.")
            if country == "mh" and references is None:
                raise ValueError("Configure the selected RMI entity report before loading its archive.")
            if country == "by" and references is None:
                raise ValueError("Configure the selected GRP taxpayer to open this archive.")
            if country == "bf" and references is None:
                raise ValueError("Configure the local DGI application before opening its archive.")
            if country == "et" and references is None:
                raise ValueError("Load the matching local receipt-order mapping for this archive.")
            if country == "sl" and references is None:
                raise ValueError("Configure the local NPPA contract mapping for this archive.")
            if country in WIPO_CASES and references is None:
                raise ValueError("Configure the local WIPO case alias for this archive.")
            if country == "gd" and references is None:
                raise ValueError("Configure the selected GARFIN broker notice before opening its archive.")
            if country in ("cm", "ss", "dj", "ba", "gw", "mz", "be", *SEQUENCED_SOURCES) and references is None:
                raise ValueError("Configure the original public register alias.")
            if country == "ni" and references is None:
                raise ValueError("Configure the original La Gaceta alias.")
            if country == "lb" and references is None:
                raise ValueError("Load the matching PPA purchase and lot alias.")
            if country == "ad" and references is None:
                raise ValueError("Select the original Ombudsman reports for this complaint archive.")
            if country == "sn" and references is None:
                raise ValueError("Configure the selected ARCOP decision before opening this archive.")
            if country == "tl" and references is None:
                raise ValueError("Configure the bank and BCTL announcement used for this archive.")
            if country == "sz" and references is None:
                raise ValueError("Configure the procurement notice and supplier used for this archive.")
            if country == "uz" and references is None:
                raise ValueError("Configure the licence and legal entity used for the NAPP archive.")
            if country == "lr" and references is None:
                raise ValueError("Load the original PPCC compiled award mapping.")
            if country == "li" and references is None:
                raise ValueError("Load the selected FMA trust company and change date for this archive.")
            if country == "kg" and references is None:
                raise ValueError("Load the matching archived Kyrgyz award and bid selection.")
            if country == "bs" and references is None:
                raise ValueError("Load the original Central Bank register and institution mapping.")
            if country == "xk" and references is None:
                raise ValueError("Load the matching Kosovo PPRC archive and supplier selector.")
            if country == "mo" and references is None:
                raise ValueError("Load the DSAL award alias associated with this archive.")
            if country == "ki" and references is None:
                raise ValueError("Load the Kiribati invitation and supplier selection for this archive.")
            if country == "gh" and references is None:
                raise ValueError("Load the Ghana award alias for the archived supplier and tender.")
            if country == "bd" and references is None:
                raise ValueError("Load the matching BPPA award selector.")
            if country == "bh" and references is None:
                raise ValueError("Load the matching Bahrain supplier offer selector.")
            if country == "hu" and references is None:
                raise ValueError("Load the NAV TEST alias for the archived invoice report.")
            pair = feed.get("case_binding")
            if (not isinstance(pair, list) or len(pair) != 2 or not fixed_alias(pair[0])
                    or not isinstance(pair[1], str) or not re.fullmatch(r"[0-9a-f]{64}", pair[1])
                    or self.case_binding is not None and pair != self.case_binding):
                raise ValueError("The Bell archive requires one fixed local alias and record.")
            if references is not None:
                reference = references.get(pair[0])
                if not reference or reference == EXAMPLE or (country not in ("ma", "sl") and make_binding(reference.strip()) != pair[1]):
                    raise ValueError("The Bell archive belongs to a different provider record.")
                if country == "lb":
                    try:
                        lb_history = self.lb_reader.status(reference.strip())["published_history"]
                    except SubmissionStatusError:
                        raise ValueError("The original PPA tender page is unavailable.") from None
                if country == "ad":
                    try:
                        ad_history = self.ad_reader.status(reference.strip())["published_history"]
                    except SubmissionStatusError:
                        raise ValueError("The selected original complaint reports are unavailable.") from None
                if country == "ls" and reference.strip().split("|")[:2] != ["receipt", environment]:
                    raise ValueError("The archived environment differs from the original Lekuka receipt.")
                if country == "ir":
                    mode = reference.strip().partition("|")[0]
                    if environment != ("prod" if mode == "live" else mode):
                        raise ValueError("The archive environment does not match the selected Iranian invoice.")
                    if ir_is_lifecycle(reference.strip()):
                        if source != ("provider-endpoint" if mode == "live" else "operator-declared"):
                            raise ValueError("The source does not match the selected invoice lifecycle lookup.")
                    elif len(feed["items"]) != 1:
                        raise ValueError("The processing inquiry must have one terminal outcome.")
        items = []
        seen_ids = set()
        gebiz_widths = {}
        decision_tender = None
        award_tenders = {}
        for item in feed["items"]:
            if not isinstance(item, dict):
                raise ValueError("Invalid Bell archive entry.")
            stamp = datetime.fromisoformat(item["received_at"])
            if stamp.utcoffset() is None:
                raise ValueError("Invalid observation timestamp.")
            stamp = stamp.astimezone(timezone.utc).isoformat()
            if buyer_feed:
                alias = pair[0]
                subject = f"{alias} · {KSEF_BUYER_STATE}"
                if item["id"] != f"ksef-buyer:{alias}:available" or item.get("subject") != subject:
                    raise ValueError("The observation does not identify the selected buyer invoice.")
            elif country in ("ws", "vu"):
                alias, label, provider_stamp = item["subject"].split(" · ")
                if (alias != pair[0] or item["id"] != f"taxcore:{alias}:signed" or label != "Signed invoice returned"):
                    raise ValueError("Invalid shared V-SDC sandbox observation.")
                subject = f"{alias} · {label} · {taxcore_time(provider_stamp)}"
            elif country == "pt":
                prefix, alias, value = item["id"].split(":")
                observation = feap_observation(value)
                parts = [alias, observation["status"]]
                if "message_date" in observation:
                    parts.append(observation["message_date"])
                subject = " · ".join(parts)
                if (prefix != "feap" or alias != PT_ALIAS or alias != pair[0] or subject != item.get("subject")
                        or item["id"] in seen_ids or value in PT_PROCESS and "technical" in seen_ids):
                    raise ValueError("Invalid FE-AP observation for this invoice.")
                seen_ids.add(item["id"])
                if value in PT_PROCESS:
                    seen_ids.add("technical")
            elif country == "pe":
                prefix, alias, value = item["id"].split(":")
                observation = cdr_observation(value)
                subject = f"{alias} · {observation['status']} · {observation['cdr_date']}"
                if prefix != "sunat" or alias != pair[0] or subject != item.get("subject"):
                    raise ValueError("The archive does not match the selected SUNAT summary.")
            elif eis_feed:
                prefix, alias, value = item["id"].split(":")
                if (prefix != "eis" or alias != pair[0] or value not in ("verified", "failed")
                        or item["subject"] != f"{alias} · {EIS_STATES[value]}"):
                    raise ValueError("Invalid BIR certification invoice observation.")
                subject = item["subject"]
            elif country == "kr":
                prefix, alias, value = item["id"].split(":")
                data = korean_observation(value, environment)
                if (prefix != "kipris" or alias != pair[0]
                        or references is not None and not reference.startswith(value.partition(".")[0] + ":")):
                    raise ValueError("Invalid Korean patent document archive.")
                subject = f"{alias} · {data['status']} · {data['document_date']} · {data['source']}"
                if item.get("subject") != subject:
                    raise ValueError("The KIPRISPlus document and its archive label disagree.")
            elif country in ("bj", "cd"):
                alias, prefix = (BJ_ALIAS, "emecef") if country == "bj" else (CD_ALIAS, "edef")
                subject = f"{alias} · {BJ_CONFIRMED}"
                if item.get("id") != f"{prefix}:{alias}:confirmed" or item.get("subject") != subject:
                    raise ValueError("Invalid DGI TEST confirmation observation.")
            elif country == "cy":
                subject = f"{CY_ALIAS} · {CY_ACCEPTED}"
                if item.get("id") != f"cy-notify:{CY_ALIAS}:accepted" or item.get("subject") != subject:
                    raise ValueError("Invalid CY Notify TEST gateway acceptance observation.")
            elif country == "hu":
                prefix, alias, state = item["id"].split(":")
                subject = f"{alias} · {state}"
                if (prefix != "receipt" or alias != pair[0] or state not in NAV_STATES
                        or item.get("subject") != subject or item["id"] in seen_ids):
                    raise ValueError("Invalid NAV TEST invoice observation.")
                seen_ids.add(item["id"])
            elif country == "bg":
                value = self.ssev_pilot.archived_opening()
                subject = f"{BG_ALIAS} · {BG_OPENED} · {value}"
                if (item["id"] != f"ssev:{BG_ALIAS}:opened" or pair[0] != BG_ALIAS or not valid_stamp(value)
                        or item.get("subject") != subject):
                    raise ValueError("The SSeV opening and the selected TEST journal disagree.")
            elif country == "tn":
                prefix, alias, printed = item["id"].split(":")
                subject = f"{alias} · {TN_STATE} · {tn_date(printed)}"
                if prefix != "teif" or alias != pair[0] or item.get("subject") != subject:
                    raise ValueError("The retained invoice observation is inconsistent.")
                if self.tn_reader is not None:
                    try:
                        original = self.tn_reader.status(reference.strip())
                    except SubmissionStatusError:
                        raise ValueError("The original retained invoice response is unavailable.") from None
                    if original["reference_date_printed"] != printed:
                        raise ValueError("The archive and retained reference dates differ.")
            elif country in ("rw", "ne"):
                expected_prefix, state, reader = (("vsdc", RW_RECEIPT, self.rw_reader) if country == "rw" else
                                                  ("secef", NE_RECEIPT, self.ne_reader))
                prefix, alias, value = item["id"].split(":")
                if prefix != expected_prefix or alias != pair[0] or not re.fullmatch("[0-9]{14}", value):
                    raise ValueError("Invalid VSDC receipt identity.")
                issued = datetime.strptime(value, "%Y%m%d%H%M%S").isoformat()
                subject = f"{alias} · {state} · {issued}"
                if item.get("subject") != subject:
                    raise ValueError("The VSDC archive receipt label and time disagree.")
                if reader is not None:
                    try:
                        original = reader.status(reference.strip())
                    except SubmissionStatusError:
                        raise ValueError("The selected fiscal device originals are unavailable.") from None
                    if original["receipt_issued_local"] != issued:
                        raise ValueError("The archived and original device receipt times disagree.")
            elif country == "rs":
                match = re.fullmatch(r"sef:([a-z0-9][a-z0-9_-]{0,31}):[0-9a-f]{64}", item["id"])
                if not match or match[1] != pair[0] or item["id"] in seen_ids or not isinstance(item.get("subject"), str):
                    raise ValueError("Invalid SEF invoice event.")
                alias, state, sef_time = item["subject"].split(" · ")
                if alias != pair[0] or state not in SEF_STATES:
                    raise ValueError("Invalid SEF invoice change.")
                subject = f"{alias} · {state} · {provider_time(sef_time)}"
                seen_ids.add(item["id"])
            elif country == "gb" and item["id"].startswith("vat:"):
                match = re.fullmatch(r"vat:(vat-[0-9a-f]{20}):processed", item["id"])
                if environment != "test" or not match or item.get("subject") != f"{match[1]} · {VAT_EVENT}":
                    raise ValueError("Invalid sandbox VAT processing receipt.")
                subject = item["subject"]
            elif country in NOTIFY_HOSTS or country == "md":
                match = re.fullmatch(r"notify:([a-z0-9][a-z0-9_-]{0,31}):([a-z-]+)", item["id"])
                states = {state.lower() for state in MNOTIFY_STATUSES} if country == "md" else NOTIFY_STATES
                if not match or match[2] not in states:
                    raise ValueError("Invalid Notify observation.")
                subject = f"Notify delivery · {match[1]} · {match[2]}"
            elif country == "vc":
                prefix, alias, year = item["id"].split(":")
                category, _ = insurance_selector(reference.strip())
                vc_period(year)
                subject = f"{alias} · {VC_INSURANCE[category]}"
                if prefix != f"vc-{category}" or alias != pair[0] or subject != item.get("subject") or item["id"] in seen_ids:
                    raise ValueError("The archived insurance class or period does not match the selected insurer.")
                seen_ids.add(item["id"])
            elif country == "sc":
                prefix, alias, value = item["id"].split(":")
                _, _, _, dates = fsa_dealer_selection(reference.strip())
                outcome = sc_observation(value)
                subject = f"{alias} · {outcome['status']}"
                if prefix != "fsa-dealer" or alias != pair[0] or value != dates or item.get("subject") != subject:
                    raise ValueError("The archived FSA notice or dates differ from the selected dealer surrender.")
            elif country == "az":
                prefix, alias, value = item["id"].split(":")
                event, _, _, day = cbar_selected(reference.strip())
                outcome = az_observation(value)
                subject = f"{alias} · {outcome['status']}"
                if (prefix != "cbar-licence" or alias != pair[0] or value != f"{event}.{day}"
                        or item.get("subject") != subject):
                    raise ValueError("The archived licence event or date differs from the selected Central Bank record.")
            elif country == "mh":
                prefix, alias, value = item["id"].split(":")
                observation = mh_observation(value)
                subject = f"{alias} · {observation['status']}"
                if (prefix != "rmi-report" or alias != pair[0] or subject != item.get("subject")
                        or value != mh_report_key(*mh_selector(reference.strip())[-2:]) or item["id"] in seen_ids):
                    raise ValueError("The archive differs from the selected RMI report.")
                seen_ids.add(item["id"])
            elif country == "by":
                prefix, alias, value = item["id"].split(":")
                if reference.startswith("spt-import|"):
                    from adapters.submission_status import SubmissionStatusError

                    saved = by_receipt_time(value)
                    try:
                        receipt = self.by_provider.status(reference)
                    except (SubmissionStatusError, OSError) as exc:
                        raise ValueError("The original SPT receipt is unavailable for this archive.") from exc
                    if (prefix != "spt-import" or environment != receipt["environment"]
                            or feed.get("environment_source") != "operator-declared"
                            or saved["receipt_time_local"] != receipt["receipt_time_local"]):
                        raise ValueError("The archive differs from the selected SPT receipt.")
                else:
                    saved = by_registration(value)
                    if prefix != "grp-taxpayer" or environment != "prod" or value != by_selector(reference)[-1]:
                        raise ValueError("The archive differs from the selected GRP taxpayer registration.")
                subject = f"{alias} · {saved['status']}"
                if alias != pair[0] or item.get("subject") != subject or item["id"] in seen_ids:
                    raise ValueError("The archive differs from the selected Belarus observation.")
                seen_ids.add(item["id"])
            elif country == "bf":
                prefix, alias, day = item["id"].split(":")
                saved = bf_observation(day)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "dgi-sfe" or alias != pair[0] or day != bf_selector(reference.strip())[-1]
                        or item.get("subject") != subject or item["id"] in seen_ids):
                    raise ValueError("The archive differs from the selected DGI software approval.")
                seen_ids.add(item["id"])
            elif country == "sl":
                prefix, alias, value = item["id"].split(":")
                subject = f"{alias} · {SL_SIGNED}"
                if prefix != "nppa-contract" or alias != pair[0] or sl_contract_binding(reference.strip(), value) != pair[1]:
                    raise ValueError("The archived signature date differs from the selected NPPA contract.")
            elif country in WIPO_CASES:
                prefix, alias, value = item["id"].split(":")
                saved = wipo_observation(country, value)
                subject = f"{alias} · {saved['status']}"
                if prefix != f"wipo-{country}" or alias != pair[0] or item.get("subject") != subject:
                    raise ValueError("The archived observation does not match the selected WIPO case.")
            elif country == "gd":
                prefix, alias, value = item["id"].split(":")
                saved = gd_observation(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "garfin-broker" or alias != pair[0] or item.get("subject") != subject
                        or value != ".".join(gd_selector(reference.strip())[-3:]) or item["id"] in seen_ids):
                    raise ValueError("The archive differs from the selected GARFIN notice.")
                seen_ids.add(item["id"])
            elif gebiz_feed:
                prefix, alias, value = item["id"].split(":")
                saved = gebiz_event(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "gebiz" or alias != pair[0] or saved["sequence"] in seen_ids
                        or item.get("subject") != subject):
                    raise ValueError("Invalid archived GeBIZ observation.")
                gebiz_widths[saved["sequence"]] = len(saved["results"][0])
                field, expected = gebiz_selector(reference.strip())
                for row in saved["results"]:
                    if ("row_id" in row) != (field != "tender_no") or (
                            field != "tender_no" and row[field] != expected):
                        raise ValueError("GeBIZ archive does not match the configured filter.")
                seen_ids.add(saved["sequence"])
            elif country == "dj":
                prefix, alias, value = item["id"].split(":")
                saved = cnmp_event(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "cnmp" or alias != pair[0] or saved["sequence"] in seen_ids
                        or saved["number"] != reference.strip() or item.get("subject") != subject):
                    raise ValueError("Invalid archived CNMP observation.")
                if seen_ids:
                    check_cnmp_identity(first_cnmp, saved)
                else:
                    first_cnmp = saved
                seen_ids.add(saved["sequence"])
            elif country == "ba":
                prefix, alias, value = item["id"].split(":")
                saved = ba_event(value)
                subject = f"{alias} · {saved['status']}"
                kind, identifier = ba_selector(reference.strip())
                if (prefix != "ejn" or alias != pair[0] or saved["sequence"] in seen_ids
                        or saved["record_id"] != identifier or value.split(".")[1] != kind
                        or item.get("subject") != subject):
                    raise ValueError("Invalid archived e-Nabavke observation.")
                seen_ids.add(saved["sequence"])
            elif country in SEQUENCED_SOURCES:
                prefix, alias, value = item["id"].split(":")
                saved = sequenced_event(country, value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != SEQUENCED_SOURCES[country] or alias != pair[0] or saved["sequence"] in seen_ids
                        or item.get("subject") != subject or
                        (country == "hk" and not matches_quarter(reference.strip(), saved["decision_date"], saved.get("section")))):
                    raise ValueError("Invalid archived dated observation.")
                seen_ids.add(saved["sequence"])
            elif country == "be":
                prefix, alias, value = item["id"].split(":")
                saved = be_event(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "openpermits" or alias != pair[0] or saved["sequence"] in seen_ids
                        or item.get("subject") != subject):
                    raise ValueError("Invalid archived Brussels permit observation.")
                seen_ids.add(saved["sequence"])
            elif country == "mz":
                prefix, alias, value = item["id"].split(":")
                saved = mz_event(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "intic" or alias != pair[0] or saved["sequence"] in seen_ids
                        or item.get("subject") != subject):
                    raise ValueError("Invalid archived INTIC observation.")
                seen_ids.add(saved["sequence"])
            elif country in ("gw", "ss", "cm"):
                prefix, alias, value = item["id"].split(":")
                source, parse = {"ss": ("ppdaa", ss_event), "gw": ("dgcp", gw_event),
                                 "cm": ("armp", cm_event)}[country]
                saved = parse(value)
                if country == "ss":
                    target = reference.strip()
                    number = None if "|" in target else target
                    if (saved.get("registration_number") != number
                            or target.startswith("bid|") != ("list_deadline" in saved)):
                        raise ValueError("Unexpected PPDAA observation.")
                subject = f"{alias} · {saved['status']}"
                if (prefix != source or alias != pair[0] or saved["sequence"] in seen_ids
                        or item.get("subject") != subject):
                    raise ValueError("Invalid archived procurement observation.")
                seen_ids.add(saved["sequence"])
            elif country == "ni":
                prefix, alias, value = item["id"].split(":")
                saved = ni_event(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "la-gaceta" or alias != pair[0] or saved["sequence"] in seen_ids
                        or item.get("subject") != subject):
                    raise ValueError("Invalid archived La Gaceta observation.")
                seen_ids.add(saved["sequence"])
            elif country == "lb":
                prefix, alias, value = item["id"].split(":")
                saved = lb_observation(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "lb-ppa" or alias != pair[0] or saved not in lb_history
                        or item.get("subject") != subject or item["id"] in seen_ids):
                    raise ValueError("The archived observation differs from the original PPA lot.")
                seen_ids.add(item["id"])
            elif country == "ad":
                prefix, alias, value = item["id"].split(":")
                saved = ad_observation(value)
                subject = f"{alias} · {saved['report_year']} · {saved['status']}"
                if (prefix != "raonador" or alias != pair[0] or saved not in ad_history
                        or item.get("subject") != subject or item["id"] in seen_ids):
                    raise ValueError("The archive differs from the original complaint row for this report year.")
                seen_ids.add(item["id"])
            elif country == "sn":
                prefix, alias, value = item["id"].split(":")
                saved = sn_observation(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "arcop-appeal" or alias != pair[0] or item.get("subject") != subject
                        or value != ".".join(sn_selector(reference.strip())[-2:]) or item["id"] in seen_ids):
                    raise ValueError("The archive differs from the selected ARCOP procurement appeal.")
                seen_ids.add(item["id"])
            elif country == "tl":
                prefix, alias, value = item["id"].split(":")
                saved = tl_publication(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "bctl-grant" or alias != pair[0] or item.get("subject") != subject
                        or value != tl_selector(reference.strip())[-1] or item["id"] in seen_ids):
                    raise ValueError("The archive differs from the selected BCTL licence announcement.")
                seen_ids.add(item["id"])
            elif country == "sz":
                prefix, alias, value = item["id"].split(":")
                saved = sz_publication(value)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "esppra-intention" or alias != pair[0] or subject != item.get("subject")
                        or value != sz_selector(reference.strip())[-1] or item["id"] in seen_ids):
                    raise ValueError("The archive differs from the selected procurement notice.")
                seen_ids.add(item["id"])
            elif country == "uz":
                prefix, alias, value = item["id"].split(":")
                saved = uz_observation(value)
                subject = f"{alias} · {saved['status']}"
                if prefix != "napp-reissue" or alias != pair[0] or subject != item.get("subject"):
                    raise ValueError("The NAPP archive does not match the selected licence.")
                try:
                    original = self.uz_reader.status(reference.strip())
                except (ValueError, OSError, SubmissionStatusError):
                    raise ValueError("Load the NAPP register used to observe this licence.") from None
                if (saved["status"] != original["state"] or saved["order_date"] != original["order_date"]
                        or saved["licence_issue_date"] != original["licence_issue_date"]):
                    raise ValueError("The archived dates or outcome differ from the NAPP reissue decision.")
            elif country == "lr" and reference.strip().startswith("award:"):
                prefix, alias, key = item["id"].split(":")
                saved = liberia_decision_event(key)
                subject = f"{alias} · {LIBERIA_DECISION}"
                if decision_tender is not None and decision_tender != saved["tender_id"]:
                    raise ValueError("The PPCC decision changed tender.")
                decision_tender = saved["tender_id"]
                if (prefix != "ppcc-decision" or pair[0] != alias or "award:" + saved["award_id"] != reference.strip()
                        or item.get("subject") != subject or saved["sequence"] in seen_ids):
                    raise ValueError("Invalid PPCC decision observation.")
                seen_ids.add(saved["sequence"])
            elif country == "lr" and reference.strip().startswith("buyer:"):
                prefix, alias, key = item["id"].split(":")
                saved = liberia_buyer_event(key)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "ppcc-buyer" or pair[0] != alias or saved["query"] != reference.strip()
                        or item.get("subject") != subject or saved["sequence"] in seen_ids):
                    raise ValueError("Invalid PPCC buyer observation.")
                seen_ids.add(saved["sequence"])
            elif country == "lr" and reference.strip().startswith("buyer-awards:"):
                prefix, alias, key = item["id"].split(":")
                saved = liberia_buyer_awards_event(key)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "ppcc-buyer-awards" or pair[0] != alias or "buyer-awards:" + saved["buyer_id"] != reference.strip()
                        or item.get("subject") != subject or saved["sequence"] in seen_ids):
                    raise ValueError("Invalid PPCC buyer awards observation.")
                seen_ids.add(saved["sequence"])
                for award in saved["awards"]:
                    if award_tenders.setdefault(award["id"], award["tender_id"]) != award["tender_id"]:
                        raise ValueError("The PPCC decision changed tender.")
            elif country == "lr" and reference.strip().startswith("supplier:"):
                prefix, alias, key = item["id"].split(":")
                saved = liberia_supplier_event(key)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "ppcc-supplier" or pair[0] != alias or "supplier:" + saved["supplier_id"] != reference.strip()
                        or item.get("subject") != subject or saved["sequence"] in seen_ids):
                    raise ValueError("Invalid PPCC supplier observation.")
                seen_ids.add(saved["sequence"])
            elif country == "lr" and reference.strip().isdigit():
                prefix, alias, key = item["id"].split(":")
                saved = liberia_tender_event(key)
                subject = f"{alias} · {saved['status']}"
                if (prefix != "ppcc-tender" or pair[0] != alias or saved["tender_id"] != reference.strip()
                        or item.get("subject") != subject or saved["sequence"] in seen_ids):
                    raise ValueError("Invalid PPCC tender observation.")
                seen_ids.add(saved["sequence"])
            elif country == "lr":
                prefix, alias, key = item["id"].split(":")
                subject = f"{alias} · {LIBERIA_AWARD}"
                if prefix != "ppcc-award" or pair[0] != alias or item.get("subject") != subject:
                    raise ValueError("The archive does not match the selected PPCC award.")
                times = liberia_observation_times(key)
                try:
                    original = self.lr_reader.status(reference.strip())
                except SubmissionStatusError:
                    raise ValueError("The selected PPCC original is unavailable or changed.") from None
                if any(original[name] != stamp for name, stamp in times.items()):
                    raise ValueError("The archived times differ from the selected PPCC award and publication.")
            elif country == "lc":
                prefix, alias, business = item["id"].split(":")
                observation = lc_observation(business)
                subject = f"{alias} · {observation['status']} · {observation['class_of_business']}"
                if (prefix != "fsra" or alias != pair[0] or lc_insurer_selector(reference.strip())[2] != business
                        or item.get("subject") != subject):
                    raise ValueError("The FSRA observation differs from the selected insurer or business class.")
            elif country == "li":
                prefix, alias, value = item["id"].split(":")
                selected = li_trust_observation(value)
                try:
                    original = self.li_reader.status(reference.strip())
                except (ValueError, OSError, SubmissionStatusError):
                    raise ValueError("Load the original FMA quarterly report for this archive.") from None
                subject = f"{alias} · {selected['status']}"
                if (prefix != "fma-trust" or alias != pair[0] or subject != item.get("subject")
                        or selected["status"] != original["state"] or selected["licence_change_date"] != original["licence_change_date"]
                        or selected["report_as_of"] != original["report_as_of"]):
                    raise ValueError("The observation differs from the FMA licence change in the pinned report.")
            elif country == "kg":
                prefix, alias, dates = item["id"].split(":")
                source_dates = kg_award_dates(dates)
                try:
                    original = self.kg_reader.status(reference.strip())
                except (ValueError, OSError, SubmissionStatusError):
                    raise ValueError("Load the original Kyrgyz procurement release for this archive.") from None
                if any(original[field] != day for field, day in source_dates.items()):
                    raise ValueError("The archived dates disagree with the original Kyrgyz award and compiled release.")
                subject = f"{alias} · {KG_AWARD}"
                if prefix != "kg-award" or alias != pair[0] or subject != item.get("subject"):
                    raise ValueError("The Kyrgyz award observation does not match the selected case.")
            elif country == "bs":
                prefix, alias, value = item["id"].split(":")
                data = bs_observation(value)
                subject = f"{alias} · {data['status']}"
                if prefix != "cbob" or alias != pair[0] or subject != item.get("subject"):
                    raise ValueError("The archive does not match the selected supervised institution.")
                try:
                    original = self.bs_reader.status(reference.strip())
                except SubmissionStatusError:
                    raise ValueError("The selected original Central Bank edition is unavailable.") from None
                if original["state"] != data["status"] or original["register_as_of"] != data["register_as_of"]:
                    raise ValueError("The archive differs from the original Central Bank entry.")
            elif country == "xk":
                prefix, alias, day = item["id"].split(":")
                subject = f"{alias} · {KOSOVO_AWARD}"
                if prefix != "pprc-award" or alias != pair[0] or subject != item.get("subject"):
                    raise ValueError("The archive does not match the selected Kosovo award.")
                try:
                    original = self.xk_reader.status(reference.strip())
                except SubmissionStatusError:
                    raise ValueError("The selected annual PPRC original is unavailable or has changed.") from None
                if original["award_date"] != day:
                    raise ValueError("The observed award date differs from the selected PPRC award.")
            elif country == "la":
                prefix, alias, dates = item["id"].split(":")
                laoreg_dates(dates)
                subject = f"{alias} · {LAOREG_LISTED}"
                if prefix != "laoreg" or alias != pair[0] or subject != item.get("subject") or item["id"] in seen_ids:
                    raise ValueError("The reported LAOREG dates do not match the selected registration.")
                seen_ids.add(item["id"])
            elif country == "bd":
                prefix, alias, dates = item["id"].split(":")
                bppa_dates(dates)
                subject = f"{alias} · {BANGLADESH_AWARD}"
                if prefix != "bppa" or alias != pair[0] or item["subject"] != subject:
                    raise ValueError("The BPPA award observation does not match the selected contract.")
            elif public_feed:
                match = re.fullmatch(r"watch:([a-z0-9_-]+):([a-z0-9-]+)", item["id"])
                if not match or not fixed_alias(match[1]) or match[2] not in PUBLIC_STATES[country] or country in ("ae", "cn", "bt", "ki", "gh", "ma", "mn", "mo", "ng") and match[1] != pair[0]:
                    raise ValueError("Invalid public status observation.")
                subject = f"{match[1]} · {PUBLIC_STATES[country][match[2]]}"
                if country == "ki" and (set(item) != {"id", "subject", "received_at"} or item["subject"] != subject):
                    raise ValueError("The archived CPU award does not match the selected observation.")
                if country == "ls":
                    try:
                        verified = self.ls_reader.status(reference.strip())
                    except (ValueError, InquiryReadError):
                        raise ValueError("The original Lekuka acknowledgement could not be verified.") from None
                    if (match[1] != pair[0] or item.get("subject") != subject
                            or verified["state"] != PUBLIC_STATES["ls"][match[2]]):
                        raise ValueError("The archived observation differs from the signed acknowledgement.")
                if country == "ir":
                    try:
                        confirmed = self.ir_reader.confirms_archive(reference.strip(), PUBLIC_STATES["ir"][match[2]])
                    except (ValueError, InquiryReadError):
                        raise ValueError("The selected Iranian invoice inquiry is unavailable.") from None
                    if (match[1] != pair[0] or item.get("subject") != subject or not confirmed
                            or ir_is_lifecycle(reference.strip()) != match[2].startswith("invoice-lifecycle-")
                            or item["id"] in seen_ids):
                        raise ValueError("The archived result does not match the selected Iranian invoice and environment.")
                    seen_ids.add(item["id"])
                if country == "us":
                    if match[1] != pair[0] or item.get("subject") != subject or item["id"] in seen_ids:
                        raise ValueError("The Chicago 311 observation does not match the selected request.")
                    seen_ids.add(item["id"])
                if country == "kh" and PUBLIC_STATES[country][match[2]] != kh_state(kh_selection(reference.strip())[0]):
                    raise ValueError("The archived result does not match the selected CDC certificate type.")
                if country in ("et", "gm", "kh", "pg", "sb", "kw"):
                    if match[1] != pair[0] or item.get("subject") != subject or item["id"] in seen_ids:
                        raise ValueError("The observation does not match the selected record.")
                    seen_ids.add(item["id"])
                if country == "to" and (match[1] != pair[0] or item.get("subject") != subject):
                    raise ValueError("The CT observation does not match the selected company.")
                if country == "ae" and item.get("subject") != subject:
                    raise ValueError("The selected ECAS certificate and its observation label disagree.")
                if country == "ma" and (subject != item["subject"] or permit_binding(reference.strip(), PUBLIC_STATES[country][match[2]]) != pair[1]):
                    raise ValueError("The ONSSA observation does not match the selected record and reported status.")
                if country == "bh" and (match[1] != pair[0] or subject != item["subject"]):
                    raise ValueError("The archived Bahrain item does not match the selected offer.")
            elif country in RECEIPT_LABELS:
                match = re.fullmatch(r"receipt:([a-z0-9][a-z0-9_-]{0,31}):([a-z-]+)", item["id"])
                if not match or match[2] not in RECEIPT_LABELS[country] or country in ("bo", "gr", "jp", "ro") and match[1] != pair[0]:
                    raise ValueError("Invalid receipt observation.")
                subject = f"{match[1]} · {RECEIPT_LABELS[country][match[2]]}"
                if country in ("bo", "gr", "ro") and item.get("subject") != subject:
                    raise ValueError("The receipt and its observation label disagree.")
            else:
                if not isinstance(item.get("subject"), str):
                    raise ValueError("Invalid provider milestone label.")
                alias, separator, label = item["subject"].partition(" · ")
                if (not separator or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", alias)
                        or label not in MILESTONE_LABELS[country] or country == "my" and alias != MY_ALIAS
                        or country == "cg" and alias != CG_ALIAS or country == "it" and alias != IO_ALIAS or country == "no" and alias != NO_ALIAS):
                    raise ValueError("Invalid provider milestone.")
                if country == "cg" and self.pilots[country] is not None:
                    self.pilots[country].archive_binding(timestamp=stamp)
                digest = hashlib.sha256(f"{alias}|{label}|{stamp}".encode()).hexdigest()
                if item["id"] != f"event:{alias}:{digest}":
                    raise ValueError("The provider milestone does not match its identifier.")
                subject = item["subject"]
            items.append({"id": item["id"], "subject": subject, "received_at": stamp})
        if gebiz_feed and seen_ids != set(range(min(seen_ids), max(seen_ids) + 1)):
            raise ValueError("Incomplete GeBIZ observation sequence.")
        if gebiz_feed and [gebiz_widths[i] for i in sorted(seen_ids)] != sorted(gebiz_widths.values()):
            raise ValueError("GeBIZ history lost previously tracked fields.")
        if country in ("cm", "ss", "dj", "ba", "gw", "mz", "be", *SEQUENCED_SOURCES) and seen_ids != set(range(1, len(items) + 1)):
            raise ValueError("Incomplete public register observation sequence.")
        if country == "cm":
            history = sorted((cm_event(item["id"].split(":")[-1]) for item in items),
                             key=lambda event: event["sequence"])
            for previous, current in zip(history, history[1:]):
                if not cm_changes(previous, current):
                    raise ValueError("Duplicate ARMP observation.")
        if country == "lr" and seen_ids and seen_ids != set(range(1, len(items) + 1)):
            raise ValueError("Incomplete PPCC tender sequence.")
        if country == "ni" and seen_ids != set(range(1, len(items) + 1)):
            raise ValueError("Incomplete La Gaceta observation sequence.")
        if country == "lb" and not any(item["id"].rsplit(":", 1)[-1].startswith("award.") for item in items):
            raise ValueError("The signature archive requires its matching published award.")
        items.sort(key=lambda entry: entry["received_at"], reverse=True)
        output = {"schema": 1, "country": country, "organization": organization, "environment": environment,
                  "items": items}
        if (country in self.case_sources or eis_feed) and self.case_binding is None:
            self.case_binding = pair
        if country in self.pilots and self.pilot_binding is None:
            self.pilot_binding = binding
        if country == "pl":
            self.pl_buyer_feed = buyer_feed
        output.update(public_attribution(country, environment, items))
        if country in ("ir", "ls", "np", "rw", "ne", "tn"):
            output["environment_source"] = feed["environment_source"]
        return output


def load_feeds(paths, plugins):
    feeds = {}
    for path in paths:
        # The file is configured by the operator and checked again on refresh.
        country = json.loads(path.read_text(encoding="utf-8-sig"))["country"]
        if country in feeds or not plugins.get(country, {}).get("bell"):
            raise ValueError(f"Unexpected or duplicate country in demo feed: {path}")
        read_feed(path, country)
        feeds[country] = path
    return feeds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    manifests = parser.add_mutually_exclusive_group()
    manifests.add_argument("--plugin", type=Path, action="append", default=[])
    manifests.add_argument("--all-plugins", action="store_true", help="Load all bundled country manifests.")
    parser.add_argument("--feed", type=Path, action="append", default=[])
    parser.add_argument("--bell-feed", "--notify-feed", type=Path, action="append", default=[],
                        help="Read an operator's local Bell export for a supported provider.")
    parser.add_argument("--fit-connect-state", type=Path,
                        help="Enable Germany FIT-Connect TEST with a local SQLite database outside this checkout.")
    parser.add_argument("--fit-connect-api", type=int, choices=(2, 3),
                        help="Override the Submission API version for new Germany TEST applications.")
    parser.add_argument("--fit-connect-bell", type=Path, help="Path to the local GovAPI Bell bell.py importer.")
    parser.add_argument("--fit-connect-organization", help="Local organization alias for Germany TEST notifications.")
    parser.add_argument("--ksef-test-state", type=Path,
                        help="Enable Poland KSeF TEST with a local operation directory outside this checkout.")
    parser.add_argument("--vies-binding-key", type=Path, help="Local 32-byte key for production VIES archives.")
    parser.add_argument("--vies-feed", type=Path, action="append", default=[],
                        help="Read one organization's VIES archive for a configured counterparty.")
    parser.add_argument("--madrid-feed", type=Path, action="append", default=[],
                        help="Read one organization's Madrid archive for a configured mark and office.")
    parser.add_argument("--vies-config", type=Path,
                        help="Load private counterparty VAT aliases for Commission VIES production lookups.")
    parser.add_argument("--status-config", type=Path, help="Local provider reference mappings outside this checkout.")
    parser.add_argument("--madrid-config", type=Path, help="Pinned WIPO exports and private registration aliases by designated office.")
    parser.add_argument("--mnotify-test-send", action="store_true",
                        help="Enable the human-confirmed one-shot Moldova MNotify TEST send button.")
    parser.add_argument("--altinn-tt02-dir", type=Path, help="Enable one controlled TT02 correspondence to a synthetic organization.")
    parser.add_argument("--ssev-test-dir", type=Path, help="Enable one synthetic message to the controlled Bulgarian TEST institution.")
    parser.add_argument("--feap-test-dir", type=Path, help="Submit one signed synthetic invoice to FE-AP preproduction.")
    parser.add_argument("--mydata-dev-dir", type=Path, help="Send one fixed synthetic invoice through a controlled Greek development ERP account.")
    parser.add_argument("--anaf-test-dir", type=Path, help="Enable a single prepared UBL invoice upload to ANAF TEST.")
    parser.add_argument("--mdex-test-dir", type=Path, help="Open one operator-controlled CARICOM maritime arrival TEST journal.")
    parser.add_argument("--sfec-sandbox-dir", type=Path, help="Enable one synthetic SFEC ERP sales invoice with an external journal.")
    parser.add_argument("--io-sandbox-dir", type=Path, help="Enable one standard message to the App IO sandbox citizen.")
    parser.add_argument("--edef-test-dir", type=Path, help="Open a private journal for one DRC e-DEF TEST sale.")
    parser.add_argument("--emecef-test-dir", type=Path, help="Open a private journal for one synthetic Benin e-MECeF TEST sale.")
    parser.add_argument("--cy-notify-test-dir", type=Path, help="Open a private journal for one controlled CY Notify TEST email.")
    parser.add_argument("--nav-test-dir", type=Path, help="Enable one synthetic CREATE report from a private NAV TEST directory.")
    parser.add_argument("--sef-demo-dir", type=Path, help="Submit one prepared UBL invoice from a local SEF DEMO directory.")
    parser.add_argument("--myinvois-test-dir", type=Path, help="Enable one synthetic MyInvois sandbox invoice from an external directory.")
    parser.add_argument("--hmrc-vat-test-dir", type=Path, help="Enable one UK sandbox VAT return using a private journal.")
    parser.add_argument("--isds-test-state", type=Path,
                        help="Enable the human-confirmed one-shot Czech ISDS TEST pilot in an external operation directory.")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        plugins = load_plugins(sorted((WEB.parent / "plugins").glob("*.json")) if args.all_plugins else args.plugin)
        vies = Vies(args.vies_config, plugins, args.vies_binding_key)
        vies_archives = {}
        vies_organization = None
        for path in args.vies_feed:
            archive = ViesArchive(path, vies)
            country, alias, organization = archive.scope
            if (country, alias) in vies_archives or vies_organization not in (None, organization):
                raise ValueError("Select one VIES export per counterparty belonging to the same organization.")
            vies_archives[country, alias] = archive
            vies_organization = organization
        provider_statuses = ProviderStatuses(args.status_config, plugins)
        if args.madrid_config:
            provider_statuses.madrid = MadridDesignations(args.madrid_config, plugins)
        madrid_archives = {}
        madrid_organization = None
        for path in args.madrid_feed:
            if not getattr(provider_statuses, "madrid", None):
                raise ValueError("Configure local Madrid registrations before loading Madrid archives.")
            archive = MadridArchive(path, provider_statuses.madrid)
            country, alias, organization = archive.scope
            if (country, alias) in madrid_archives or madrid_organization not in (None, organization):
                raise ValueError("Select one Madrid export per mark and office belonging to the same organization.")
            madrid_archives[country, alias] = archive
            madrid_organization = organization
        feeds = load_feeds(args.feed, plugins)
        fit_connect = None
        fit_connect_bell = None
        ksef_test = None
        isds_test = None
        if args.fit_connect_state:
            plugin_adapter = plugins.get("de", {}).get("test_adapter")
            if plugin_adapter not in FIT_CONNECT_ADAPTERS:
                raise ValueError("Load the Germany FIT-Connect manifest before enabling TEST.")
            api_version = args.fit_connect_api or (2 if plugin_adapter == "fit-connect-v2" else 3)
            fit_connect = TestAdapter(FIT_CONNECT_DLLS, args.fit_connect_state, api_version)
        if args.fit_connect_bell or args.fit_connect_organization is not None:
            if (not fit_connect or not plugins["de"]["bell"] or not args.fit_connect_bell
                    or not args.fit_connect_organization or "de" in feeds):
                raise ValueError("Configure Germany TEST, the Bell importer and one organization alias together.")
            fit_connect_bell = FitConnectBell(fit_connect, args.fit_connect_bell, args.fit_connect_organization)
        if args.ksef_test_state:
            if plugins.get("pl", {}).get("test_adapter") != "ksef-fa3":
                raise ValueError("Load the Poland KSeF manifest before enabling TEST.")
            ksef_test = KsefTestStore(args.ksef_test_state, WEB.parent)
        cd_pilot = None
        if args.edef_test_dir:
            if plugins.get("cd", {}).get("status_adapter") != COUNTRY_ADAPTERS["cd"]:
                raise ValueError("Load the Democratic Republic of the Congo manifest before enabling e-DEF TEST.")
            cd_pilot = EdefTest(args.edef_test_dir, os.environ.get("GOVAPI_CD_TEST_NIF", ""),
                                os.environ.get("GOVAPI_CD_TEST_NIM", ""), os.environ.get("GOVAPI_CD_TEST_ISF", ""),
                                os.environ.get("GOVAPI_CD_TEST_TOKEN", ""))
            provider_statuses.providers["cd"] = (cd_pilot, (SubmissionStatusError, sqlite3.Error), CD_KIND, {CD_ALIAS: CD_PILOT})
        bj_pilot = None
        if args.emecef_test_dir:
            if plugins.get("bj", {}).get("status_adapter") != COUNTRY_ADAPTERS["bj"]:
                raise ValueError("Load the Benin manifest before enabling e-MECeF TEST.")
            bj_pilot = EmecefTest(args.emecef_test_dir, os.environ.get("GOVAPI_BJ_TEST_IFU", ""),
                                  os.environ.get("GOVAPI_BJ_TEST_NIM", ""), os.environ.get("GOVAPI_BJ_TEST_TOKEN", ""))
            provider_statuses.providers["bj"] = (bj_pilot, (SubmissionStatusError, sqlite3.Error), BJ_KIND, {BJ_ALIAS: BJ_PILOT})
        cy_pilot = None
        if args.cy_notify_test_dir:
            if plugins.get("cy", {}).get("status_adapter") != COUNTRY_ADAPTERS["cy"]:
                raise ValueError("Load the Cyprus manifest for CY Notify TEST.")
            cy_pilot = CyprusNotifyPilot(args.cy_notify_test_dir, os.environ.get("GOVAPI_CY_TEST_ACCOUNT", ""),
                                         os.environ.get("GOVAPI_CY_TEST_PASSWORD", ""), os.environ.get("GOVAPI_CY_TEST_RECIPIENT", ""))
            provider_statuses.providers["cy"] = (cy_pilot, (ValueError, sqlite3.Error), CY_KIND, {CY_ALIAS: CY_PILOT})
        nav_pilot = None
        if args.nav_test_dir:
            if plugins.get("hu", {}).get("status_adapter") != COUNTRY_ADAPTERS["hu"]:
                raise ValueError("Load the Hungary plugin to enable a NAV TEST sender.")
            previous = provider_statuses.providers.get("hu")
            references = dict(previous[3]) if previous else {}
            if NAV_ALIAS in references or NAV_PILOT in references.values():
                raise ValueError("The NAV TEST pilot alias and internal reference are reserved.")
            client, _, kind = bind_provider("hu", references)
            nav_pilot = NavPilot(client, args.nav_test_dir, os.environ.get("GOVAPI_HU_TEST_BUYER", ""),
                                 os.environ.get("GOVAPI_HU_EXCHANGE_KEY", ""))
            references[NAV_ALIAS] = NAV_PILOT
            provider_statuses.providers["hu"] = (nav_pilot, (NavStatusError, sqlite3.Error), kind, references)
        sef_pilot = None
        if args.sef_demo_dir:
            if plugins.get("rs", {}).get("status_adapter") != COUNTRY_ADAPTERS["rs"]:
                raise ValueError("Load the Serbia manifest to enable the SEF pilot.")
            existing = provider_statuses.providers.get("rs")
            references = dict(existing[3]) if existing else {}
            if SEF_ALIAS in references or any(ref.strip() == SEF_PILOT for ref in references.values()):
                raise ValueError("The SEF invoice pilot alias is reserved.")
            sef_pilot = SefPilot(os.environ.get("GOVAPI_RS_DEMO_KEY", ""), args.sef_demo_dir,
                                 os.environ.get("GOVAPI_RS_ISSUER_PIB", ""), os.environ.get("GOVAPI_RS_RECIPIENT_PIB", ""),
                                 os.environ.get("GOVAPI_RS_CHANGE_DATE"))
            references[SEF_ALIAS] = SEF_PILOT
            provider_statuses.providers["rs"] = (sef_pilot, (SubmissionStatusError, sqlite3.Error), "SEF sales invoice", references)
        no_pilot = None
        if args.altinn_tt02_dir:
            if plugins.get("no", {}).get("status_adapter") != "dialogporten-test":
                raise ValueError("Load the Norway manifest before enabling TT02 correspondence.")
            existing = provider_statuses.providers.get("no")
            references = dict(existing[3]) if existing else {}
            if NO_ALIAS in references or any(value.strip() == NO_PILOT for value in references.values()):
                raise ValueError("The Norwegian pilot alias and internal reference are reserved.")
            settings = [os.environ.get("GOVAPI_NO_TT02_" + key, "").strip() for key in
                        ("TOKEN", "RESOURCE", "OWNER", "TENOR_RECIPIENT")]
            no_pilot = CorrespondencePilot(args.altinn_tt02_dir, *settings, existing_reader=existing[0] if existing else None)
            errors = (SubmissionStatusError, sqlite3.Error, existing[1]) if existing else (SubmissionStatusError, sqlite3.Error)
            references[NO_ALIAS] = NO_PILOT
            provider_statuses.providers["no"] = (no_pilot, errors, "dialog", references)
        ssev_pilot = None
        if args.ssev_test_dir:
            if plugins.get("bg", {}).get("status_adapter") != "edelivery-test":
                raise ValueError("Load the Bulgarian TEST manifest before enabling its sender.")
            existing = provider_statuses.providers.get("bg")
            references = dict(existing[3]) if existing else {}
            if BG_ALIAS in references or any(v.strip() == BG_PILOT for v in references.values()):
                raise ValueError("The SSeV pilot alias and internal reference are reserved.")
            ssev_pilot = SsevPilot(os.environ.get("GOVAPI_BG_CERT_THUMBPRINT", ""), args.ssev_test_dir,
                                   os.environ.get("GOVAPI_BG_TEST_RECIPIENT_BULSTAT", ""),
                                   os.environ.get("GOVAPI_BG_TEST_RECIPIENT_SUBJECT", ""))
            references[BG_ALIAS] = BG_PILOT
            provider_statuses.providers["bg"] = (ssev_pilot, (BulgarianDeliveryError, sqlite3.Error), "outbound delivery", references)
        feap_pilot = None
        if args.feap_test_dir:
            if plugins.get("pt", {}).get("status_adapter") != "feap-preprod-invoice":
                raise ValueError("Load the Portugal manifest before enabling the FE-AP sender.")
            existing = provider_statuses.providers.get("pt")
            references = dict(existing[3]) if existing else {}
            if PT_ALIAS in references or any(v.strip() == PT_PILOT for v in references.values()):
                raise ValueError("The FE-AP pilot alias and internal reference are reserved.")
            feap_pilot = FeapPilot(os.environ.get("GOVAPI_PT_PPR_TOKEN", ""), args.feap_test_dir,
                                   os.environ.get("GOVAPI_PT_SUPPLIER_VAT", ""), os.environ.get("GOVAPI_PT_BUYER_VAT", ""))
            references[PT_ALIAS] = PT_PILOT
            provider_statuses.providers["pt"] = (feap_pilot, (SubmissionStatusError, sqlite3.Error), "FE-AP invoice", references)
        mydata_pilot = None
        if args.mydata_dev_dir:
            if plugins.get("gr", {}).get("status_adapter") != "mydata-dev-transmitted-invoice":
                raise ValueError("Load the Greek ERP manifest before enabling its development sender.")
            existing = provider_statuses.providers.get("gr")
            references = dict(existing[3]) if existing else {}
            if GR_ALIAS in references or any(v.strip() == GR_PILOT for v in references.values()):
                raise ValueError("The myDATA pilot alias and internal reference are reserved.")
            mydata_pilot = MyDataPilot(os.environ.get("GOVAPI_GR_DEV_USER", ""), os.environ.get("GOVAPI_GR_DEV_SUBSCRIPTION_KEY", ""),
                                       args.mydata_dev_dir, os.environ.get("GOVAPI_GR_DEV_SELLER_VAT", ""),
                                       os.environ.get("GOVAPI_GR_DEV_BUYER_VAT", ""), os.environ.get("GOVAPI_GR_DEV_ISSUE_DATE", ""))
            references[GR_ALIAS] = GR_PILOT
            provider_statuses.providers["gr"] = (mydata_pilot, (SubmissionStatusError, sqlite3.Error), "transmitted invoice registration", references)
        anaf_pilot = None
        if args.anaf_test_dir:
            if plugins.get("ro", {}).get("status_adapter") != "anaf-invoice-test":
                raise ValueError("Load the Romanian status manifest before enabling its TEST sender.")
            existing = provider_statuses.providers.get("ro")
            references = dict(existing[3]) if existing else {}
            if RO_ALIAS in references or any(v.strip() == RO_PILOT for v in references.values()):
                raise ValueError("The Romanian pilot alias and internal reference are reserved.")
            anaf_pilot = AnafPilot(os.environ.get("GOVAPI_RO_STATUS_TOKEN", ""), args.anaf_test_dir,
                                   os.environ.get("GOVAPI_RO_TEST_SELLER", ""), os.environ.get("GOVAPI_RO_TEST_BUYER", ""))
            references[RO_ALIAS] = RO_PILOT
            provider_statuses.providers["ro"] = (anaf_pilot, (SubmissionStatusError, sqlite3.Error), "invoice processing", references)
        if args.mdex_test_dir:
            provider_statuses.attach_mdex(MdexPilot(args.mdex_test_dir, os.environ.get("GOVAPI_MDEX_TEST_KEY", "").strip()), plugins)
        sfec_pilot = None
        if args.sfec_sandbox_dir:
            if plugins.get("cg", {}).get("status_adapter") != "sfec-sandbox":
                raise ValueError("Load the Republic of the Congo manifest before enabling the SFEC sender.")
            existing = provider_statuses.providers.get("cg")
            references = dict(existing[3]) if existing else {}
            if CG_ALIAS in references or any(value.strip() == CG_PILOT for value in references.values()):
                raise ValueError("The SFEC pilot alias and internal reference are reserved.")
            settings = [os.environ.get("GOVAPI_CG_" + name, "").strip()
                        for name in ("SANDBOX_KEY", "SANDBOX_NIU", "TEST_INVOICE_NUMBER")]
            sfec_pilot = SfecPilot(args.sfec_sandbox_dir, *settings, existing_reader=existing[0] if existing else None)
            references[CG_ALIAS] = CG_PILOT
            provider_statuses.providers["cg"] = (sfec_pilot, (SubmissionStatusError, sqlite3.Error), "fiscal certification", references)
        io_pilot = None
        if args.io_sandbox_dir:
            if plugins.get("it", {}).get("status_adapter") != "app-io-message":
                raise ValueError("Load the Italy manifest before enabling its sandbox sender.")
            key = os.environ.get("GOVAPI_IT_SANDBOX_KEY", "").strip()
            service = os.environ.get("GOVAPI_IT_SANDBOX_SERVICE", "").strip()
            existing = provider_statuses.providers.get("it")
            references = dict(existing[3]) if existing else {}
            if IO_ALIAS in references or any(value.strip() == IO_PILOT for value in references.values()):
                raise ValueError("The Italian pilot alias and internal reference are reserved.")
            recipient = os.environ.get("GOVAPI_IT_TEST_RECIPIENT", "")
            io_pilot = AppIoPilot(key, service, args.io_sandbox_dir, recipient, existing[0] if existing else None)
            references[IO_ALIAS] = IO_PILOT
            provider_statuses.providers["it"] = (io_pilot, (SubmissionStatusError, sqlite3.Error), "message sending", references)
        myinvois_pilot = None
        vat_sandbox = None
        if args.hmrc_vat_test_dir:
            if "gb" not in plugins:
                raise ValueError("Load the United Kingdom plugin before enabling the HMRC sandbox pilot.")
            vat_sandbox = VatSandbox(args.hmrc_vat_test_dir)
        if args.myinvois_test_dir:
            token = os.environ.get("GOVAPI_MY_STATUS_TOKEN", "").strip()
            if plugins.get("my", {}).get("status_adapter") != "myinvois-sandbox" or not token:
                raise ValueError("Load the Malaysia manifest and set GOVAPI_MY_STATUS_TOKEN for the sandbox taxpayer.")
            myinvois_pilot = MyInvoisPilot(token, args.myinvois_test_dir)
            existing = provider_statuses.providers.get("my")
            references = dict(existing[3]) if existing else {}
            if MY_ALIAS in references or any(value.strip() == MY_PILOT for value in references.values()):
                raise ValueError("The Malaysia pilot alias and internal reference are reserved.")
            references[MY_ALIAS] = MY_PILOT
            provider_statuses.providers["my"] = (myinvois_pilot, SubmissionStatusError, "e-invoice batch", references)
        if madrid := provider_statuses.madrid:
            for country in madrid.cases:
                refs = provider_statuses.list(country)["references"]
                if len(refs) != len(set(refs)):
                    raise ValueError("Choose different local aliases for national and Madrid records in the same country.")
        bell_exports = {}
        mdex_exports = {}
        for path in args.bell_feed:
            jp_provider = provider_statuses.providers.get("jp")
            kr_provider = provider_statuses.providers.get("kr")
            rs_provider = provider_statuses.providers.get("rs")
            archive = BellExport(path, myinvois_pilot, mdex=provider_statuses.mdex, sl_provider=provider_statuses.providers.get("sl"), wipo_providers=provider_statuses.providers, us_provider=provider_statuses.providers.get("us"), pl_provider=provider_statuses.providers.get("pl"), gm_provider=provider_statuses.providers.get("gm"), ir_provider=provider_statuses.providers.get("ir"), ls_provider=provider_statuses.providers.get("ls"), kh_provider=provider_statuses.providers.get("kh"), jp_references=jp_provider[3] if jp_provider else None,
                                 io_pilot=io_pilot, sfec_pilot=sfec_pilot, rs_references=rs_provider[3] if rs_provider else None, sef_pilot=sef_pilot, no_pilot=no_pilot,
                                 kr_references=kr_provider[3] if kr_provider else None, bo_provider=provider_statuses.providers.get("bo"),
                                 nav_provider=provider_statuses.providers.get("hu"), ng_provider=provider_statuses.providers.get("ng"),
                                 cn_provider=provider_statuses.providers.get("cn"), rw_provider=provider_statuses.providers.get("rw"), tn_provider=provider_statuses.providers.get("tn"),
                                 bh_provider=provider_statuses.providers.get("bh"), anaf_pilot=anaf_pilot, ssev_pilot=ssev_pilot, feap_pilot=feap_pilot, mydata_pilot=mydata_pilot,
                                 bt_provider=provider_statuses.providers.get("bt"), mo_provider=provider_statuses.providers.get("mo"), ki_provider=provider_statuses.providers.get("ki"), gh_provider=provider_statuses.providers.get("gh"), mn_provider=provider_statuses.providers.get("mn"),
                                 bd_provider=provider_statuses.providers.get("bd"), pe_provider=provider_statuses.providers.get("pe"), cy_pilot=cy_pilot, ma_provider=provider_statuses.providers.get("ma"),
                                 la_provider=provider_statuses.providers.get("la"), ae_provider=provider_statuses.providers.get("ae"), ph_provider=provider_statuses.providers.get("ph"),
                                 by_provider=provider_statuses.providers.get("by"), bf_provider=provider_statuses.providers.get("bf"), et_provider=provider_statuses.providers.get("et"), gd_provider=provider_statuses.providers.get("gd"), ad_provider=provider_statuses.providers.get("ad"), hk_provider=provider_statuses.providers.get("hk"), jm_provider=provider_statuses.providers.get("jm"), cm_provider=provider_statuses.providers.get("cm"), ss_provider=provider_statuses.providers.get("ss"), dj_provider=provider_statuses.providers.get("dj"), bn_provider=provider_statuses.providers.get("bn"), sg_provider=provider_statuses.providers.get("sg"), ba_provider=provider_statuses.providers.get("ba"), lu_provider=provider_statuses.providers.get("lu"), sm_provider=provider_statuses.providers.get("sm"), be_provider=provider_statuses.providers.get("be"), mz_provider=provider_statuses.providers.get("mz"), gw_provider=provider_statuses.providers.get("gw"), ni_provider=provider_statuses.providers.get("ni"), lb_provider=provider_statuses.providers.get("lb"), sn_provider=provider_statuses.providers.get("sn"), tl_provider=provider_statuses.providers.get("tl"), sc_provider=provider_statuses.providers.get("sc"), lc_provider=provider_statuses.providers.get("lc"), az_provider=provider_statuses.providers.get("az"), mh_provider=provider_statuses.providers.get("mh"), sz_provider=provider_statuses.providers.get("sz"), kw_provider=provider_statuses.providers.get("kw"), uz_provider=provider_statuses.providers.get("uz"), li_provider=provider_statuses.providers.get("li"),
                                 lr_provider=provider_statuses.providers.get("lr"), kg_provider=provider_statuses.providers.get("kg"), bs_provider=provider_statuses.providers.get("bs"), xk_provider=provider_statuses.providers.get("xk"), to_provider=provider_statuses.providers.get("to"), vc_provider=provider_statuses.providers.get("vc"),
                                 company_providers={code: provider_statuses.providers.get(code) for code in ("pg", "sb")},
                                 bj_pilot=bj_pilot, ne_provider=provider_statuses.providers.get("ne"), cd_pilot=cd_pilot, taxcore_providers={code: provider_statuses.providers.get(code) for code in ("ws", "vu")})
            country = archive.country
            target = mdex_exports if archive.mdex_export else bell_exports
            if country in feeds or country in target or not plugins.get(country, {}).get("bell"):
                raise ValueError("Load one Bell-enabled country manifest and one export per service.")
            target[country] = archive
        if args.isds_test_state:
            if plugins.get("cz", {}).get("status_adapter") != "isds-test-status":
                raise ValueError("Load the Czechia ISDS TEST manifest before enabling the pilot.")
            keys = ("GOVAPI_CZ_STATUS_USERNAME", "GOVAPI_CZ_STATUS_PASSWORD", "GOVAPI_CZ_TEST_RECIPIENT")
            if not all(os.environ.get(k, "").strip() for k in keys):
                raise ValueError("Configure the Czech ISDS TEST credentials and fixed recipient.")
            isds_test = IsdsTestSender(os.environ["GOVAPI_CZ_STATUS_USERNAME"], os.environ["GOVAPI_CZ_STATUS_PASSWORD"],
                                       args.isds_test_state, os.environ["GOVAPI_CZ_TEST_RECIPIENT"])
            existing = provider_statuses.providers.get("cz")
            references = dict(existing[3]) if existing else {}
            if PILOT_ALIAS in references and references[PILOT_ALIAS] != PILOT_REFERENCE:
                raise ValueError("The my-test-message alias is reserved when the ISDS TEST sender is enabled.")
            references[PILOT_ALIAS] = PILOT_REFERENCE
            provider_statuses.providers["cz"] = (isds_test.reader, IsdsStatusError, "delivery", references)
        mnotify = provider_statuses.providers["md"][0] if "md" in provider_statuses.providers else None
        if args.mnotify_test_send:
            keys = ("GOVAPI_MD_TEST_DIR", "GOVAPI_MD_TEST_MAILBOX", "GOVAPI_MD_TEST_CERT", "GOVAPI_MD_TEST_KEY")
            if plugins.get("md", {}).get("status_adapter") != "mnotify-test" or not all(os.environ.get(k) for k in keys):
                raise ValueError("Load the Moldova manifest and configure its TEST directory, mailbox, certificate and key.")
            mnotify = MNotifyTestStore(*(os.environ[k] for k in keys))
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except (OSError, TypeError, ValueError, KeyError, sqlite3.Error, FitConnectError, NavStatusError, ViesUnavailable) as error:
        parser.error(str(error))
    with server:
        server.read_api = ReadAPI()
        server.plugins = plugins
        server.feeds = feeds
        server.bell_exports = bell_exports
        server.mdex_exports = mdex_exports
        server.fit_connect = fit_connect
        server.fit_connect_bell = fit_connect_bell
        server.ksef_test = ksef_test
        server.no_pilot = no_pilot
        server.ssev_pilot = ssev_pilot
        server.feap_pilot = feap_pilot
        server.mydata_pilot = mydata_pilot
        server.anaf_pilot = anaf_pilot
        server.sfec_pilot = sfec_pilot
        server.cd_pilot = cd_pilot
        server.bj_pilot = bj_pilot
        server.cy_pilot = cy_pilot
        server.io_pilot = io_pilot
        server.nav_pilot = nav_pilot
        server.sef_pilot = sef_pilot
        server.myinvois_pilot = myinvois_pilot
        server.vat_sandbox = vat_sandbox
        server.isds_test = isds_test
        server.mnotify_test = mnotify
        server.mnotify_test_send_enabled = args.mnotify_test_send
        server.vies = vies
        server.vies_archives = vies_archives
        server.madrid_archives = madrid_archives
        server.provider_statuses = provider_statuses
        print(f"GovAPI Hub · http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
