# Jordan · JoFotara invoice submission receipt

Jordan's Income and Sales Tax Department documents one JSON response per invoice sent by an enrolled issuer to JoFotara. Bell can report an initial successful submission and the distinct acknowledgement that JoFotara had already received that invoice. The national submission endpoint is an issuing operation. This connector reads only the issuer's saved HTTP exchange, using the locally recorded response as its evidence. [ISTD device-linking guide](https://www.istd.gov.jo/ebv4.0/root_storage/en/eb_list_page/procedure_manual_for_linking_to_the_jordanian_national_electronic_invoicing_system.pdf) · [ISTD technical guide, pp. 96–100](https://istd.gov.jo/ebv4.0/root_storage/ar/eb_list_page/%D8%A7%D9%84%D8%AF%D9%84%D9%8A%D9%84_%D8%A7%D9%84%D8%AA%D9%82%D9%86%D9%8A_%D9%84%D9%84%D8%B1%D8%A8%D8%B7_%D9%85%D8%B9_%D9%86%D8%B8%D8%A7%D9%85_%D8%A7%D9%84%D9%81%D9%88%D8%AA%D8%B1%D8%A9_%D8%A7%D9%84%D9%88%D8%B7%D9%86%D9%8A.pdf)

1. Retrieve the original UBL invoice from the issuer's billing system. Take its document number (`cbc:ID`) and invoice UUID (`cbc:UUID`) from the invoice root.
2. Export the single existing transaction to `https://backend.jofotara.gov.jo/core/invoices/` as a local HAR. Retain one `log.entries` item with `request.method`, `request.url`, `response.status`, and `response.content.text` (and its `encoding` if base64). Omit authorization headers, cookies and the request body. Keep the HAR outside Git since the response can carry the signed invoice and QR.
3. In a private file outside both checkouts, map the original two identifiers under a neutral alias. Use `prod` for the documented national service.

   ```json
   {
     "country": "jo", "organization": "pilot-org", "environment": "prod",
     "references": {"my-invoice": {"invoice_number": "<original UBL document number>", "invoice_uuid": "<original UBL invoice UUID>"}}
   }
   ```

4. Import the exchange from the Bell checkout and start Core from the Core checkout.

   ```sh
   python receipt_snapshot.py --config "<mapping.json>" --reference my-invoice --input "<jofotara.har>" | python bell.py --input - --db "<bell.db>" --output "<jordan.json>"
   python serve.py --plugin plugins/jo.json --bell-feed "<jordan.json>"
   ```

5. Open **Jordan → Notifications**. The importer matches `EINV_NUM` and `EINV_INV_UUID`. It requires a passing `EINV_RESULTS`, an empty error list and a nonempty base64 QR. `SUBMITTED` gives **Invoice submitted to JoFotara**. `ALREADY_SUBMITTED` gives **Invoice previously submitted to JoFotara**. The guide's rejection example omits both correlation values, so it produces no event. A later cancellation, payment or current status requires separate evidence.

**Existing integration.** An independent MIT-licensed PHP SDK already supports JoFotara. The authority provides the enrollment and device-linking guides. Access to the issuing API requires credentials from an enrolled entity. A separate public TEST endpoint has not been verified. [Public PHP SDK and license](https://github.com/jafar-albadarneh/jofotara) · [ISTD linking guide](https://www.istd.gov.jo/ebv4.0/root_storage/en/eb_list_page/procedure_manual_for_linking_to_the_jordanian_national_electronic_invoicing_system.pdf)

Verification used synthetic saved exchanges. Bell records only the alias, outcome and local observation time. The issuer's original response and signed document stay in its own records.
