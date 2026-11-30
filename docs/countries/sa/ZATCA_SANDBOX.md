# Saudi Arabia · Test an invoice with ZATCA FATOORA

ZATCA's Integration Sandbox lets a solution developer test reporting or clearance with synthetic invoice data. The provider returns the result for each request and does not retain the submitted invoice. The result shows how the document fared in the sandbox. Taxpayer onboarding and production acceptance are separate steps. See sections 2.3.8–2.3.11 and the Integration Sandbox FAQ in the [Developer Portal manual](https://www.zatca.gov.sa/en/E-Invoicing/SystemsDevelopers/ComplianceEnablementToolbox/Documents/Developer%20Portal%20User%20Manual.pdf).

1. Sign in to the Developer Portal and open **Integration Sandbox**. Select the current sandbox release and read its API documentation for the reporting or clearance operation.
2. Use the onboarding and test credentials prescribed by that sandbox for the selected operation. Keep the signing key, credential secret and invoice identifiers on the operator's machine.
3. Prepare one synthetic invoice with the matching dummy taxpayer details. Submit one document per request and retain the synchronous response with the invoice in private storage. An interrupted request can leave the outcome unknown.
4. Use the saved response to distinguish a validation warning, rejection or successful sandbox result. A later status query and an asynchronous notice have not been established for this sandbox.

GovAPI has no recorded provider submission for this route. The next pilot needs an operator with sandbox access and credentials for the chosen reporting or clearance call. The developer SDK offers an offline check of the XML, and the portal also provides a web validator. [ZATCA developer tools and support](https://www.zatca.gov.sa/en/E-Invoicing/SystemsDevelopers/ComplianceEnablementToolbox/Documents/Developer%20Portal%20User%20Manual.pdf)
