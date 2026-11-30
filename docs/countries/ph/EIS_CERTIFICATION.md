# Philippines · Read one BIR EIS Certification invoice result

A taxpayer's authorized EIS operator can use Core to read the Bureau of Internal Revenue's processing result for one synthetic invoice already transmitted in the certification environment. The sending system provides the original submission ID, acknowledgment and unique invoice ID. The operator can then use Bell to save the first observation of the matched invoice result for one organization. [BIR certification portal](https://eis-cert.bir.gov.ph/) · [BIR API guide v2.3 and Annex B](https://eis-cert.bir.gov.ph/#/downloads/1331)

## Who can use certification

The 8 September 2025 advisory described a pilot limited to selected taxpayers and said BIR did not then accredit service providers. The rules changed in 2026. RMC 98-2026 directs covered taxpayers to obtain EIS Certification within six months of their Permit to Issue (PTI). A Permit to Transmit (PTT) is required upon a directive or notification from the Commissioner for electronic sales reporting. BIR separately opened an accreditation process for Electronic Invoicing Service Providers under RMC 110-2026. Its dated advisory extended that application window to 1 December 2026. A software provider’s accreditation application does not grant access to a client taxpayer’s invoices. [RR 8-2022](https://bir-cdn.bir.gov.ph/local/pdf/RR%208-2022.pdf) · [2025 pilot advisory](https://bir-cdn.bir.gov.ph/BIR/pdf/Public%20Advisory%20-%20EIS%20Accredited%20Providers.pdf) · [RMC 98-2026](https://bir-cdn.bir.gov.ph/BIR/pdf/RMC%20No.%2098-2026%20Digest.pdf) · [2026 ESP application window](https://bir-cdn.bir.gov.ph/BIR/pdf/SIGNED%20TAX%20ADVISORY%20ESPS-REDACTED.pdf)

Anyone can read **API Guide** and **Downloads**. On 30 November 2026 both the v2.3 development guide and v2.1 invoice-format workbook could be downloaded without an account. **Application** opened the sign-in page. Taxpayer authentication requires a registered application, approved egress IP and credentials. The guide gives the resulting session a six-hour validity. An anonymous hosted TEST account or pricing schedule was not established. [Online API guide](https://eis-cert.bir.gov.ph/#/apiGuide) · [Downloads](https://eis-cert.bir.gov.ph/#/downloads)

## Select an invoice

1. Use your organization's BIR **certification** application and an already acknowledged submission containing exactly one synthetic invoice. From the original invoice take its `EisUniqueId`. From the corresponding issuance acknowledgment take `refSubmitId` and `ackId`. Keep these, the original invoice and the decrypted acknowledgment in your private environment. The immediate issuance acknowledgment establishes receipt of the submitted unit. BIR reports the individual verification outcome asynchronously.
2. In the local Core process environment set `GOVAPI_PH_EIS_ACCREDITATION_ID` (the EIS certificate number), `GOVAPI_PH_EIS_APPLICATION_ID` and `GOVAPI_PH_EIS_USER_ID`. Set `GOVAPI_PH_EIS_AUTH_TOKEN` and `GOVAPI_PH_EIS_SESSION_KEY` from the certification session issued to the same application. Run Core from the approved egress IP. Refresh an expired session through your authorized system. Core requires only the active session for the result inquiry.
3. Outside Git, create a private UTF-8 status configuration such as the following. Replace the three angle-bracket placeholders with values from step 1. Existing GPPB and PCC aliases can share the same country profile.

   ```json
   {"ph":{"my-eis-invoice":"eis:<submit ID>|<acknowledgment ID>|<unique invoice ID>"}}
   ```

4. From the Core checkout, run `python serve.py --plugin plugins/ph.json --status-config PRIVATE_CASES --port 8765`. In **Philippines**, choose your alias and **Check status**. Core signs a GET using the authorized session and reads one JSON response. It checks the expected accreditation, user, submission and acknowledgment. A completed result must identify exactly one invoice, match the unique ID, and report consistent success and failure counts. The strings and keys stay outside the interface and bot output. BIR limits the certification system to one API call per ten seconds across clients. Run one Core instance for this integration and coordinate calls from other systems sharing its access. [BIR API guide, sections 6.6 and 7.3](https://eis-cert.bir.gov.ph/#/apiGuide)

| Status | Evidence |
|---|---|
| EIS submission processing | The matched submission is still processing (02). |
| EIS submission could not be processed | The matched submission reports 03 with a documented processing failure reason. |
| Invoice passed EIS TEST verification | Processing is complete (01), the only invoice matches, its result is SUC001 and the success count is one. |
| Invoice failed EIS TEST verification | Processing is complete (01), the only invoice matches, it has a recognized validation error and the failure count is one. |

`response_time_local` gives the Bureau’s `responseDtm` as supplied, without an offset. The filing time, buyer receipt and time that BIR finished verification cannot be inferred from this field.

## Observe it in Bell and MCP

In the Bell checkout run:

```sh
python bell.py --provider-events ph --reference my-eis-invoice --organization local-office --environment test --core-port 8765 --db PRIVATE_DB --output PRIVATE_FEED
```

Processing and unavailable results add zero observations. A verified or failed invoice adds one. Repeating that result keeps Bell’s first UTC `observed_at`. A changed terminal result or a different submission under the same alias requires reconciliation. Restart Core with the same private configuration and `--bell-feed PRIVATE_FEED`. In an MCP client, request `get_provider_status(country="ph", alias="my-eis-invoice")` and `list_notifications(country="ph", reference="my-eis-invoice")`. The separate GPPB and PCC observations use `--public-case ph --environment prod`. [Philippine public records](README.md)

## What was checked

The live, anonymous certification portal supplied the guide and format workbook. The online guide gives `/api/invoice_result/{submitId}`, also shown by the Java inquiry example in the downloadable guide. Section 7.3 of the PDF prints a version placeholder and a further example omits the API prefix. On the certification host, a request for an invented identifier without credentials returned 406 on the unversioned API path. Using the versioned v2 example or the bare path returned 404. These observations do not establish a credentialed result. Core fixes the hostname to `eis-cert.bir.gov.ph` and uses the path shared by the online guide and inquiry example. [API guide](https://eis-cert.bir.gov.ph/#/apiGuide) · [Downloadable guide v2.3, sections 7.3 and 8.3](https://eis-cert.bir.gov.ph/#/downloads/1331)

A synthetic HTTPS replay checked the signed GET and returned processing followed by one successful invoice result. Chromium displayed the verification state and response time. Bell added zero, then one, then zero observations. After restart the installed MCP read the matched status and that first observation. Tests rejected mismatched identities, inconsistent counters, unknown errors and a changed terminal outcome. **Deferred provider check:** an authorized taxpayer operator with a current certification session, approved outbound IP and one synthetic invoice can repeat steps 1–4. Compare the status, counts, document UID and response time with the original Inquiry Result. Poll Bell twice and verify one observation of the completed invoice. Record only the local alias and outcome in shareable notes. If BIR supplies a different endpoint for that registered application, retain its instructions and stop the test before transmitting credentials elsewhere.

BIR publishes Java, C# and Python sample code in the certification portal. The licence of these samples and the source of the deployed service were not established. EveryTech already publishes an independent Apache-2.0 Kotlin EIS client and local mock with authentication, issuance and result inquiry. Its author reports local protocol tests and a pending live sandbox check. [BIR downloads](https://eis-cert.bir.gov.ph/#/downloads) · [EveryTech source and licence](https://github.com/everytech-io/bir-einvoice)
