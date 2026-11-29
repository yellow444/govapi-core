# Burundi · Find one invoice in OBR's EBMS test register

The Office Burundais des Recettes (OBR) lets a participating taxpayer look up one invoice already reported by its billing system. The identifier printed on the invoice includes the taxpayer, billing system, billing timestamp and document number. The reply can establish that OBR holds the record and, when supplied, whether OBR marks it cancelled. [OBR interface specification v0.7, pp. 9, 12–13 and 17–19](https://www.obr.bi/images/PDF/Guide_dutilisation_Etapes_a_suivre_fin_copy.pdf)

1. Obtain TEST credentials through the tax directorate that manages the taxpayer. Use the organization's existing integration to obtain its TEST bearer token. Pick a previously reported synthetic invoice and copy its complete printed identifier. OBR supplies separate production credentials after successful tests. [OBR onboarding and test environment, p. 9](https://www.obr.bi/images/PDF/Guide_dutilisation_Etapes_a_suivre_fin_copy.pdf#page=9)
2. Set `GOVAPI_BI_TEST_TOKEN` in the local Core process. Save the following JSON outside the checkout, replacing the placeholder with the four-part identifier as printed, including any leading zeros in the invoice number.

   ```json
   {"bi":{"test-sale":"<taxpayer>/<billing-system>/<YYYYMMDDhhmmss>/<invoice-number>"}}
   ```

3. Run `python serve.py --plugin plugins/bi.json --status-config "<external-mapping.json>"`. Choose **Burundi** and the alias **test-sale**, or use `get_provider_status(country="bi", alias="test-sale")` through MCP.
4. Core uses the read operation `POST /ebms_api/getInvoice/` at `https://ebms.obr.gov.bi:9443`. It accepts one successful result whose full `invoice_identifier`, taxpayer `tp_TIN` and `invoice_number` match. **Invoice on file** means the matching record exists and the reply omits the cancellation flag, as in OBR's example. When the reply provides `cancelled_invoice`, Core reports **Invoice marked cancelled** for `Y` or **Invoice marked not cancelled** for `N`. A failed lookup, unknown flag or ambiguous result yields no status. The UI and MCP expose the status without invoice contents. [OBR method and reply, pp. 17–19](https://www.obr.bi/images/PDF/Guide_dutilisation_Etapes_a_suivre_fin_copy.pdf#page=17)

**Existing software.** Navari publishes an AGPL-3.0 ERPNext integration. AminiTech offers a free Odoo configuration and connection module under the Odoo Proprietary License. Its invoice and reconciliation features are separate products. [Navari source and license](https://github.com/navariltd/burundi-compliance) · [AminiTech EBMS Base](https://apps.odoo.com/apps/modules/18.0/aminitech_ebms_base) · [Invoice module](https://docs.aminitechsolutions.com/ebms/apps/invoice)

Verification used synthetic responses for the v0.7 HTTPS contract. A provider check requires the participating taxpayer's own TEST token and existing synthetic invoice.
