# Nepal · Match a CBMS sale reporting receipt

An organization that reports sales to Nepal's Inland Revenue Department can use Bell to recover the result of a past reporting attempt from its own billing records. The CBMS sale endpoint returns a numeric code without echoing the invoice number. Bell pairs the code with the request in the same saved HTTP exchange, then checks the seller PAN, fiscal year and invoice number against an independent record. [IRD developer page](https://ird.gov.np/content/9052/cbmsapitechnicaldocumentfor/) · [CBMS API contract, sale reporting section](https://www.ird.gov.np/public/pdf/976029276.pdf)

| Response body on HTTP 200 | What the saved exchange records |
| --- | --- |
| JSON integer `200` | CBMS reported success for this sale reporting attempt. |
| JSON integer `101` | CBMS reported that the bill number already existed. The response gives no assurance that the previously reported amounts or other invoice details match. |

The contract documents sales and returns as separate write operations. This importer reads a saved **sale** exchange offline. It provides neither a current invoice status nor an IRD-signed receipt.

For an existing sale, IRD's issuer instructions separately document an authenticated CBMS External Portal route: **Reports → Sales Register Sync** lists sales invoices delivered to CBMS by API. The procedure gives `Response Code: 200` for successful bill/return delivery. These are intake and sync-presence signals; they do not establish tax assessment, an IRD-signed receipt, or a recipient notice. The route requires the taxpayer's own login; do not make a new filing to verify it. [IRD issuer instructions](https://ird.gov.np/public/pdf/1773880257.pdf)

## Import one organization's sale

1. From the sales ledger, record the three values exactly as submitted. From the billing profile used at the time, establish whether this sale used test or registered production credentials. Both profiles use the same URL. The response cannot attest the environment. If the profile is unknown, leave the exchange unimported.
2. Outside both Git checkouts, create a private mapping file. Replace every angle-bracket placeholder locally. Choose aliases that reveal no invoice or taxpayer details. Set `environment` to `test` or `prod` according to the source profile.

   ```json
   {
     "country": "np",
     "organization": "billing-team",
     "environment": "test",
     "references": {
       "my-bill": {
         "seller_pan": "<seller PAN from the independent billing record>",
         "fiscal_year": "<fiscal year exactly as submitted>",
         "invoice_number": "<invoice number from the sales ledger>"
       }
     }
   }
   ```

3. From the billing system's trusted outbound capture, save a local HAR containing exactly one `log.entries` item. Preserve the original HTTP request and response pairing. A standalone result, a manually paired request and response, or the response to a return cannot establish this match.

   | Keep locally | Required contents |
   | --- | --- |
   | `request.method`, `request.url` | `POST` and exactly `https://cbapi.ird.gov.np/api/bill` |
   | `request.postData.text` | Original JSON string with the three matching fields. Keep the source values and their string types. |
   | `response.status`, `response.content.text` | HTTP status 200 and the original JSON integer body. Preserve `response.content.encoding` if it is `base64`. |

   Remove credentials, cookies, headers, buyer details and amounts from the local copy before import. Keep the original private under your organization's normal records policy. Bell relies on the operator's trusted capture.

4. From the Bell directory, run the following command with private paths outside the repositories.

   ```powershell
   python receipt_snapshot.py --config "<mapping.json>" --reference my-bill --input "<one-sale.har>" | python bell.py --input - --db "<private.sqlite>" --output "<feed.json>"
   ```

5. From Core, run `python serve.py --plugin plugins/np.json --bell-feed "<feed.json>"` and open the Nepal plugin. An MCP client attached to that Core can use `list_notifications(country="np", reference="my-bill")`. A repeat import of the same outcome keeps the first local observation time. Two different outcomes for the same alias produce two rows. The archive contains the aliases, normalized outcome and local time. Its `environment` is `test` or `prod`, accompanied by `environment_source: "operator-declared"`. [MCP setup](../../../MCP.md)

For a local self-check from Bell, run `python -m unittest discover -s tests -p test_nepal_receipt.py`. The example generates its invoice data at runtime and works offline.
