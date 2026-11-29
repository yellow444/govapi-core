# Malaysia · MyInvois

MyInvois exposes tax document submission and validation through Malaysia's Inland Revenue Board. Core reads the overall processing state of an existing sandbox e-invoice submission. Only the submitter can read this resource. [Get Submission](https://sdk.myinvois.hasil.gov.my/einvoicingapi/06-get-submission/)

## Read a sandbox e-invoice batch

1. Register your taxpayer organization and ERP in the preproduction portal and obtain its sandbox credentials. The API and identity service share the sandbox host `preprod-api.myinvois.hasil.gov.my`. [Environments and registration](https://sdk.myinvois.hasil.gov.my/faq/)
2. Obtain a bearer token for the submitting ERP through the sandbox taxpayer login or the official Postman collection. Set `GOVAPI_MY_STATUS_TOKEN` in the local Core process environment. Reuse the token until expiry, then restart Core with a fresh one. [Taxpayer login](https://sdk.myinvois.hasil.gov.my/api/07-login-as-taxpayer-system/) · [Official Postman collection](https://sdk.myinvois.hasil.gov.my/postman/)
3. Find the submission UID from your ERP's existing synthetic sandbox batch. Map an alias such as `test-batch` to that UID under `my` in the status configuration file outside the checkout. The submission UID identifies the entire batch. Each invoice has its own UUID. [Core setup](../../../README.md#read-authorized-provider-status) · [Get Submission](https://sdk.myinvois.hasil.gov.my/einvoicingapi/06-get-submission/)
4. Start Core with `--plugin plugins/my.json --status-config <absolute-local-file>`. Select **Malaysia**, choose the alias and click **Check status**. Core requests one page with one document, checks the returned submission UID and displays only the overall batch state. The lookup can report in progress, valid, partially valid or invalid. [Get Submission](https://sdk.myinvois.hasil.gov.my/einvoicingapi/06-get-submission/)

## Free alternatives and public code

The tax authority provides the MyInvois portal at no charge and publishes a Postman collection. The community TypeScript SDK from Obsidia Systems publishes source under MIT and includes a submission status lookup. [Portal FAQ](https://www.hasil.gov.my/wp-content/uploads/myinvois-portal-faqs.pdf) · [Official collection](https://sdk.myinvois.hasil.gov.my/postman/) · [Community SDK](https://github.com/obsidia-my/myinvois-sdk)

## Verification

The Core adapter was exercised with local synthetic responses matching the published contract. A provider run requires a current sandbox token and an existing submission UID from the same taxpayer system.
