# Malawi · Electronic Invoicing System

The Malawi Revenue Authority publishes a POS integration contract for electronic invoices. It documents a lookup for a previously submitted invoice. Processing-state support in GovAPI is pending a specific contract or provider acknowledgment. [MRA developer resources](https://eis-portal.mra.mw/Home/DeveloperResources) · [OpenAPI contract](https://eis-api.mra.mw/swagger/v1/swagger.json)

## What the invoice lookup establishes

1. The sales endpoint `POST /api/v1/sales/get-invoice-by-number` accepts an `InvoiceLookupRequest` containing the invoice number.
2. A successful lookup returns `data.invoiceHeader.invoiceNumber`, `dateSubmitted`, a validation URL, invoice lines and totals. An operator can correlate that record with the original invoice number. The outer `statusCode`, `remark` and `errors` describe the API call.
3. The `InvoiceLookupResponse` schema contains no processing-state field, certification decision or rejection outcome for the invoice. A validation URL is a reference to another resource. The last-submitted-transaction operation selects the terminal's latest record, which may be a different invoice. [Published sales schemas](https://eis-api.mra.mw/swagger/index.html)

## What a pilot needs

Ask the participating POS operator and MRA for the authorized TEST base URL, terminal authentication profile, and a contract for a decision or acknowledgment that names the same invoice. The published OpenAPI document reviewed here omits a `servers` declaration and security schemes. Keep credentials and test invoice numbers with the operator.

If the intended task is just to confirm that a previously submitted invoice can be retrieved, that can be specified separately as record lookup. Core currently exposes no Malawi status tool. GovAPI does not collect the buyer, line items or totals for this proposed integration.
