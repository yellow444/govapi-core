# FIT-Connect TEST verification

## November 29, 2026 — Codex chat

The connected Codex MCP tools read the existing v3 TEST application from local Core. The status was **Submitted**, with **Create** and **Submit** in the FIT-Connect log. Using the short reference returned by that call, the chat read two Bell entries, **Created** and **Submitted**, for the same application. This run consisted of two reads. [MCP setup](../../../MCP.md)

## November 28, 2026 — local MCP

The official Python MCP client started the GovAPI server over stdio and discovered two read-only tools. On an existing FIT-Connect TEST v3 application it read **Submitted** and retrieved the matching **Created** and **Submitted** notifications from Bell. Both local SQLite files had identical checksums before and after the calls. The replies exposed a short Core reference, event labels and timestamps.

[Local MCP setup](../../../MCP.md)

## November 28, 2026 — Submission API v3

Core submitted one synthetic application through API v3 using FITKO's .NET SDK 4.0.0. The authorized TEST recipient advertised metadata schema 2.0.0. Core saved the v3 receipt and read the verified event log for the same case and submission. It showed **Submitted** at 17:28:54 UTC. Bell imported two events and kept the same archive size on the next refresh. Core also read a previously stored v2 receipt after switching new submissions to v3.

[Germany TEST setup](README.md#run-the-test-adapter-in-core) · [FITKO v3 migration guide](https://docs.fitko.de/fit-connect/docs/major-release/fit-connect_3/)

## November 28, 2026 — Bell notifications verification

The Germany TEST adapter imported events from one previously submitted synthetic application into a single-organization Bell archive. Sending one new synthetic application from Core automatically added its `Created` and `Submitted` notifications. The two notifications shared the application's local reference. An explicit refresh kept the same four notifications across both applications.

[Connect Bell for one TEST organization](README.md#connect-bell-for-one-test-organization)

## November 28, 2026 — Core interface verification

One synthetic application was sent from the Germany plugin to the dedicated TEST recipient. Core showed **Submitted** and the corresponding `Create` and `Submit` events. The submission event was recorded at 16:43:00 UTC. After restarting Core with the same local database, the operator reopened the application and retrieved the same events. Replaying the same local request reference returned the stored receipt state without a second submission.

[Run the TEST adapter in Core](README.md#run-the-test-adapter-in-core)

## November 28, 2026 — passed

One synthetic JSON application was submitted to a dedicated GovAPI recipient in FIT-Connect TEST. The sender's case log and submission log both returned the matching transport submission event.

| Check | Observed result |
| --- | --- |
| Sender | OAuth client credentials succeeded in TEST. The sender and recipient used separate portal clients and active destinations. |
| Recipient | The v2 Submission API confirmed the authorized destination was active and published the tutorial service, JSON schema, and encryption key. The destination was addressed directly. |
| Submission | FITKO's `FitConnect` .NET package 3.1.7 submitted the synthetic application through Submission API v2 with metadata schema 2.0.0 and returned one case ID and one submission ID. |
| Case event log | `Create` at 16:27:42 UTC and `Submit` at 16:27:43 UTC matched the returned submission ID in the same case. A second, read-only lookup through the SDK's submission-log method also matched `Submit`. |

The `submit-submission` event confirms that FIT-Connect received the encrypted submission. This pilot ended at transport submission. Evidence in Git contains event types and timestamps only. Identifiers, credentials, keys and raw responses were kept local.

FITKO documents that `FitConnect` 3.x targets Submission API v2 and that its newer `Fitko.FitConnect.Client` 4.x uses API v3. Use a v2-compatible package when reproducing this run. [FITKO SDK and API versions](https://docs.fitko.de/fit-connect/docs/major-release/fit-connect_3/) · [FitConnect 3.1.7](https://www.nuget.org/packages/FitConnect/3.1.7) · [Get case events](https://docs.fitko.de/fit-connect/docs/getting-started/event-log/get-events/)

## November 27, 2026 — preflight

The first preflight was waiting for access to an authorized TEST sender and recipient. Zero submissions were sent and zero case events were retrieved during that preflight.

| Check | Observed result |
| --- | --- |
| TEST portal | The direct sign-in page returned HTTP 200. The portal root returned HTTP 401 in the same unauthenticated check. No signed-in portal session or API authentication was verified. |
| Sender and recipient | Awaiting a TEST online-service client, its type C sender destination, and a type A/B recipient we administer or have permission to use. Recipient compatibility is still unverified. |
| Local preparation | A local client using FITKO's .NET SDK 4.0.0 built successfully and generated a synthetic fixture based on the official first-submission tutorial. The client was exercised in fixture mode. |

[TEST sign-in](https://portal.auth-testing.fit-connect.fitko.dev/login) · [FITKO account and credentials guide](https://docs.fitko.de/fit-connect/docs/getting-started/account/) · [FITKO first-submission tutorial](https://docs.fitko.de/fit-connect/docs/sdks/lernen/erste-submission/)

## Reproduce the pilot

1. Sign in to the TEST portal. Provision a TEST sender client and verify its association with the type C sender destination. Store credentials outside the repository.
2. Verify the authorized recipient's TEST destination ID, supported service and payload schema, and active encryption key. Use the tutorial fixture when the recipient is configured for that service and schema.
3. Send one synthetic submission. Retain the returned case and submission IDs locally. If the send outcome is uncertain, reconcile it before any further write.
4. Read the v2 event log for that case and submission using the same sender. Record the event type and timestamp after SDK verification. The pilot passes when the transport submission event is correlated with the sent case and submission. Keep raw identifiers and credentials out of the published report.

[Destination setup](https://docs.fitko.de/fit-connect/docs/receiving/destination/) · [v2 event log](https://docs.fitko.de/fit-connect/docs/getting-started/event-log/get-events/) · [SDK event verification](https://docs.fitko.de/fit-connect/docs/sdks/rezepte/status/) · [Pilot issue](https://github.com/yellow444/govapi-core/issues/7)
