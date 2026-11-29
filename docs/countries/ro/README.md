# Romania · Check a previously uploaded RO e-Factura invoice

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
