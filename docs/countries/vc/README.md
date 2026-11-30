# Saint Vincent and the Grenadines

## Check a domestic insurer's licence class

The Financial Services Authority (FSA) publishes an annual notice naming the domestic insurers licensed for motor and general insurance and for long-term insurance. Anyone can read it for free. Core matches the company and class, then returns both dates in the notice. A separate Entity Name Search covers incorporation and registered entities. [FSA insurance register](https://fsasvg.com/licensed-insurance-and-pension-plans-2/) · [Entity Name Search](https://fsasvg.com/entity-name-search/)

1. Open the notice and find the legal name under **Motor & General Insurance Companies** or **Long Term Insurance Companies**. Use `general` for the first table and `long-term` for the second. Preserve the company's spelling, capitalization and punctuation.
2. Save a local JSON file outside both repositories. Replace the placeholder with the exact legal name. The UI and MCP use the alias.

   ```json
   {"vc": {"my-insurer": "general|COMPANY NAME FROM THE REGISTER"}}
   ```

3. From the Core checkout, run the command below. Select Saint Vincent and the Grenadines and check `my-insurer`. Each lookup reads the FSA register over HTTPS. A missing or ambiguous row produces a lookup error. Absence alone gives no evidence of refusal or cancellation.

   ```sh
   python serve.py --plugin plugins/vc.json --status-config ../local/vc.json --port 8765
   ```

4. From the Bell checkout, run the command below. Use the same company, class, alias and organization for this database. Each newly observed licence year adds one item. A repeat adds zero.

   ```sh
   python bell.py --public-case vc --reference my-insurer --organization my-office --environment prod --core-port 8765 --db ../local/vc.db --output ../local/vc-feed.json
   ```

5. Restart Core with `--bell-feed ../local/vc-feed.json` appended to the command above. Point the installed MCP at the same Core port and call `get_provider_status(country="vc", alias="my-insurer")` and `list_notifications(country="vc", reference="my-insurer")`. Both expose `licence_period_start` and `licence_period_end`. Bell's `observed_at` records when the local installation first read that entry.

The public result establishes a licence class for the printed term. Individual decision dates, application stages and delivery receipts require separate evidence. The FSA publishes requirements for establishing an insurance company and questionnaires for company officials. An application submission or renewal-tracking API remains unverified. [FSA forms and applications](https://fsasvg.com/forms-and-applications/)

**Verification.** Two distinct companies in the live 2026 edition matched, one in each class. The Core browser UI and installed stdio MCP returned 1 January through 31 December 2026 in both cases. Each Bell database imported one item, then zero on repeat. Both archives opened after restart. Reassigning an alias to the other company and class failed. Synthetic tests cover successive licence years and rejection of duplicate rows, wrong classes and inconsistent terms.

**Deferred operator check.** An authorized officer of a domestic insurer can compare the exact legal name, class and period in their own FSA correspondence with the public table and the local Core result. Keep the edition, UTC observation and evidence locally. Check any date of service against the actual private correspondence.

## Free alternatives and source code

The FSA offers free manual lookup. A reusable licence for its register software was not verified. Insurers Global independently publishes this country's directory, a free JSON API and a hosted MCP. Its terms grant CC BY 4.0 for directory data and MIT for website code. The reviewed materials did not identify a source repository for the hosted MCP backend. [Country directory](https://insurers.global/insights/licensed-insurance-companies-saint-vincent-and-the-grenadines-2026/) · [Agent tools](https://insurers.global/ai/) · [Publisher terms](https://insurers.global/terms/)

## Customs cargo manifest and ASYCUDA UAT

Customs lists the SVG cargo manifest and bill-of-lading schemas, `Awmds-SVG.xsd` and `Awbolds-SVG.xsd`, plus sample XML for full cargo and degroupage. Its UAT link is a Java Web Start launch descriptor. The public source verifies the names and links. The returned UAT receipt format and availability of a one-manifest status lookup remain unverified. GovAPI made no customs submission. [XML and XSD integration](https://customs.gov.vc/xml-xsd-integration) · [ASYCUDA user authorization form](https://customs.gov.vc/downloads/asycuda-aw-user-reg.pdf)

**Deferred operator check.** A carrier or carrier's agent authorized by SVG Customs for manifest processing should confirm separate UAT entitlement and an allocated synthetic voyage. Validate the sample against the applicable SVG schema, then import it in the approved UAT client. Retain local validation and the actual provider reply separately. Match voyage and manifest references, any authority-assigned reference, status and provider timestamp to a subsequent lookup if offered. Brokers clearing a commercial consignment use a different declaration procedure. [Customs cargo procedures](https://customs.gov.vc/general-cargo.php)
