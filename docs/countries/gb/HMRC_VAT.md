# United Kingdom · HMRC VAT sandbox

Core can submit one synthetic VAT return for a developer's test organisation. HMRC's VAT sandbox stores submitted values and returns them on a later lookup. Its obligations endpoint returns example data. For this pilot the operator chooses a previously unused four-character sandbox period. Core sends only the nine fixed values shown in the UI. [VAT API](https://developer.service.hmrc.gov.uk/api-documentation/docs/api/service/vat-api/1.0) · [Official OpenAPI description](https://github.com/hmrc/vat-api/blob/main/resources/public/api/conf/1.0/application.yaml)

## Configure a sandbox taxpayer

1. In the HMRC Developer Hub, use a sandbox application subscribed to VAT (MTD). Create a test organisation enrolled for VAT and obtain a **user-restricted sandbox OAuth token** with both `read:vat` and `write:vat`. Keep the VRN, token and client registration outside Git. Run this pilot only for your own test organisation. [HMRC sandbox and test users](https://developer.service.hmrc.gov.uk/api-documentation/docs/testing)
2. Use Core on the same desktop as the operator. Install `psutil` in the Core Python environment with `python -m pip install psutil`. Create an empty directory outside every Git checkout. Use a separate directory for each return and keep its journal after the run.
3. In the directory, create `desktop-headers.json` as a JSON object containing the operator's actual, consented HMRC desktop headers. Copy the current values from your local integration using HMRC's **DESKTOP_APP_DIRECT** format. Supply `Gov-Client-Device-ID` (persistent per device), `Gov-Client-Screens`, `Gov-Client-Timezone`, `Gov-Client-User-Agent`, `Gov-Client-User-IDs` and `Gov-Client-Window-Size`. Include `Gov-Client-Multi-Factor` and `Gov-Vendor-License-IDs` when applicable. Refresh these values when the operator or desktop changes. Each HTTP request reads the file and gathers current interface addresses, MAC addresses and collection time. Core supplies its own product and version. The metadata goes directly to the HMRC sandbox. Use the HMRC validator to check your application's header profile. [Header formats and missing data](https://developer.service.hmrc.gov.uk/guides/fraud-prevention/connection-method/desktop-app-direct/) · [Header validator](https://developer.service.hmrc.gov.uk/api-documentation/docs/api/service/txm-fph-validator-api/1.0/oas/page)
4. Supply `GOVAPI_GB_HMRC_TEST_TOKEN`, `GOVAPI_GB_HMRC_TEST_VRN` (nine digits) and `GOVAPI_GB_HMRC_TEST_PERIOD` (four characters) through the local environment. Start Core:

   ```sh
   python serve.py --plugin plugins/gb.json --hmrc-vat-test-dir "<external pilot directory>"
   ```

## File once and read the result

1. In **United Kingdom**, open **HMRC VAT sandbox**. Check the displayed nine synthetic values and confirm the submission. Core checks that no return exists for the selected taxpayer and period. A durable journal reserves the attempt before the POST. A second click or a restart uses the same journal.
2. Select **Read filing status**. Core retrieves the return from the same sandbox taxpayer path and checks its period key and all nine figures. **Filed return matched** means that the original submission returned a processing time and form bundle number and the subsequent GET matched. Copy the local `vat-…` alias shown by Core. No taxpayer or form bundle identifiers are included in the result.
3. A transport failure after the request can leave the attempt **unknown**. Check the existing period through the read operation. If a matching return is visible but the original receipt was lost, Core reports that distinction. Reconcile the original attempt with the developer's test account before any further filing.
4. In the Bell checkout, archive the HMRC processing time for one organization:

   ```sh
   python bell.py --hmrc-vat-receipt --reference "<local VAT alias>" --organization local-office --environment test --db "<local database>" --output "<local feed>"
   ```

   Restart Core with the same arguments plus `--bell-feed "<local feed>"`. A bot can call `get_application_status(country="gb", reference="<local VAT alias>")` and `list_notifications(country="gb", reference="<local VAT alias>")`. The event is HMRC's processing time from the POST receipt. It establishes neither payment nor delivery to a taxpayer's inbox. GOV.UK Notify remains available through its own status configuration. [Read-only MCP setup](../../../MCP.md)

## Evidence and alternatives

The local replay exercised the sandbox HTTP contract, including an occupied period, conflicting values, a lost POST response, restart and concurrent confirmation. A credentialed provider run is deferred to a developer with the sandbox application and enrolled test taxpayer described above. That tester should compare the nine values in the view-return response and the processing time in the original receipt with Core, Bell and MCP. Retain tokens, device headers, the VRN, the period, the form bundle number and raw evidence locally. [Deferred human test queue](../../project/HUMAN_TEST_QUEUE.md)

The official submit-return contract also defines `Receipt-ID` and `Receipt-Timestamp` response headers for a successful submission. These are gateway acknowledgement metadata. They do not establish that a later return readback matched, that payment occurred, or that a notice reached or was opened by the taxpayer. This project has not observed or retained an HMRC receipt.

HMRC publishes the VAT service source under Apache-2.0. DIY Accounting Submit already provides a free hosted VAT filing option and publishes its source under the PolyForm Internal Use licence with a separate grant for accountants. [HMRC source](https://github.com/hmrc/vat-api) · [DIY Accounting Submit and licence](https://github.com/diy-accounting-uk/submit.diyaccounting.co.uk)
