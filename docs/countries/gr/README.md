# Greece · Confirm one transmitted invoice in myDATA development

The Independent Authority for Public Revenue (AADE) assigns a MARK to a transmitted invoice. An ERP user can confirm that the invoice is available in its development account using `RequestTransmittedDocs`. Core reports **Transmitted invoice present**. This observation has no payment, cancellation or delivery status attached. [AADE ERP v2.0.2, sections 4.2.7 and 6.2](https://www.aade.gr/sites/default/files/2026-09/myDATA%20API%20Documentation%20v2.0.2_official_erp_1.pdf)

1. Use AADE's test registration for an ERP user and obtain its development user ID and subscription key. Choose an invoice already transmitted under the same account and take the MARK assigned to that **invoice**. A cancellation, payment or classification can have its own MARK. [AADE test registration and specifications](https://aade.gr/en/mydata-electronic-books/mydata/test-environment)
2. Set `GOVAPI_GR_DEV_USER` and `GOVAPI_GR_DEV_SUBSCRIPTION_KEY` in the local Core process. Save a mapping outside the checkout and replace the placeholder with the invoice's positive numeric MARK.

   ```json
   {"gr":{"sample-invoice":"<existing-dev-invoice-mark>"}}
   ```

3. Run `python serve.py --plugin plugins/gr.json --status-config "<external-mapping.json>"`. Select **Greece** and check the alias, or use `get_provider_status(country="gr", alias="sample-invoice")` through MCP.
4. For target MARK *N*, Core sends one GET to AADE's fixed ERP development host, `mydataapidev.aade.gr/RequestTransmittedDocs`, with `mark=N-1` and `maxMark=N`. The lower bound is exclusive and the upper bound inclusive. Core reads the invoice's own MARK from the response and requires an exact match. An empty, partial, ambiguous or unrelated response makes the lookup unavailable. No pagination or delegate VAT-number filter is used. Invoice content and tax identifiers stay outside the UI and MCP result. [Technical contract and published XSDs](https://www.aade.gr/en/mydata/technical-specifications-versions-mydata)

**Evidence and free alternatives.** The retrieval range and development host are documented by AADE. Synthetic fixtures exercised the exact-match and mismatch paths through Core and MCP. A provider-originated result requires an enrolled development user with an existing invoice MARK. AADE offers Timologio free to issuing businesses. Firebed publishes an MIT-licensed myDATA PHP client that includes transmitted-document retrieval. [Timologio](https://aade.gr/en/timologio) · [Firebed client](https://github.com/firebed/aade-mydata)
