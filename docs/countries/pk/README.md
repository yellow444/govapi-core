# Pakistan · FBR Digital Invoicing sandbox posting receipt

An enrolled taxpayer's licensed integrator can post a sandbox invoice to FBR. A successful posting issues an FBR invoice number and numbered lines. Bell imports the saved exchange for one invoice. The separate pre-submission validation operation returns validation results without issuing those numbers. For later changes, use the taxpayer's invoice dashboard. [FBR API v1.12, sections 4.1 and 4.2](https://download1.fbr.gov.pk/Docs/20257301172130815TechnicalDocumentationforDIAPIV1.12.pdf) · [PRAL user manual](https://dicrm.pral.com.pk/assets/docs/Manuals/Digital%20Invoicing%20User%20Manual%20-%20v1.6.pdf)

1. In the billing system, locate one existing successful sandbox posting. Independently obtain the **FBR invoice number** from the taxpayer's sandbox record for that sale and the line count from the original invoice. The seller's own invoice number and the FBR-assigned number serve different purposes.
2. Export the one HTTP exchange as a local HAR file. A minimized HAR needs only `log.entries` with a single entry, its `request.method` and `request.url`, and `response.status` and `response.content.text` containing the original JSON response. Preserve `response.content.encoding` if the HAR stores the body as base64. Omit authorization headers, cookies and request bodies. The supported URL is `https://gw.fbr.gov.pk/di_data/v1/di/postinvoicedata_sb`. The operator's trusted local record establishes the origin of this offline import.
3. Save a private mapping outside both checkouts. Replace the placeholder and set `item_count` to the number of lines actually submitted.

   ```json
   {
     "country": "pk", "organization": "pilot-org", "environment": "test",
     "references": {"my-invoice": {"fbr_invoice_number": "<FBR number from the sandbox record>", "item_count": 1}}
   }
   ```

4. In the Bell checkout, import the receipt. Then start Core from the Core checkout.

   ```sh
   python receipt_snapshot.py --config "<mapping.json>" --reference my-invoice --input "<posting.har>" | python bell.py --input - --db "<bell.db>" --output "<pakistan.json>"
   python serve.py --plugin plugins/pk.json --bell-feed "<pakistan.json>"
   ```

5. Open **Pakistan → Notifications**. **FBR invoice number issued** means the saved posting returned the expected `invoiceNumber`, overall `00` / `Valid`, and a valid `invoiceNo` for every numbered line. An invalid or partial result produces no event. The timestamp records when Bell observed the saved receipt.

**Free integration already exists.** Pakistan Revenue Automation (PRAL) provides licensed integration to registered persons free of charge on demand. The official integration workflow includes sandbox testing. Independent developers also publish an MIT-licensed Laravel client for the FBR DI API. [FBR FAQ, questions 6–12](https://www.fbr.gov.pk/faqs/173967/173969) · [FBR onboarding manual](https://download1.fbr.gov.pk/Docs/20256251162757102DIUserManualV1.4.pdf) · [Public Laravel client and license](https://github.com/inaat/fbr-digital-invoicing)

Verification used synthetic saved exchanges. The import reads local files only.
