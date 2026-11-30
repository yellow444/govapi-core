# Hungary · NAV Online Invoice TEST

A taxpayer can follow one outgoing v3 invoice report in the NAV TEST system. Core matches the transaction, item index, supplier and exact original XML. The optional sender files one synthetic `CREATE` report. Bell records when one organization first observes each processing state. [NAV English interface specification](https://github.com/nav-gov-hu/Online-Invoice/tree/master/docs/API%20docs/en) · [NAV API schema](https://github.com/nav-gov-hu/Online-Invoice/blob/master/src/schemas/nav/gov/hu/OSA/invoiceApi.xsd)

## Read an existing report

1. The taxpayer’s **primary user** creates the technical user in NAV TEST, grants the appropriate access to the taxpayer’s submitted invoice data and generates the technical keys. Use a technical user with access to the selected report. The TEST environment has its own registration and keys. [NAV TEST portal](https://onlineszamla-test.nav.gov.hu/) · [Registration](https://nav.gov.hu/print/Elethelyzetek-adozasa/vallalkozas/Regisztracio-az-Online-Szamla-rendszerben)
2. Set the technical user’s `GOVAPI_HU_LOGIN`, `GOVAPI_HU_PASSWORD`, `GOVAPI_HU_SIGNING_KEY` and the issuer’s eight-digit `GOVAPI_HU_TAX_NUMBER` in the local Core process environment. Set `GOVAPI_HU_SOFTWARE_ID` to the integration’s 18-character NAV software identifier. Set `GOVAPI_HU_DEVELOPER_NAME` and `GOVAPI_HU_DEVELOPER_CONTACT` to its responsible developer. The adapter uses the fixed TEST host `api-test.onlineszamla.nav.gov.hu`.
3. Find the transaction ID, the index of the report within that transaction (1–100) and the **original uncompressed invoice XML bytes**. Calculate their SHA-256, keeping the original encoding and line endings. In PowerShell, use `(Get-FileHash -Algorithm SHA256 -LiteralPath <invoice.xml>).Hash.ToLowerInvariant()`. In a private status configuration outside Git, enter `{"hu":{"my-report":"<transaction>|<index>|<64 lowercase SHA-256 characters>"}}`. A plain transaction ID continues to return a count per state across all items.
4. Start `python serve.py --plugin plugins/hu.json --status-config <local-config>`. Select **Hungary** → **my-report** → **Check status**. An MCP client connected to this Core can call `get_provider_status(country="hu", alias="my-report")`. The selected lookup requests the original from NAV, checks the response’s request ID, then verifies the unique index, the original bytes and the issuing taxpayer before returning the state. Compressed, batch and annulment records are outside this reader. A missing original or ambiguous index produces no observation. [Official status request](https://github.com/nav-gov-hu/Online-Invoice/blob/master/sample/API%20sample/queryTransactionStatus.xml)

| NAV state | What the operator can conclude |
| --- | --- |
| `RECEIVED` | NAV received the report for the chosen index. |
| `PROCESSING` | Processing has started. |
| `SAVED` | NAV saved the report and processing continues. |
| `DONE` | Processing finished. NAV can also return business validation messages, which the operator can review in NAV. |
| `ABORTED` | Processing failed. Review the validation details in NAV. |

## Submit one synthetic report

1. Use an authorized TEST issuer and a separate controlled domestic TEST buyer. Give the technical user access to report the invoice. Set `GOVAPI_HU_TEST_BUYER` to the buyer’s eight-digit TEST taxpayer number and `GOVAPI_HU_EXCHANGE_KEY` to the technical user’s 16-character replacement key. Install `cryptography` into the Python environment used to run Core. The sender uses it to decrypt the NAV exchange token.
2. Create a private directory outside all Git checkouts and restrict access to the operator. Prepare `invoice.xml` as one schema-valid NAV v3 `InvoiceData` document with fictional contents, up to 512 KiB. Use an ordinary domestic `NORMAL` invoice with invoice lines, `completenessIndicator=false`, the configured supplier and buyer, and a new number beginning with `GOVAPI-TEST-` followed by 1–38 uppercase letters, digits or hyphens. Validate the prepared report with NAV’s data schema. [Official invoice examples](https://github.com/nav-gov-hu/Online-Invoice/tree/master/sample/Data%20sample) · [Invoice data schema](https://github.com/nav-gov-hu/Online-Invoice/blob/master/src/schemas/nav/gov/hu/OSA/invoiceData.xsd)
3. Start `python serve.py --plugin plugins/hu.json --nav-test-dir <private-directory>`. Review the prepared file locally, select **Hungary** → **Submit one TEST report** and confirm. Core obtains a token, reserves the attempt in the local `nav-test.sqlite3`, and calls `manageInvoice` with exactly one `CREATE` at index 1. Select **my-nav-test-report** → **Check status** after NAV assigns a transaction. An intermediate processing result may take time to become available.
4. Preserve the original file and its journal together. A second click, concurrent request or restart reuses the recorded attempt. **Outcome unconfirmed** means the POST may have reached NAV. Keep the journal and reconcile in the taxpayer’s TEST records. NAV describes looking up recent transactions after five minutes and requesting their original payloads in section 1.9.2 of its interface specification. An authorized operator can configure the recovered transaction under **Read an existing report** once the original and index match. [NAV interface specification](https://github.com/nav-gov-hu/Online-Invoice/tree/master/docs/API%20docs/en)

## Observe the report in Bell

From the Bell checkout, while Core is running, execute the following with a private database and export. Replace the local port and choose an organization alias. Use `my-report` instead of `my-nav-test-report` to follow an existing individually selected report.

```text
python bell.py --provider-events hu --environment test --organization my-office --reference my-nav-test-report --core-port <port> --db <private-db> --output <private-feed.json>
```

Bell pins the database to the organization and invoice item. Poll again to observe later states. A repeated state preserves its first local timestamp. Restart Core with the same alias configuration or pilot directory and add `--bell-feed <private-feed.json>`. Use `list_notifications(country="hu", reference="my-nav-test-report")` to read the archive through MCP. The NAV status response supplies no per-item processing time. `observed_at` is the time Bell saw that state and implies no buyer delivery.

## Evidence and other tools

The local integration exercise validated a synthetic original and all three operations’ request/response XML against NAV’s v3 and NTCA common schemas. Chromium exercised cancel, confirm, a repeated click and a status refresh. The fixture received one token request and one report submission. Bell imported `DONE` once across two polls. After a Core restart, the installed MCP returned `DONE` and one archived observation. Separate tests covered an uncertain POST, simultaneous attempts, a restart and mismatched originals. Independent NAV TEST verification remains deferred to a taxpayer’s authorized operator with a technical user. Compare the returned index, original and state in NAV. Keep credentials, parties, XML, request/transaction IDs, journal and archive local.

NAV provides its free Online Invoicing Program and publishes interface documentation, schemas, examples and a test-tool repository. The published contract repository describes the integration interface. [NAV free application terms](https://nav.gov.hu/pfile/file?path=%2Ffooter-tartalmak%2FOnline_Szamlazo_Program_ASZF_EN.pdf1) · [Official repository](https://github.com/nav-gov-hu/Online-Invoice) · [Official test tool](https://github.com/nav-gov-hu/Online-Invoice-Test-Tool)

Independent public options include an MIT-licensed PHP client and an existing self-hostable NAV MCP server whose README identifies the MIT license. The MCP server documents `query_transaction_status`, `manage_invoice` and `submit_and_wait` and requires a NAV technical user for provider access. [PHP client](https://github.com/pzs/nav-online-invoice) · [NAV Online Invoice MCP](https://github.com/Szotasz/nav-online-invoice-mcp)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
