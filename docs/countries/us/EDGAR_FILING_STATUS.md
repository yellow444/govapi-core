# SEC EDGAR · Filer-owned submission status

This is a documented filer API route, not a GovAPI integration. Core has no SEC EDGAR status adapter, and this review made no SEC API request or filing.

## What the sources establish

The SEC EDGAR API Overview describes a single-submission status `GET /status/{Accession Number}` using a Filer API token. The current API Development Toolkit instead documents `GET /submission/{accessionNumber}/status`. The sources therefore disagree on the route. Before a future implementation or operator request, confirm the active route and host in the current Toolkit; do not try both paths.

The current Toolkit says the single-status response is for an authorized filer's own submission. It can include mode (`TEST` or `LIVE`), processing status, received/accepted/suspended/filing dates, and a final notification-file field. The Overview says the Filer API token must belong to the submitting entity or EDGAR account/CIK identified as filer. A filer technical administrator creates and manages that token; the status API does not require the user's separate User API token. Do not query another filer's accession or place tokens, accessions, returned company/registrant fields, or notification content in a public log.

The Filing Website's submission-information page distinguishes Test, Live, and Both and states that Test filing information is generally available for two business days, suspended filings for six, and accepted live filings for thirty. These are documented website retrieval windows; the API sources reviewed do not specify API retention. A returned `ACCEPTED` or `DISSEMINATED` status is not proof that an email was delivered. The SEC says an official filing requires an acceptance message that includes a filing date.

## Keep the notification routes separate

The SEC documents acceptance and suspense messages to the valid address in the filer's Company Contact Information, unless the filer selects **Notify Via Filing Website**. Additional addresses can be entered on the filing's Notification page. This documents the notification route; no message, delivery, recipient opening, or receipt was observed here. The API's final `notification` field contains notification-file content and likewise does not prove email delivery.

The separate unauthenticated `data.sec.gov` APIs publish submissions history and XBRL data as submissions are disseminated. They report public publication data, not the filer-owned, in-progress status of a private TEST submission or proof of a private email notice.

## Operator check

An eligible filer technical administrator must provision a current Filer API token. A filer operator must provide one accession number already returned for that filer's own TEST or LIVE submission and confirm the account/CIK authorization. Do not create or transmit a filing for this check. First resolve the documented route mismatch against the active SEC Toolkit. If the filer authorizes a status read, compare the returned mode and status with the operator's own filing record; separately check any acceptance/suspense email in the authorized filer mailbox. Keep the token, accession, raw response, and message local. Record only the role, mode, sanitized status/date fields, and whether an authorized notice was separately seen.

## Sources

- [SEC Overview of EDGAR APIs](https://www.sec.gov/files/edgar/filer-information/api-overview.pdf) — status route and filer-token scope.
- [SEC EDGAR API Development Toolkit](https://api.edgarfiling.sec.gov/) and [API specification](https://api.edgarfiling.sec.gov/edgar-api.pdf) — current published endpoint, response fields, modes, and authorization.
- [SEC: Determine the Status of My Filing](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/determine-status-my-filing) — email notification routing and Filing Website retrieval windows.
- [SEC: Create and Manage Filer and User API Tokens](https://www.sec.gov/submit-filings/filer-support-resources/how-do-i-guides/create-manage-filer-user-api-tokens) — filer token roles and separate user-token requirements.
- [SEC: EDGAR APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) — unauthenticated public `data.sec.gov` submissions and XBRL feeds.
