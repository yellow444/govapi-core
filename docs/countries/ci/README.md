# Côte d’Ivoire · Read one FNE TEST sales certification

The Direction Générale des Impôts (DGI) lets approved businesses certify sales invoices through the Facture Normalisée Électronique (FNE) API. Bell can match a previously saved successful TEST exchange to the issued invoice. The resulting observation records certification at that exchange. It gives no later payment or cancellation status. [DGI API procedure, pp. 6–12](https://www.dgi.gouv.ci/assets/documents/FNE-procedureapi.pdf)

1. The company's principal FNE administrator obtains API access after DGI validation. Use a trusted local export from that company's existing TEST billing integration. From the separately retained **issued invoice**, obtain the **seller NCC** (taxpayer number), **FNE reference** and **verification UUID** at the end of its QR URL. The verification UUID differs from the invoice object's own database ID. Copying all three values from the HAR would remove the independent comparison. [DGI onboarding and response fields](https://www.dgi.gouv.ci/assets/documents/FNE-procedureapi.pdf#page=7)
2. Export a HAR with exactly one entry. Retain the request's method, URL and JSON `postData.text` containing only `{"invoiceType":"sale"}`. Agricultural purchases share the certification URL. Keep the response's HTTP status and JSON in `content.text`, preserving `content.encoding` if base64. Strip headers, cookies, line items, contacts and billing data. Bell needs only response fields `ncc`, `reference`, `token`, and nested `invoice.reference`, `invoice.token`, `invoice.type`, `invoice.subtype`. Preserve any error fields.
3. Save a private mapping outside both checkouts with placeholders replaced, keeping the verification UUID in the lowercase canonical form printed in the QR.

   ```json
   {"country":"ci","organization":"test-seller","environment":"test","references":{"test-sale":{"seller_ncc":"<seller NCC>","fne_reference":"<issued invoice reference>","verification_uuid":"<QR verification UUID>"}}}
   ```

4. From Bell import the local HAR, then start Core from its checkout.

   ```sh
   python receipt_snapshot.py --config "<mapping.json>" --reference test-sale --input "<sale.har>" | python bell.py --input - --db "<bell.db>" --output "<ci-feed.json>"
   python serve.py --plugin plugins/ci.json --bell-feed "<ci-feed.json>"
   ```

5. Open **Côte d’Ivoire → Notifications**. **FNE sales invoice certification recorded** requires HTTP 200, a normal sales invoice, matching references and the published TEST verification URL containing the same UUID as the invoice object. The time shown is Bell's import time. The operator's trusted export establishes provenance. A HAR contains editable text.

DGI's guide publishes a plain-HTTP TEST address. Bell uses that address solely to identify a saved exchange and reads the QR URL as text. This workflow makes no network request and needs no API key. DGI communicates the production URL after validating the integration. Verification used synthetic local files. [DGI environment and API credentials](https://www.dgi.gouv.ci/assets/documents/FNE-procedureapi.pdf#page=7)

## Verification

### Synthetic offline fixture check

On 1 December 2026, the released Bell v0.44.0 `receipt_snapshot.py` entrypoint matched an invented HAR to invented invoice fields. Bell's first local import added one observation, a repeat added none, and reopening the local archive returned that single observation. This exercised saved-response correlation and local archival only. The fixture generated no DGI traffic and establishes no provider status, provider event, fiscal receipt, or recipient delivery.

**Existing software.** Neocode's PHP FNE client already offers a free MIT-licensed integration. DGI also provides its own portal and mobile invoicing workflow. The software license and DGI's charges for electronic stickers are separate. [Neocode source and MIT license](https://github.com/neocodesupport/fne-client) · [DGI invoicing options](https://www.fne.dgi.gouv.ci/facturation.php) · [DGI sticker and platform FAQ](https://www.fne.dgi.gouv.ci/faq.php)
