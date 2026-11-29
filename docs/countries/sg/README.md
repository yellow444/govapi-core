# Singapore · Government invoice responses

A supplier registered to receive Invoice Response documents on InvoiceNow can receive status updates from the Accountant-General's Department (AGD) or a participating public agency. Bell reads the supplier's saved response to one commercial invoice. The supplier's accredited access point handles network delivery. Vendors@Gov also offers human status lookup. [AGD vendor guide](https://www.vendors.gov.sg/doc/Guide-E-invoice_Submission_via_InvoiceNow_User_Guide.pdf) · [Technical guide, pages 13–16](https://www.vendors.gov.sg/doc/Guide-E-invoice_Submission_via_InvoiceNow_Technical.pdf)

1. Ask your InvoiceNow operator for the original UBL `ApplicationResponse` XML and the matching invoice. Use a response that arrived through your trusted supplier channel. For an AGD test invoice, follow the technical guide's dedicated test routing and example vendor details. AGD describes an IP or RE response for its validation test. Production invoices can also receive AB or PD. GovAPI has exercised this importer with local fixtures. Provider confirmation requires a participating supplier.
2. Create a mapping outside both checkouts. Choose a lasting neutral alias. Take the buyer and supplier endpoint scheme and value from the original invoice. Enter each as `scheme:value`. Use the original invoice date in ISO format, and set the environment to match the actual channel.

   ```json
   {
     "country": "sg",
     "organization": "sample-office",
     "environment": "test",
     "references": {
       "pilot-invoice": {
         "buyer_endpoint": "<buyer scheme>:<buyer value>",
         "supplier_endpoint": "<supplier scheme>:<supplier value>",
         "invoice_number": "<original invoice number>",
         "invoice_date": "<YYYY-MM-DD>"
       }
     }
   }
   ```

3. From Bell, import one response. Substitute absolute local paths. The importer checks both Peppol profile identifiers, both endpoint schemes and values, the invoice number, issue date and commercial invoice type (380). An unrelated document, credit note or unknown status fails the import. Notes, payment references, amounts and party details stay in the original XML. [Singapore T111 syntax](https://www.peppolguide.sg/additional-edocs/syntax/InvoiceResponse/) · [Referenced invoice fields](https://www.peppolguide.sg/additional-edocs/syntax/InvoiceResponse/cac-DocumentResponse/cac-DocumentReference/)

   ```shell
   python receipt_snapshot.py --config "<mapping.json>" --reference pilot-invoice --input "<response.xml>" | python bell.py --input - --db "<singapore.db>" --output "<singapore.json>"
   ```

4. Start Core with `python serve.py --plugin plugins/sg.json --bell-feed "<singapore.json>"`. Select **Singapore** and open **Notifications**. A bot can call `list_notifications(country="sg", reference="pilot-invoice")`. Reimporting the same state keeps its first local observation time. Import order can differ from invoice processing order.

| AGD code | Bell outcome | Meaning |
|---|---|---|
| AB | `invoice-received` | The access point received the invoice for validation. |
| IP | `invoice-processing` | Processing or agency review. On the AGD test route this can indicate that the invoice passed validation. |
| RE | `invoice-rejected` | The source rejected the invoice. Read the original XML locally for its reason. |
| PD | `invoice-paid` | The government buyer reports payment. |

The public Peppol specification supplies the message format. Connectivity and access-point pricing depend on the supplier's chosen solution. The operator can use Vendors@Gov or their existing InvoiceNow software directly. [AGD vendor portal](https://www.vendors.gov.sg/) · [Singapore Invoice Response profile](https://www.peppolguide.sg/additional-edocs/profiles/63-invoiceresponse/)
