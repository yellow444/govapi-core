# Saudi Arabia · Test an invoice with ZATCA FATOORA

ZATCA's Integration Sandbox lets a solution developer test reporting or clearance with synthetic invoice data. The provider returns the result for each request and does not retain the submitted invoice. The result shows how the document fared in the sandbox. Taxpayer onboarding and production acceptance are separate steps. See sections 2.3.8–2.3.11 and the Integration Sandbox FAQ in the [Developer Portal manual](https://www.zatca.gov.sa/en/E-Invoicing/SystemsDevelopers/ComplianceEnablementToolbox/Documents/Developer%20Portal%20User%20Manual.pdf).

1. Sign in to the Developer Portal and open **Integration Sandbox**. Select the current sandbox release and read its API documentation for the reporting or clearance operation.
2. Use the onboarding and test credentials prescribed by that sandbox for the selected operation. Keep the signing key, credential secret and invoice identifiers on the operator's machine.
3. Prepare one synthetic invoice with the matching dummy taxpayer details. Submit one document per request and retain the synchronous response with the invoice in private storage. An interrupted request can leave the outcome unknown.
4. Use the saved response to distinguish a validation warning, rejection or successful sandbox result. A later status query and an asynchronous notice have not been established for this sandbox.

## Read your organization's saved clearance result

A solution developer or an invoicing-system operator can use Core to match one previously submitted standard tax invoice to its successful sandbox clearance response. Reading the saved exchange needs only access to the organization's integration log. The earlier submission requires the sandbox credentials prescribed by ZATCA. [Clearance OpenAPI](https://gw-fatoora.zatca.gov.sa/e-invoicing/developer-portal/users/api/v1/swagger/render?fileId=CLEARANCE)

1. From the original outgoing invoice record, select the seller VAT number, lowercase invoice UUID and base64 SHA-256 `invoiceHash`. Choose a standard invoice (UBL code `388`) from the Integration Sandbox. Keep the original request body preserved by the sender.
2. Export the matching transaction as `<invoice-uuid>.json` in a private directory outside the Core checkout. Copy the actual request and response bodies as JSON objects and the original HTTP status from the same transaction. The following skeleton shows the wrapper. Omit HTTP headers, session tokens and credentials.

   ```json
   {
     "method": "POST",
     "endpoint": "https://gw-fatoora.zatca.gov.sa/e-invoicing/developer-portal/invoices/clearance/single",
     "http_status": 200,
     "request": {},
     "response": {}
   }
   ```

3. Point `GOVAPI_SA_CLEARANCE_DIR` at that directory. In a separate local status file, add `{"sa":{"my-invoice":"<seller VAT>|<invoice UUID>|<request invoiceHash>"}}`. Use the values from the sender's original record. Copying identifiers and constructing the request from the returned XML would defeat the independent check.
4. Start `python serve.py --plugin plugins/sa.json --status-config <absolute-local-file>`. In Core choose **Saudi Arabia**, select **my-invoice**, then click **Check status**. A connected MCP client can call `get_provider_status(country="sa", alias="my-invoice")`. No credentials or provider calls are involved in this read.
5. **Saved clearance matched** corresponds to HTTP 200 with a passing validation. **Saved clearance matched with warnings** corresponds to HTTP 202 with warnings and no errors. Both require `CLEARED` and the returned UBL. Core matches the configured seller, UUID and request hash, the stamped document's invoice digest and the original and returned business content. It skips signing and QR fields when comparing documents. Texts, amounts, warning details, tax identifiers and invoice hashes stay outside the result.

The endpoint, environment and authenticity of the saved transaction depend on the operator's log. Cryptographic signature and certificate verification require a separate validator. The reader has no later invoice status or asynchronous event to pass to Bell. The current reporting examples lack a returned invoice and a correlation hash. Failed clearance examples similarly provide no cleared document to match. [Reporting OpenAPI](https://gw-fatoora.zatca.gov.sa/e-invoicing/developer-portal/users/api/v1/swagger/render?fileId=REPORTING) · [ZATCA security features standard](https://zatca.gov.sa/ar/E-Invoicing/SystemsDevelopers/Documents/20230519_ZATCA_Electronic_Invoice_Security_Features_Implementation_Standards_vF.pdf)

### Evidence and free alternatives

The sandbox clearance OpenAPI includes standalone request and response examples. The published request and HTTP 200 response share an invoice UUID, number and seller, but the response invoice digest and an invoice line differ. Core rejects that pair. Locally generated paired fixtures exercise both success outcomes. A real, matched operator exchange has yet to be recorded in GovAPI. [Official clearance examples](https://gw-fatoora.zatca.gov.sa/e-invoicing/developer-portal/users/api/v1/swagger/render?fileId=CLEARANCE)

ZATCA provides a developer SDK and a web validator. Existing public implementations include the MIT-licensed ERPGulf ERPNext integration and the AGPL-3.0 KSA Compliance Frappe app. The latter documents multi-company, multi-device and sandbox support. [ZATCA developer tools](https://www.zatca.gov.sa/en/E-Invoicing/SystemsDevelopers/ComplianceEnablementToolbox/Documents/Developer%20Portal%20User%20Manual.pdf) · [ERPGulf](https://github.com/ERPGulf/saudi-phase-2) · [KSA Compliance](https://github.com/lavaloon-eg/ksa_compliance)
