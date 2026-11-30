# Rwanda · Match an EBM normal-sale receipt from a Test VSDC

A taxpayer's Certified Invoicing System (CIS) uses the Virtual Sales Data Controller (VSDC) installed on the operator's web server. Core can match a retained normal-sale exchange to an independently printed receipt. It reports the device's receipt-issue time and labels TEST as the operator's declaration. Bell records when one organization first observes that evidence. The issuer can use this workflow while reconciling a sale or reviewing an ERP integration.

## Prepare the evidence

1. Use the same taxpayer's RRA-approved **Test VSDC** and its corresponding CIS. Confirm the installed middleware's environment with the operator. Select an existing synthetic **normal sale** whose receipt counter carries the label **NS**. The VSDC API specifies test and production installations of the same locally deployed WAR. Initialization registers the taxpayer, branch and equipment. The local URL used by the CIS does not establish the environment. [RRA integration and eligibility](https://www.rra.gov.rw/en/about-ebm) · [VSDC specification v1.0.5, sections 1–3](https://www.rra.gov.rw/fileadmin/user_upload/VSDC_SPECIFICATION_DOCUMENT_v1.0.5_okay.pdf)

2. From the CIS's original transaction journal, retain the raw UTF-8 JSON **request body** and **response body** belonging to the same `POST /trnsSales/saveSales`. The request contains the taxpayer's TIN, branch, CIS invoice number, sale type, item list and total. A successful response supplies two device counters, the SDC ID, machine registration code, internal data, receipt signature and receipt publication clock. The response omits the CIS invoice number, TIN and amount. The public specification's examples illustrate the schema. An operator needs their own matching documents for a case read. [Sale transaction, section 3.3.6.1](https://www.rra.gov.rw/fileadmin/user_upload/VSDC_SPECIFICATION_DOCUMENT_v1.0.5_okay.pdf)

3. Independently obtain the **original printed normal-sale receipt**. Read the seller's TIN, the receipt number in the **CIS** portion, total RWF, machine registration code (MRC), and the counter with the **NS** suffix in the **SDC** portion. Scan its QR in plain-text mode and save the exact result. The RRA print specification defines a sequence of six fields consisting of the day, time, SDC identifier, SDC receipt number, internal data and signature. The reader supports the fourth field as the current counter, or current/total. The separate printed A/B counter must always match both device counters. Keep the paper or original PDF available for review. [CIS receipt specification, sections 7.24–7.25 and 13](https://www.rra.gov.rw/fileadmin/user_upload/CIS_for_VSDC_technical_Specifications_New.pdf)

4. Enter the independently read paper fields into a **third** private UTF-8 JSON file. Creating this file from the VSDC reply would remove the independent check. Keep the original request and response bodies unchanged.

   ```json
   {
     "seller_tin": "<TIN on the printed receipt>",
     "cis_invoice_number": "<CIS receipt number in decimal>",
     "total_rwf": "<printed total without grouping separators>",
     "mrc": "<printed machine registration code>",
     "receipt_counter": "<current>/<total> NS",
     "qr_text": "<decoded QR text including its five # separators>",
     "environment": "test"
   }
   ```

5. In a private directory outside any Git checkout, keep a copy of each JSON file named **its lowercase SHA-256 plus `.json`**. Hash the original bytes, including any newline. Save references in a separate private Core configuration. In PowerShell, the following example creates the three content-addressed copies and prints the reference string. Run it from the private directory containing the three original filenames.

   ```powershell
   $receiptFiles = 'request.json', 'response.json', 'printed.json'
   $receiptHashes = foreach ($receiptFile in $receiptFiles) {
     $digest = (Get-FileHash -Algorithm SHA256 -LiteralPath $receiptFile).Hash.ToLowerInvariant()
     Copy-Item -LiteralPath $receiptFile -Destination ($digest + '.json')
     $digest
   }
   $receiptHashes -join '|'
   ```

   ```json
   {"rw":{"my-receipt":"<request SHA-256>|<response SHA-256>|<printed fields SHA-256>"}}
   ```

## Read the receipt and its first observation

1. Set `GOVAPI_RW_RECEIPT_DIR` to the private directory, `GOVAPI_RW_TIN` to the issuer's nine-digit TIN, and `GOVAPI_RW_BRANCH` to the two-digit branch from its authorized installation. Start Core with `python serve.py --plugin plugins/rw.json --status-config "/absolute/private/status.json"`. Select **Rwanda → my-receipt → Check status**. Core compares the original inputs with the declared issuer/branch, totals, counters, transaction type, device identity and printed QR. It reads `vsdcRcptPbctDate` as the clock printed by the device and preserves the absence of an offset.

2. In Bell's checkout, run the following command twice. Use the same organization, database and output path. The second read keeps the first observation. The archive pins the selected document digests, taxpayer and branch.

   ```sh
   python bell.py --provider-events rw --reference my-receipt --environment test --organization local-office --db "/absolute/private/bell.sqlite" --output "/absolute/private/feed.json"
   ```

3. Restart Core with the same arguments plus `--bell-feed "/absolute/private/feed.json"`. In Core or a bot, use `get_provider_status(country="rw", alias="my-receipt")` and `list_notifications(country="rw", reference="my-receipt")`. The status reports `receipt_issued_local`. Bell adds `observed_at` in UTC. The identifiers, QR, receipt signature, buyer information and amount stay in the operator's files.

## What the result establishes

The saved evidence shows a device-issued normal-sale receipt that matches the printed sale. Core compares the signature text visible in both sources. It lacks the authority's signing keys. RRA documents that a VSDC can issue receipts temporarily while offline, so independent evidence from the taxpayer's RRA account is required to establish central synchronization. Buyer delivery also requires its own evidence. The adapter reads locally and sends no sale, refund or initialization request. [Operating rules, section 2.2](https://www.rra.gov.rw/fileadmin/user_upload/VSDC_SPECIFICATION_DOCUMENT_v1.0.5_okay.pdf)

The two official technical specifications were accessible over HTTPS. A synthetic exchange and separately prepared printed fields exercised Core, Bell and the installed read-only MCP. A credentialed VSDC session and an operator-held original remain for independent acceptance. An authorized test taxpayer's CIS operator should identify an existing normal sale in its Test VSDC, collect the two original JSON bodies and the printed QR, then complete the steps above. Expect one matched device time and one persistent observation. Compare any claimed synchronization or actual buyer delivery separately in the originating systems.

## Existing software and access

RRA offers EBM for desktop, Android and a web portal. Its published EBM v2 client requirements state that RRA supplies, installs and trains users on the client free of charge. An organization integrating its own CIS needs RRA approval. RRA's public specifications and installation materials do not establish a source-code licence for its WAR. [Official EBM options](https://www.rra.gov.rw/en/ebm-electronic-billing-machine/request-and-install-ebm) · [RRA client costs](https://www.rra.gov.rw/fileadmin/user_upload/ebmv2__requirements_for_ebm_v2.pdf)

An independent MIT-licensed Python SDK publishes its Rwanda EBM integration code. A commercial Odoo connector also offers VSDC sales and printable receipts. GovAPI's Apache-2.0 licence covers its local reader. The taxpayer retains control of the original fiscal records. [Public Python SDK](https://github.com/paybillrw/rra-ebm-python-sdk) · [Odoo connector](https://apps.odoo.com/apps/modules/19.0/aminitech_rra_invoice) · [GovAPI licence](../../../LICENSE)
