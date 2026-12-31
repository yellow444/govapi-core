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

## Read a public GeBIZ tender result

The Ministry of Finance publishes the **Government Procurement via GeBIZ** dataset on data.gov.sg. This read is independent of InvoiceNow: it returns public procurement rows, not an invoice response or applicant case status. The dataset includes a tender number, agency, award date, source result label, supplier name and award amount. Core requests those fields and the tender description. Each row has an `awarded_amt` decimal string and `currency` set to `SGD`. A missing value is null. Core keeps each amount with its published `supplier_name` and `tender_description`. [Dataset](https://data.gov.sg/datasets/d_acde1106003906a75c3fa052592f2fcb/view) · [documented search/filter API](https://guide.data.gov.sg/developer-guide/dataset-apis/search-and-filter-within-dataset)

1. Put the exact `tender_no` from a public GeBIZ result in a local status configuration outside the checkout. Use a neutral alias. No credentials are required by this reader.

   ```json
   {"sg":{"my-tender":"<exact tender_no>"}}
   ```

2. Start Core with the Singapore manifest and this file. To keep an existing InvoiceNow feed, retain its `--bell-feed` option too.

   ```sh
   python serve.py --plugin plugins/sg.json --status-config "/absolute/private/status.json"
   ```

3. In the Core interface choose **Singapore → GeBIZ published tender result**, then select `my-tender` and choose **Check status**. An MCP client can call `get_provider_status(country="sg", alias="my-tender")`.

Core returns every matching row up to the documented bounded result limit and preserves the exact result labels. It rejects a mismatched tender number and incomplete results; it never classifies an unknown source label. A tender may have several supplier or item rows, so one tender number does not mean one award row. The displayed `Award Date` is the dataset's award date, separate from the local read time and the dataset's catalog refresh time. A missing row means “No matching row in this dataset,” not that an award is absent elsewhere. These public rows do not establish notice publication date, contract signature, performance, payment or delivery to a supplier. A separate Bell check records the result history.

The dataset is made available under the [Singapore Open Data Licence](https://developers.data.gov.sg/open-data-licence), which requires source and licence attribution and does not grant rights over personal data. Core displays that attribution with the source record. A supplier-specific match should be checked against the supplier's own organization records. Keep the local archive private if it contains personal data.

On 2026-12-01 at 19:32:53 UTC, a local Core source checkout read the documented public sample through MCP stdio. One matching row returned the exact result label **Awarded to Suppliers** and the source award-date string `6/9/2021`. The optional catalogue refresh timestamp was unavailable; the read time, official source and licence attribution were present, and the events list was empty. This was a public snapshot read, not a provider TEST session or release workflow, and it establishes no contract signature, performance, payment, supplier notification, delivery or receipt. No raw response was retained.

## Track GeBIZ changes with Bell

For an agency or supplier search, use a separate alias for each exact published name. `agency:ACRA` expands to `Accounting And Corporate Regulatory Authority`.

```json
{"sg":{"office":"agency:ACRA","vendor":"supplier:ALPHA ZETTA PTE. LTD."}}
```

Core and MCP return the filter, distinct tender count and all matching rows with `tender_no` and dataset `row_id`. The same 100 row limit applies. A supplier search includes only that supplier's rows. Use the command below with the chosen alias and a separate archive. After the baseline, notifications include `changes.new_tenders`, added and removed rows and changed fields with old and new values. The dataset may reassign row IDs on refresh. In that case a row can appear as removed and added. Empty results preserve the archive.

With Core running, map `my-tender` to an exact tender number. Use a separate database and export for each tender and for InvoiceNow.

```sh
python bell.py --public-case sg --reference my-tender --environment prod --organization office --db /private/tender.sqlite --output /private/tender.json
```

The first successful check records a baseline. Repeat the command to detect changes in the result labels, award dates, agencies, suppliers, descriptions, amounts and row count, including repeated rows. Row order and refresh time do not trigger events. Empty or incomplete results leave the archive intact. Restart Core with the same configuration and `--bell-feed /private/tender.json`. Call `list_notifications(country="sg", reference="my-tender")` to see each observation's rows. Upgrade Bell before Core. Older observations retain their original fields. The first enriched observation establishes a baseline for newly available fields. A later change to the supplier attached to an amount creates an observation even if totals stay the same.

On December 27, 2026, two checks per tender produced one observation each. `ACR000ETT21000001` returned one row with **Awarded to Suppliers** and `6/9/2021`. `BCA000ETT26000003` returned 15 rows with **Awarded by Items** and `30/3/2026`. Dates retain the published format. Source data from the Ministry of Finance via [data.gov.sg](https://data.gov.sg/datasets/d_acde1106003906a75c3fa052592f2fcb/view) under the [Singapore Open Data Licence](https://developers.data.gov.sg/open-data-licence).
