"""Connect operator-configured aliases to provider-specific read-only status adapters."""

import json
import os
from pathlib import Path

from adapters.notify_status import NotifyStatus, NotifyStatusError
from govapi_mcp.contracts import LOCAL_REFERENCE


COUNTRY_ADAPTERS = {
    "ec": "sri-certification",
    "fr": "demarches-numeriques",
    "gb": "notify-status",
    "ca": "notify-status",
    "cz": "isds-test-status",
    "no": "dialogporten-test",
    "pl": "edoreczenia-int-task",
    "it": "app-io-message",
    "fi": "suomi-qa-events",
    "my": "myinvois-sandbox",
    "us": "uscis-sandbox",
}


class ProviderStatusError(Exception):
    pass


def setting(name):
    if value := os.environ.get(name, "").strip():
        return value
    raise ValueError(f"Set {name} in the local Core environment.")


def bind_provider(country, references):
    if country == "ec":
        from adapters.ecuador_sri import SriCertification, SriStatusError

        return SriCertification(), SriStatusError, "tax document authorization"
    if country == "fr":
        from adapters.demarches_numeriques import DemarchesNumeriques, DemarchesNumeriquesError

        return DemarchesNumeriques(setting("GOVAPI_FR_STATUS_TOKEN")), DemarchesNumeriquesError, "application"
    if country == "us":
        from adapters.uscis import UscisError, UscisSandbox

        client = UscisSandbox(setting("GOVAPI_US_STATUS_CLIENT_ID"), setting("GOVAPI_US_STATUS_CLIENT_SECRET"))
        return client, UscisError, "sandbox case"
    if country == "cz":
        from adapters.isds_status import IsdsStatusError, IsdsTestStatus

        client = IsdsTestStatus(setting("GOVAPI_CZ_STATUS_USERNAME"), setting("GOVAPI_CZ_STATUS_PASSWORD"))
        return client, IsdsStatusError, "delivery"
    if country == "no":
        from adapters.dialogporten import DialogportenError, DialogportenTest

        return DialogportenTest(setting("GOVAPI_NO_STATUS_TOKEN")), DialogportenError, "dialog"
    if country == "pl":
        from adapters.submission_status import EDoreczeniaInt, SubmissionStatusError

        client = EDoreczeniaInt(setting("GOVAPI_PL_STATUS_TOKEN"), setting("GOVAPI_PL_STATUS_MAILBOX"))
        return client, SubmissionStatusError, "dispatch task"
    if country == "it":
        from adapters.message_status import AppIoMessages, SubmissionStatusError

        return AppIoMessages(setting("GOVAPI_IT_STATUS_KEY")), SubmissionStatusError, "message sending"
    if country == "fi":
        from adapters.message_status import SuomiMessagesQA, SubmissionStatusError

        client = SuomiMessagesQA(setting("GOVAPI_FI_STATUS_TOKEN"), setting("GOVAPI_FI_STATUS_SERVICE"), references.values())
        return client, SubmissionStatusError, "outbound message event"
    if country == "my":
        from adapters.submission_status import MyInvoisSandbox, SubmissionStatusError

        return MyInvoisSandbox(setting("GOVAPI_MY_STATUS_TOKEN")), SubmissionStatusError, "e-invoice batch"
    return NotifyStatus(country, setting(f"GOVAPI_{country.upper()}_STATUS_KEY")), NotifyStatusError, "delivery"


class ProviderStatuses:
    def __init__(self, path, plugins):
        self.providers = {}
        if path is None:
            return
        path = path.resolve()
        if path.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("The status configuration must be outside the Core checkout.")
        try:
            entries = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            raise ValueError("Could not read the local status configuration.") from None
        if not isinstance(entries, dict):
            raise ValueError("Expected a country-to-references status configuration.")
        for country, references in entries.items():
            adapter = COUNTRY_ADAPTERS.get(country)
            if adapter is None or plugins.get(country, {}).get("status_adapter") != adapter:
                raise ValueError("Load the corresponding supported status manifest before configuring a country.")
            if (not isinstance(references, dict) or not references or
                    any(not LOCAL_REFERENCE.fullmatch(alias) or not isinstance(value, str)
                        or not 1 <= len(value.strip()) <= 120 or alias == value.strip().lower()
                        for alias, value in references.items())):
                raise ValueError("Configure each provider reference under a separate local alias.")
            try:
                client, errors, kind = bind_provider(country, references)
            except ValueError as error:
                if str(error).startswith("Set GOVAPI_"):
                    raise
                raise ValueError(f"Invalid local provider credentials for {country}.") from None
            self.providers[country] = (client, errors, kind, references)

    def list(self, country):
        _, _, kind, references = self.providers[country]
        return {"kind": kind, "references": list(references)}

    def status(self, country, alias):
        client, error, kind, references = self.providers[country]
        if alias not in references:
            raise KeyError("Unknown local status alias.")
        try:
            result = client.status(references[alias].strip())
        except ValueError:
            raise ProviderStatusError("The local provider reference could not be used.") from None
        except error:
            raise ProviderStatusError("The provider status could not be read with this local configuration.") from None
        return {"kind": kind, "state": result["state"], "events": result["events"]}
