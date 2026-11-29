# Mauritius · one MRA fiscalisation receipt in Bell

The Mauritius Revenue Authority (MRA) returns an invoice-level fiscalisation outcome to the operator's Electronic Billing System (EBS) during transmission. The developer guide lists authentication and invoice transmission. Earlier guidelines mention retrieving a QR code by GET, but the cited public contract supplies an operation and response schema for transmission. Bell reads the operator's saved JSON response. [MRA developer guide, section 5.6](https://www.mra.mu/download/eInvoicing/GeneralGuidelinesSoftwareDevelopers.pdf) · [Technical guidelines, sections 4 and 6.1.7–6.1.10](https://www.mra.mu/download/InvoicingRegulations.pdf)

1. Obtain the original **single-invoice** transmission response from the organization's EBS, together with the request ID and invoice identifier from its own transaction record. The EBS registration and test procedures apply to the software operator. Bell only needs those local files. [Operator and EBS access](https://vfiscportal.mra.mu/einvoice-portal/home)
2. Create a mapping outside both checkouts. Set `environment` to `test` for a source receipt marked `SANDBOX`, `CONFORMANCE` or `TEST`, and to `prod` for `LIVE`.

   ```json
   {
     "country": "mu",
     "organization": "pilot-org",
     "environment": "test",
     "references": {
       "pilot-invoice": {
         "request_id": "<original EBS requestId>",
         "invoice_identifier": "<original EBS invoiceIdentifier>"
       }
     }
   }
   ```

3. Run the command in the Bell checkout with private input and output paths.

   ```sh
   python receipt_snapshot.py --config "<mapping.json>" --reference pilot-invoice --input "<mra-response.json>" | python bell.py --input - --db "<mauritius.db>" --output "<mauritius.json>"
   ```

4. Start Core with `python serve.py --plugin plugins/mu.json --bell-feed "<mauritius.json>"`. Open **Mauritius → Notifications** or call `list_notifications(country="mu", reference="pilot-invoice")`. Bell stores the first local observation time for each alias and result.

Bell requires the expected environment, an MRA `responseId`, a matching top-level `requestId`, and exactly one `fiscalisedInvoices` row with the matching `invoiceIdentifier`. A successful row must have a UUID and QR value. A failed row must have empty or absent values for both and a compatible failed response status. An unmatched or contradictory response produces no notification.

Only the alias and one of two labels, **Invoice fiscalised** or **Invoice fiscalisation failed**, enter the archive with the local observation time. Identity of the supplying organization rests on the operator obtaining the receipt from its own EBS. The published receipt fields support correlation. Bell does not cryptographically authenticate a saved JSON file. [MRA response fields and examples](https://www.mra.mu/download/InvoicingRegulations.pdf)

MRA publishes a list of EBS solution providers. EBS Mauritius, for example, publishes a hosted integration API with its own queue and callbacks. Availability of this API documentation does not establish an open-source license for the implementation. [MRA provider list](https://mra.mu/index.php/e-invoicing) · [Provider API](https://www.ebsinvoicing.com/mu/developer)

Local verification used synthetic responses for both outcomes. No taxpayer credentials or original invoices are required for the fixture checks.
