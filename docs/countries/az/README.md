# Azerbaijan · Check a payment institution’s licence

The Central Bank of Azerbaijan publishes the licences it has issued and revoked for payment institutions. A compliance officer can look up their institution’s dated entry. A customer can check the same public record without an account. A historical issue date alone does not establish that the licence is still in force today. [Central Bank payment institutions register](https://www.cbar.az/page-854/payment-institutions?language=en)

## Read one dated event

1. Open the English register and download **Details**. On the **Payment institutions** worksheet, find the exact legal name, licence number and **date of issue** or **revocation date**. Compare the legal name with the institution’s card on the page or with the separate list of institutions whose licences have been revoked. Only the workbook gives the revocation date. [Central Bank register and workbook](https://www.cbar.az/page-854/payment-institutions?language=en)
2. In a private UTF-8 JSON file outside Git, use `issued|licence number|legal name` or `revoked|licence number|legal name` to discover the published date. To check a known date or archive the observation, map your local alias to `issued|licence number|legal name|YYYY-MM-DD` or `revoked|licence number|legal name|YYYY-MM-DD`. Use the date of the selected event and copy the legal form and spelling from the workbook. Spaces and curly double quotes are normalized. This example uses invented values.

   ```json
   {"az":{"my-licence":"issued|ÖT-999|\"Fictional Payment Institution\" LLC|2024-01-06"}}
   ```

3. Install `beautifulsoup4` and `openpyxl` in the Python environment running Core. Start Core, select **Azerbaijan**, choose the alias, then click **Check status**.

   ```console
   python serve.py --plugin plugins/az.json --status-config "<private cases.json>"
   ```

   Core downloads the public English page and its linked official XLSX. The number, entity and local alias stay on your machine. For issuance on a listed card, the number and issue date must agree with the workbook. For a revoked licence the name must appear in the separate revoked list and the workbook must uniquely match the institution and number. A revocation read requires an unambiguous four-digit-year date in the revocation column. Conflicting spellings, repeated matches, a two-digit year or an annotated revocation date require manual review. A selected issuance on a revoked licence still reports its historical issue date.

4. To archive the first observation for an organization, include the confirmed date in your alias map, restart Core and run Bell from its checkout. Each dated event has its own local alias and database. Repeating the command keeps the original observation time.

   ```console
   python bell.py --public-case az --reference my-licence --organization local-office --environment prod --db "<private office.sqlite>" --output "<private feed.json>"
   ```

5. Restart Core with the same map and `--bell-feed "<private feed.json>"`. Through the read-only MCP server, call `get_provider_status(country="az", alias="my-licence")` for a fresh read or `list_notifications(country="az", reference="my-licence")` for the saved observation. The regulator supplies `licence_issue_date` or `licence_revocation_date`. Bell records its own UTC `observed_at`. Two different public licences were checked end to end, one issuance and one revocation.

## Direct access and operator checks

The Central Bank says a payment institution is a legal entity that can provide the covered payment services once licensed under Article 48.1. The free public register and downloadable workbook let people compare the entries directly. The reviewed material does not identify an independent open-source client, a reusable licence for the register software or its contents, or an applicant-facing TEST API. [Central Bank register and statutory scope](https://www.cbar.az/page-854/payment-institutions?language=en)

An authorized licensing or compliance representative of the institution can compare its own licence and decision against the register, the chosen date in Core and the local Bell observation. To check filing, receipt or private delivery, use the institution’s original application records and correspondence with the Central Bank. Record locally which channel delivered the decision and when, if the correspondence gives a timestamp. This operator check is deferred.

## Electronic invoices

A taxpayer can use the State Tax Service’s free **eFP** program to prepare invoices offline. The service describes signing the package, accessing the Internet Tax Office with an enhanced electronic signature and uploading the signed `adoc` or `edoc` using **Paket göndər**. On upload the system assigns a unique series and number and sends the invoice to the counterparty’s electronic mailbox. The ministry links file formats and examples. A source-code licence for eFP, a third-party status API and an acknowledgement proving the recipient opened or accepted the invoice were not established. [State Tax Service · electronic invoices and free software](https://www.taxes.gov.az/az/page/elektron-qaime-faktura)

An authorized taxpayer or invoicing employee with an existing legitimate exchange can compare the assigned series and number on their copy with the counterparty mailbox entry. An appropriately authorized recipient can separately check whether its mailbox records acceptance and a timestamp. Keep the package, receipt, mailbox details and signatures local. This operator check is deferred.
