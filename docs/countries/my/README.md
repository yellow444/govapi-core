# Malaysia · MyInvois

MyInvois exposes tax document submission and validation through Malaysia's Inland Revenue Board. Core reads the overall processing state of an existing sandbox e-invoice submission. Only the submitter can read this resource. [Get Submission](https://sdk.myinvois.hasil.gov.my/einvoicingapi/06-get-submission/)

## Read a sandbox e-invoice batch

1. Register your taxpayer organization and ERP in the preproduction portal and obtain its sandbox credentials. The API and identity service share the sandbox host `preprod-api.myinvois.hasil.gov.my`. [Environments and registration](https://sdk.myinvois.hasil.gov.my/faq/)
2. Obtain a bearer token for the submitting ERP through the sandbox taxpayer login or the official Postman collection. Set `GOVAPI_MY_STATUS_TOKEN` in the local Core process environment. Reuse the token until expiry, then restart Core with a fresh one. [Taxpayer login](https://sdk.myinvois.hasil.gov.my/api/07-login-as-taxpayer-system/) · [Official Postman collection](https://sdk.myinvois.hasil.gov.my/postman/)
3. Find the submission UID from your ERP's existing synthetic sandbox batch. Map an alias such as `test-batch` to that UID under `my` in the status configuration file outside the checkout. The submission UID identifies the entire batch. Each invoice has its own UUID. [Core setup](../../../README.md#read-authorized-provider-status) · [Get Submission](https://sdk.myinvois.hasil.gov.my/einvoicingapi/06-get-submission/)
4. Start Core with `--plugin plugins/my.json --status-config <absolute-local-file>`. Select **Malaysia**, choose the alias and click **Check status**. Core requests one page with one document, checks the returned submission UID and displays only the overall batch state. The lookup can report in progress, valid, partially valid or invalid. [Get Submission](https://sdk.myinvois.hasil.gov.my/einvoicingapi/06-get-submission/)

## Submit one synthetic standard invoice

1. Use the submitting taxpayer's registered preproduction ERP. Prepare one synthetic Malaysian standard invoice (type `01`) in the supported UBL format, with your own sandbox taxpayer details, a test buyer and the issue date and signature your version requires. Keep your signing key and ERP credentials in your existing local setup. The official SDK provides invoice examples. [Document types](https://sdk.myinvois.hasil.gov.my/types/) · [Taxpayer sandbox access and FAQ](https://sdk.myinvois.hasil.gov.my/faq/)
2. Create a dedicated directory outside Git. Save the exact bytes to send as either `invoice.json` or `invoice.xml`. Set `GOVAPI_MY_STATUS_TOKEN` in the Core process environment. Start `python serve.py --plugin plugins/my.json --myinvois-test-dir "<absolute pilot directory>"`. A local journal records this one attempt and its provider references.
3. In **Malaysia**, choose **Submit one invoice to the sandbox** and confirm. Core computes the SHA-256 hex digest and Base64 payload from the same bytes and calls the preproduction Submit Documents endpoint. It accepts a single returned document only when the internal invoice code matches. A transport failure or mismatched receipt leaves the outcome unknown. Reconcile that attempt in the ERP or sandbox portal before considering another submission. Restarting Core or clicking again uses the original journal. [Submission API](https://sdk.myinvois.hasil.gov.my/einvoicingapi/02-submit-documents/) · [Official hashing example](https://sdk.myinvois.hasil.gov.my/files/Digital_Signature_User_Guide.pdf)
4. Allow time for asynchronous validation. Select `my-pilot-invoice` and choose **Check status**, or call `get_provider_status(country="my", alias="my-pilot-invoice")`. Core checks the returned batch, document UUID, internal code and single-document count. Initial acceptance means processing has begun. A subsequent **Valid** document with a provider timestamp yields **Invoice validated**. [Get Submission](https://sdk.myinvois.hasil.gov.my/einvoicingapi/06-get-submission/) · [Polling guidance](https://sdk.myinvois.hasil.gov.my/integration-practices/)
5. To archive this milestone for one organization, run Bell against the same Core port:

   ```sh
   python bell.py --provider-events my --reference my-pilot-invoice --organization test-office --environment test --db "<local database>" --output "<local feed>"
   ```

   Restart Core with the same arguments plus `--bell-feed "<local feed>"`. Open **Notifications** or call `list_notifications(country="my", reference="my-pilot-invoice")`. Bell preserves the provider's validation time. Core matches the local feed to the accepted invoice in the pilot journal on each read. The MyInvois notification-history endpoint separately tracks taxpayer messages and channel delivery. [Notification-history API](https://sdk.myinvois.hasil.gov.my/api/06-get-notifications/)

   To upgrade an older feed, run `python bell.py --db "<original Bell database>" --read --output "<local feed>"` from Bell. This recovers the invoice fingerprint offline. Keep the raw export and database outside Git. For archive-only access, start `python serve.py --plugin plugins/my.json --bell-feed "<local feed>"` with the upgraded file. This mode reads the saved validation time without a sandbox token or a connected pilot.

## Free alternatives and public code

The tax authority provides the MyInvois portal at no charge and publishes a Postman collection. The community TypeScript SDK from Obsidia Systems publishes source under MIT and includes a submission status lookup. [Portal FAQ](https://www.hasil.gov.my/wp-content/uploads/myinvois-portal-faqs.pdf) · [Official collection](https://sdk.myinvois.hasil.gov.my/postman/) · [Community SDK](https://github.com/obsidia-my/myinvois-sdk)

## Verification

The Core adapter was exercised with local synthetic responses matching the published contract. The one-invoice pilot was exercised with synthetic provider responses, including a mismatched receipt, repeated submission and a restart. For a provider run, a registered taxpayer ERP operator needs a current sandbox token and an eligible synthetic invoice. Compare the invoice's validation time in the portal with Bell and MCP. Store the reference, journal and original receipt locally. [Deferred operator check](../../project/HUMAN_TEST_QUEUE.md)
