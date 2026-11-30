# Romania · Submit and follow a synthetic RO e-Factura invoice

ANAF assigns an upload index when it receives an invoice. The status service uses that index to report how the invoice file was processed. Core reads one existing upload in the OAuth TEST environment. [Ministry of Finance API specification, section 2](https://mfinante.gov.ro/static/10/eFactura/prezentare%20api%20efactura.pdf) · [ANAF service catalog](https://static.anaf.ro/static/10/Anaf/Informatii_R/Servicii_web/url_eFactura.html)

1. Obtain access through your registered ANAF OAuth application and a certificate holder authorized for the taxpayer in Spațiul Privat Virtual (SPV). ANAF associates the access token with the application and the qualified certificate. Have the operator select an existing synthetic TEST upload for that taxpayer. [ANAF OAuth registration](https://www.anaf.ro/InregOauth/) · [Registration procedure](https://static.anaf.ro/static/10/Anaf/Informatii_R/API/Oauth_procedura_inregistrare_aplicatii_portal_ANAF.pdf)
2. Set `GOVAPI_RO_STATUS_TOKEN` in the local Core process environment. Map a short alias to the numeric `index_incarcare` from the upload receipt in a JSON file outside the checkout, for example `{"ro":{"sample-invoice":"<upload-index>"}}`.
3. Start Core with `python serve.py --plugin plugins/ro.json --status-config <absolute-local-file>`. Select **Romania**, choose the alias and click **Check status**. Agents can use `get_provider_status(country="ro", alias="sample-invoice")`. Each read performs one `GET /test/FCTEL/rest/stareMesaj?id_incarcare=…` on `api.anaf.ro` with the bearer token. [Core status setup](../../../README.md#read-authorized-provider-status)
4. The XML response supplies the processing state. The single-index request identifies the invoice. The response does not echo the upload index. A lookup error, including missing permission, is reported as unavailable. The interface exposes neither the download identifier nor invoice contents. [Status response specification](https://mfinante.gov.ro/static/10/eFactura/staremesaj.html)

| Provider value | Core result |
|---|---|
| `in prelucrare` | Processing |
| `ok` | Invoice validated and processed |
| `nok` | Invoice validation failed |
| `XML cu erori nepreluat de sistem` | XML rejected at upload |

The independent Apache-2.0 Python client **anafpy** already implements this lookup, invoice upload and retrieval. GovAPI provides access to the status through the same local alias in its interface and MCP. [anafpy source](https://github.com/robert-malai/anafpy) · [Client's e-Factura documentation](https://anafpy.readthedocs.io/en/v0.4.2/anaf-reference/efactura/api/)

**Verification.** Core was exercised against synthetic XML responses shaped like the Ministry's examples. A live TEST read requires the operator's token and an upload index accessible to the same identity.

## Upload one invoice in TEST

1. Use an OAuth application authorized for the issuing taxpayer in ANAF TEST and a controlled domestic TEST buyer. In your invoicing software or the ANAF form, prepare a valid Romanian UBL invoice (type 380) in RON. Give it a number starting with `GOVAPI-TEST-` followed by 1–40 letters, digits or hyphens. Use one line named `GovAPI synthetic test service` and omit attachments. Use the two configured CIFs in the respective PartyLegalEntity/CompanyID fields. Save the UTF-8 `invoice.xml` in a private directory outside Git. ANAF performs the fiscal validation. [ANAF UBL generator](https://www.anaf.ro/CompletareFactura/faces/factura/informatiigenerale.xhtml) · [Official technical guide](https://static.anaf.ro/static/10/Anaf/AsistentaContribuabili_r/Ghid_RO_eFactura.pdf)
2. Set `GOVAPI_RO_STATUS_TOKEN`, `GOVAPI_RO_TEST_SELLER` and `GOVAPI_RO_TEST_BUYER` in Core's local environment. Use numeric CIFs without the RO prefix. Run `python serve.py --plugin plugins/ro.json --anaf-test-dir "<private-directory>" --port 8765`. You can also supply a status configuration for other existing uploads.
3. Choose **Romania → Upload one TEST invoice** and confirm. Core posts the XML with the seller's CIF to the OAuth TEST endpoint. Its private journal reserves one attempt before transmission and stores the returned upload index. Repeat clicks and restarts reuse the attempt. If the outcome is unknown, the taxpayer can reconcile it in their TEST account.
4. Select **my-anaf-test** and read the result. Core queries `stareMesaj` for the upload index. On `ok`, it uses the separate download index from that reply to retrieve the ZIP. It requires the exact original XML bytes and a separate XML Signature document. **Returned original matched** describes this comparison. Signature verification and evidence of delivery to the buyer require separate checks. A bot can read this result with `get_provider_status(country="ro", alias="my-anaf-test")`. [ANAF service catalog](https://static.anaf.ro/static/10/Anaf/Informatii_R/Servicii_web/url_eFactura.html) · [ANAF describes the ZIP](https://static.anaf.ro/static/10/Iasi/material_informativ_13-08-2024.pdf)

## Observe the returned invoice in Bell

Run this command in the Bell checkout. A processing upload yields zero observations. A matched original yields one. Repeating the read preserves the first UTC observation time.

```sh
python bell.py --provider-events ro --reference my-anaf-test --environment test --organization local-office --core-port 8765 --db "<private-directory>/ro.sqlite" --output "<private-directory>/ro-feed.json"
```

Restart Core with the same journal and add `--bell-feed "<private-directory>/ro-feed.json"`. A bot can now call `list_notifications(country="ro", reference="my-anaf-test")`. The issuer's certificate holder or delegate can later compare the upload receipt, processing result and original download in the same taxpayer's TEST account. Keep all actual identifiers and replies locally. [Deferred human checks](../../project/HUMAN_TEST_QUEUE.md)

If ANAF reports successful processing but the ZIP is unavailable or differs from the original, Core still displays the processing state. Bell reports that it could not verify the returned invoice and preserves earlier observations.

On 30 November 2026 the synthetic invoice passed the OASIS UBL 2.1 Invoice schema. A local replay exercised cancellation, one confirmed upload, processing, return of the original and a repeated click. Bell added zero, one and zero entries on successive polls. After restart the installed MCP returned the processing state and the original observation time. A credentialed ANAF transaction remains deferred for the issuing taxpayer's authorized TEST operator. [OASIS UBL Invoice schema](https://docs.oasis-open.org/ubl/os-UBL-2.1/xsd/maindoc/UBL-Invoice-2.1.xsd)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
