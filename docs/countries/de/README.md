# Germany · FIT-Connect

With a configured FIT-Connect TEST sender and an authorized recipient, Core can submit a synthetic application and read the transport events for the same case. New submissions use v3. Core can refresh existing v2 receipts. Bell archives the sender’s events for one organization. A read-only MCP client has retrieved the submitted status and its matching Bell notifications from a real TEST case. [Configure the TEST adapter](#run-the-test-adapter-in-core) · [Connect Bell](#connect-bell-for-one-test-organization) · [Recorded TEST runs](TEST_PILOT.md)

| Environment | Access and use |
|---|---|
| TEST | Open to interested developers through the [TEST self-service sign-in page](https://portal.auth-testing.fit-connect.fitko.dev/login). Sign in with an existing GitHub, GitLab, openCode, or eligible Mein Unternehmenskonto account. FITKO does not need to activate users for TEST. The environment supports self-generated test certificates and has no availability guarantee. |
| STAGE and PROD | Separate onboarding and credentials. The account guide lists Mein Unternehmenskonto for these environments. A working TEST client does not establish production access. |

[Environment guide](https://docs.fitko.de/fit-connect/docs/getting-started/environments/) · [Account and credential guide](https://docs.fitko.de/fit-connect/docs/getting-started/account/)

## 1. Run the local demo

Follow the [Core quick start](../../../README.md#quick-start). To load only Germany, run from the Core directory:

```powershell
python .\serve.py --plugin .\plugins\de.json
```

Select **Germany**, enter `ORG-DEMO` as the demo operator and `DEST-DEMO` as the sample recipient ID, then select **Get receipt**. Expect a `DEMO-` receipt. This uses a local synthetic form, without connecting to FIT-Connect.

## Run the TEST adapter in Core

Install Python 3.11+ and the .NET 10 SDK. Use a FIT-Connect TEST sender credential, its type C online-service destination ID, and an authorized active type A/B TEST recipient configured for the tutorial service `urn:de:fim:leika:leistung:99400048079000` and its JSON schema. The v3 client negotiates the supported metadata schema with the recipient. [FITKO SDK tutorial](https://docs.fitko.de/fit-connect/docs/sdks/lernen/erste-submission/)

From the Core checkout, build the adapter and enter the TEST settings in the same PowerShell 7 process:

```powershell
dotnet build .\adapters\fit-connect-v3 -c Release
$env:GOVAPI_FIT_CLIENT_ID = Read-Host 'TEST sender Client-ID'
$env:GOVAPI_FIT_SENDER_DESTINATION = Read-Host 'TEST sender Destination-ID'
$env:GOVAPI_FIT_RECEIVER_DESTINATION = Read-Host 'TEST recipient Destination-ID'
$env:GOVAPI_FIT_CLIENT_SECRET = Read-Host 'TEST sender Client-Secret' -MaskInput
try {
    python .\serve.py --plugin .\plugins\de.json --fit-connect-state "$env:LOCALAPPDATA\GovApiFitPilot\core.sqlite"
} finally {
    Remove-Item Env:GOVAPI_FIT_CLIENT_ID, Env:GOVAPI_FIT_SENDER_DESTINATION,
        Env:GOVAPI_FIT_RECEIVER_DESTINATION, Env:GOVAPI_FIT_CLIENT_SECRET
}
```

Open <http://127.0.0.1:8765>, select **Germany**, enter a synthetic message, and select **Send to TEST**. Core shows the current transport status and the matching events. Use **Check status** in **Recent TEST applications** to refresh a submission, including after restarting Core with the same database and credentials.

The build includes both API clients. New submissions use API v3 by default. Use `--fit-connect-api 2` to send through the legacy API during migration. Core chooses the status client from the stored receipt. Receipts created before versioning use v2. The recipient in the pilot used metadata schema 2.0.0 with the v3 API. [FITKO v3 migration guide](https://docs.fitko.de/fit-connect/docs/major-release/fit-connect_3/)

Core serves the interface on loopback and uses the fixed FIT-Connect TEST environment. Keep the SQLite database outside Git. It contains remote case and submission IDs and the receipt data needed to verify events. Only a local request reference and status details reach the browser. When an attempt remains **Pending confirmation** or reports **Outcome unknown**, reconcile it in FIT-Connect before creating another request. Retrying the same retained request reference does not send it again.

## Connect Bell for one TEST organization

Clone [GovAPI Bell](https://github.com/yellow444/govapi-bell) next to Core. Keep the TEST settings from the preceding section and add the two Bell options to the Core command:

```powershell
python .\serve.py --plugin .\plugins\de.json `
    --fit-connect-state "$env:LOCALAPPDATA\GovApiFitPilot\core.sqlite" `
    --fit-connect-bell ..\govapi-bell\bell.py --fit-connect-organization ORG-TEST
```

Choose one local organization alias. Core creates a separate `core-bell.sqlite` archive beside the Core database. Use the same alias, TEST client and destinations when restarting with this state. Keep both databases outside the repositories.

Open **Germany → Notifications**. Core refreshes Bell when you open Germany, submit from the interface, or choose **Refresh**. Each refresh reads the sender-side event logs of up to 25 recent Core applications with confirmed receipts and adds new events to the Bell archive. A repeated event is identified by its local application reference, event type and UTC timestamp. The short application reference matches the one in **Recent TEST applications**. Previously archived messages remain visible if a case becomes unavailable.

This feed reads transport events for your TEST submissions. It does not pick up an application on the recipient's behalf, acknowledge delivery, or open a government mailbox. [FIT-Connect status and event log](https://docs.fitko.de/fit-connect/docs/sdks/rezepte/status/)

## 2. Reproduce the original v2 TEST pilot

1. **Choose a current contract and SDK.** Use the documented v2 submission and event endpoints for this exercise. FITKO's documentation announces the v1 shutdown on October 27, 2026. Record the API and SDK versions you use. [v2 migration guide](https://docs.fitko.de/fit-connect/docs/major-release/fit-connect_2/) · [Official SDKs](https://docs.fitko.de/fit-connect/docs/sdks/overview/)
2. **Create a TEST sender credential.** Sign in to the TEST portal with an authorized account and use the credential menu to configure a sender client. Keep the client secret outside the project and evidence. Use TEST credentials with the TEST token URL listed by FITKO. [Credential setup](https://docs.fitko.de/fit-connect/docs/getting-started/account/) · [TEST URLs](https://docs.fitko.de/fit-connect/docs/getting-started/environments/)
3. **Identify an authorized TEST destination.** Use a destination you administer or have explicit permission to use. Confirm expected schema, supported payloads, encryption requirements, and recipient role. If you need to create or operate a receiver, use separate receiver credentials assigned to that destination. [Account and destination permissions](https://docs.fitko.de/fit-connect/docs/getting-started/account/) · [Sending overview](https://docs.fitko.de/fit-connect/docs/sending/overview/)

## 3. Submit one synthetic request and read its event

1. Prepare one synthetic payload using the chosen destination schema. Use the official SDK for validation and packaging according to the sending guide. [Start a submission](https://docs.fitko.de/fit-connect/docs/sending/start-submission/) · [Submit](https://docs.fitko.de/fit-connect/docs/sending/submit/)
2. Submit once to the authorized TEST destination. Keep the returned case ID and submission ID as available. If a request times out after sending, reconcile its known ID before resubmitting.
3. Read the case event log from the sender's context. The documented v2 route is `GET /v2/cases/{caseId}/events` under the TEST Submission API. With an SDK, use its documented equivalent for the status check. Expect the event for the same synthetic submission. `submit-submission` confirms transport submission. `accept-submission` requires action by the receiving system and is optional for this pilot. Neither event establishes a substantive agency decision. [Read the event log](https://docs.fitko.de/fit-connect/docs/getting-started/event-log/get-events/) · [Event types](https://docs.fitko.de/fit-connect/docs/getting-started/event-log/events/)
4. Record the environment, SDK and API versions, redacted identifiers, event type and timestamp. Stop if the destination, role, or event access is unclear. Preserve the stage and response code to distinguish a setup error from a denied role or an unavailable destination.

**Pilot acceptance:** one synthetic submission through the real TEST service and a correlatable structured submission event. Receipt generation in GovAPI Core is only the local smoke check. The FIT-Connect event log is a transport source. Inbox access or government mailbox integration is separate.

## Source code availability

FITKO documents Java, .NET, and JavaScript SDKs and provides public SDK resources. This guide makes no claim about the availability of source for the full service. [SDK overview](https://docs.fitko.de/fit-connect/docs/sdks/overview/)

[Pilot decision and alternatives](../../project/RND.md)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
