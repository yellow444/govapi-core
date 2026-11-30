# Serbia · Read one SEF demo sales invoice

An organization using the Ministry of Finance's electronic invoice system (SEF) can retrieve an **outgoing sales invoice's workflow status** by its system-assigned invoice ID. Core reads the demo environment. A recipient's purchase invoice and a Central Invoice Register payment record have separate contracts. [SEF demo OpenAPI document](https://demoefaktura.mfin.gov.rs/swagger/public_v1/swagger.json) · [Ministry reference, section 1.9](https://www.efaktura.gov.rs/extfile/en/5376/API%20dokumentacija_31_07_2026.pdf)

1. Access the organization's demo account. Have its administrator enable API access and provide the demo API key. Choose a previously issued synthetic sales invoice and obtain its numeric SEF invoice ID. SEF runs the production environment on a separate host. [Ministry onboarding](https://www.efaktura.gov.rs/tekst/en/5387/instructions-for-connecting-to-sef-via-api.php) · [Demo and production environments](https://www.efaktura.gov.rs/vest/en/5832/announcement-of-the-availability-of-the-production-and-new-demo-environments-of-the-electronic-invoice-system.php)
2. Set `GOVAPI_RS_DEMO_KEY` in the local Core process and save the following mapping outside the checkout. Replace the placeholder with the numeric ID. Use a neutral alias.

   ```json
   {"rs":{"sample-invoice":"<demo-sales-invoice-id>"}}
   ```

3. Run `python serve.py --plugin plugins/rs.json --status-config "<external-mapping.json>"`. Select **Serbia**, choose the alias and check the status, or call `get_provider_status(country="rs", alias="sample-invoice")` through MCP.
4. Core sends one `GET /api/publicApi/sales-invoice?invoiceId=…` to the fixed demo host. It verifies the returned invoice ID and accepts only the published status values, such as `Sent`, `Approved` or `Rejected`. The provider's `Unknown` is also a documented value. A missing status, unknown value or different invoice ID makes the lookup unavailable. Comments, counterparties, references and change times stay out of the result.

**Evidence and free alternatives.** The deployed demo OpenAPI was read without credentials. Synthetic fixtures exercised the lookup through Core and MCP. A provider-originated status still requires an authorized organization's demo key and existing invoice. The MIT-licensed `efaktura-js` project already provides a JavaScript and TypeScript SEF client. [efaktura-js source and license](https://github.com/boroworx/efaktura-js)

## Proposed DEMO filing and change history

The ministry documents invoice submission at `POST /api/publicApi/sales-invoice/ubl` with a unique `requestId`. An authorized issuer would retain the request identifier and returned `salesInvoiceId` locally. Recovery of the invoice ID after a lost submission response remains unverified. In that situation, the issuer would first reconcile the transaction in its DEMO account before attempting another submission. [Ministry reference](https://www.efaktura.gov.rs/extfile/en/5376/API%20dokumentacija_31_07_2026.pdf)

A separate date-based query, `POST /api/publicApi/sales-invoice/changes?date=…`, reads the organization's invoice changes. For a deferred comparison, an authorized issuer can start with an existing synthetic invoice, read its current state in Core, and match the change entry by the exact `salesInvoiceId` in its DEMO account. Record the matching `newInvoiceStatus`, event date and whether the same `eventId` recurs on a second read. Other invoices and raw responses stay with the operator. GovAPI currently implements the single-invoice status read. [SEF DEMO operation and response schema](https://demoefaktura.mfin.gov.rs/swagger/public_v1/swagger.json)
