# Portugal · Send and track a public procurement invoice in FE-AP

## Send one preproduction invoice

The supplier can track two different records. The processing monitor reports the outcome of a single upload by its request ID. The supplier queue can contain later messages about the invoice, identified by the parties, number and issue date. A resubmission of the same invoice can have another request ID. [eSPap supplier integration guide v1.6.0, sections 8.2–8.6](https://www.espap.gov.pt/Imagens/Documento.ashx?id=269)

1. The enrolled supplier and a participating public buyer agree on a controlled preproduction test. The supplier obtains a preproduction JWT and confirms the buyer's VAT, accepted invoice profile and signing certificate with eSPap. Put `GOVAPI_PT_PPR_TOKEN`, `GOVAPI_PT_SUPPLIER_VAT` and `GOVAPI_PT_BUYER_VAT` in the local Core process environment. Use country-prefixed VAT numbers.
2. In a private directory outside Git, save one signed domestic CIUS-PT UBL invoice as `invoice.xml`. Use document type `380`, currency `EUR`, a synthetic number of the form `FT GOVAPI/1`, one line named `GovAPI synthetic test service`, the two agreed VAT parties and no attachments. Sign the final bytes with the supplier's authorized signing tool. Core checks the expected XML fields and signature structure and sends these bytes unchanged. The signing tool and eSPap perform certificate and signature validation. [eSPap signature requirements, section 4.1](https://www.espap.gov.pt/Imagens/Documento.ashx?id=269#page=14)
3. Run `python serve.py --plugin plugins/pt.json --feap-test-dir "<private directory>"`. Select **Portugal → Upload one preproduction invoice** and confirm once. Core posts to the preproduction host with `dryRun=false`; eSPap can persist the test document and notify the controlled buyer. Core records the attempt before contacting eSPap. After a timeout or unknown reply, reconcile the attempt in B2AP with eSPap before considering another submission. Keep the original directory and journal.
4. Select **my-feap-test → Check status**. The monitor must return the request ID issued for this upload. `FINISHED` means processing finished. `ERROR` means processing failed. A missing or different ID, a pending or unknown value, or an unavailable response leaves the result unconfirmed.
5. To include an invoice message, the supplier obtains the preproduction queue endpoint and separate Basic credentials from eSPap. The guide's example mailbox hostname is for production. Retrieve the original `ListQueuedMessageIds` and corresponding `GetMessageData` JSON responses from the authorized preproduction mailbox and save them as `queued.json` and `message.json` alongside the invoice. Check status again. Core joins the unique queue entry to the returned message and compares its decoded CIUS-PT document reference, date, type and both parties to the original invoice. The source displayed is **Operator-saved FE-AP status message**. Core leaves acknowledgement (`ChangeQueuedToProcessed`) to the supplier's normal mailbox workflow.
6. From the Bell checkout run `python bell.py --provider-events pt --reference my-feap-test --organization local-office --environment test --db "<private database>" --output "<private feed.json>"`. Run it again after the queue message becomes available. Repeated reads keep the first observation. Bell groups same-day messages with the same state, records the message's issue date separately and gives each observation its own local UTC time.
7. Restart Core with the same options plus `--bell-feed "<private feed.json>"`. In an installed MCP client call `get_provider_status(country="pt", alias="my-feap-test")` and `list_notifications(country="pt", reference="my-feap-test")`. Only Core's local browser action can initiate this upload.

**Deferred provider acceptance.** The enrolled supplier runs steps 1–4, then compares the request-ID outcome in its preproduction account. The controlled buyer or supplier mailbox operator obtains a status message for the same synthetic invoice and performs steps 5–7. Keep the signed invoice, two mailbox responses, request ID and acceptance evidence in private storage. Record only the operation, environment, outcome and evidence type in the project queue.

**Automated evidence.** On a local provider simulation, Chromium sent one invoice across a cancellation, confirmation and repeat click. The synthetic invoice passed the OASIS UBL 2.1 schema and its XAdES signature verified against an ephemeral test certificate. A different monitor request ID yielded an unconfirmed result. Bell recorded the matched processing result, skipped a queue message for another buyer, and added the matched buyer message once. After a restart the installed MCP client read the two observations and their distinct sources.

## Look up an existing invoice by business key

Portugal's public-sector shared services agency, eSPap, exposes a supplier read operation for an invoice previously sent to a participating public buyer. Core reads the preproduction service for ordinary invoices of type `380` with Portuguese supplier and buyer VAT numbers. An operator chooses a local alias in the UI or MCP. [Supplier integration guide, sections 3, 7.3.5 and 9](https://www.espap.gov.pt/Imagens/Documento.ashx?id=1219)

1. Obtain access through eSPap supplier onboarding. The supplier completes a questionnaire and the parties agree on tests in the preproduction environment. Use a current JWT issued to the supplier's authorized test integration and an invoice that the integration previously sent. Section 7.3.1 describes token acquisition. [eSPap onboarding and authentication](https://www.espap.gov.pt/Imagens/Documento.ashx?id=1219)
2. Take the identifiers from the original CIUS-PT invoice. Set `GOVAPI_PT_PPR_TOKEN` and `GOVAPI_PT_SUPPLIER_VAT` in the local Core process. The latter is the accounting supplier's country-prefixed VAT ID. Save the following mapping outside the checkout. Replace the placeholders with the buyer's country-prefixed VAT ID, ISO invoice issue date and case-sensitive invoice number.

   ```json
   {"pt":{"test-invoice":"<buyer VAT>|<YYYY-MM-DD>|<original invoice number>"}}
   ```

3. Start `python serve.py --plugin plugins/pt.json --status-config "<mapping.json>"`. Choose **Portugal → test-invoice** or call `get_provider_status(country="pt", alias="test-invoice")`.
4. Core calls `GET /Doc.WebApi.Services/api/DocumentPull/statusByBusinessKey/…` on `ppr-svc.feap.gov.pt`. The business key represents the document across resubmissions. The technical result of a specific upload has a separate request-ID operation. The adapter checks the returned CIUS-PT 1.2.0 document reference, original issue date, ordinary invoice type and both VAT roles. An ambiguous response, a different profile or an unknown state yields no status. [Business key, XML and preproduction endpoint, pp. 27–31](https://www.espap.gov.pt/Imagens/Documento.ashx?id=1219#page=27)

| FE-AP code | Meaning shown by Core |
|---|---|
| `ACCEPTED` / `ERROR` | Passed / failed technical validation |
| `1` | Received by the buyer's FE-AP portal |
| `14` / `22` | Adjustment requested / returned by buyer |
| `11` | Processed by buyer |
| `33` | Submitted for payment. Bank settlement requires separate evidence. |

**Existing free access.** The B2AP portal lets suppliers track deliveries and subsequent states. Suppliers issuing fewer than 250 documents a year can use the Microportal for participating customers. eSPap says it charges neither party for FE-AP or Microportal use pending approval of the official tariff. Its guide and CIUS-PT specifications are public. A reusable open-source client for this specific status operation was not verified. [eSPap supplier FAQ](https://www.espap.gov.pt/FrontEnd/Paginas/Areas/SP_Fin/SP_Fin_FEAP_FAQ_tpl_1.aspx) · [CIUS-PT semantic model](https://www.espap.gov.pt/Imagens/Documento.ashx?id=283)

Verification used synthetic CIUS-PT responses through Core and MCP and the published supplier guide v1.5.2. The preproduction Swagger page was unreachable during this review. A live read requires an enrolled supplier's preproduction access and existing invoice. The separate Government Messaging Platform (GAP) onboards agencies for their own message streams. [GAP onboarding](https://guias.mosaico.gov.pt/plataformas-comuns-da-administracao-publica/plataforma-de-mensagens-gap/qual-o-processo-de-adesao)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
