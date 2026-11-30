# Iran · Has someone acted on this invoice?

An organization with access to an invoice in the Iranian Taxpayer System can look up its lifecycle using the invoice's 22-character tax ID. This is a different reference from the UID and tracking number used during submission. The response has two independent fields. `invoiceStatus` reports a reaction, an automatic decision, cancellation or deletion. `article6Status` reports whether the Article 6 limit was exceeded. The API also defines lookup errors for a missing invoice or insufficient access. [Technical specification RC_TICS.IS_v1.4, pages 44–45](https://github.com/BaseMax/moadian-api-example)

## Try the two published examples

1. On page 45 of the specification find the two `taxIds` in the GET request and the two rows in its response. In a private directory create `lifecycle.json` using the wrapper below. Fill the array of tax IDs from the request and copy the response array independently from the reply. A local integration can export the same wrapper for its own retained exchange. Keep invoice identifiers, credentials and receipts outside Git.

   ```json
   {"method":"GET","operation":"inquiry-invoice-status","taxIds":["<requested-tax-id>"],"response":[]}
   ```

2. Set `GOVAPI_IR_INQUIRY_DIR` to that private directory. Calculate the SHA-256 of the completed file. In a separate private configuration, add one alias per selected invoice. For an operator-held capture, replace `specimen` with its actual `test` or `prod` environment.

   ```json
   {"ir":{"invoice-a":"specimen|lifecycle|lifecycle|<invoice-tax-id>|<file-sha256>"}}
   ```

3. Run `python serve.py --plugin plugins/ir.json --status-config <private-config>`. In **Iran**, select your alias and choose **Check status**. Both published invoices have `APPROVED` and `NOT_EXCEEDED`. The item must occur once in both the request and the response. The printed first row includes a leading space inside its ID. Only the specimen reader accommodates that typesetting difference. A provider error, an unfamiliar value or a duplicate match produces no status or notification.

## Read an existing invoice at the provider

1. An enrolled caller authorized to view that invoice can use its own certificate and matching private key, as described in the [certificate setup](LIVE_INQUIRY.md). Use this local alias format with its six-character fiscal memory ID and the target invoice's tax ID. The caller's identity and the invoice ID are supplied separately.

   ```json
   {"ir":{"invoice-a":"live|prod|lifecycle|<caller-fiscal-memory-id>|<invoice-tax-id>"}}
   ```

2. Check the alias in Core. Core signs a fresh nonce and sends one authenticated `GET /inquiry-invoice-status?taxIds=…` to the authority. Only the selected invoice's lifecycle, Article 6 field and provenance are exposed. A connected MCP client can call `get_provider_status(country="ir", alias="invoice-a")`. The hosted lookup still needs an enrolled operator with access to their own invoice. The two examples on page 45 are published specimens. [Provider](https://tp.tax.gov.ir/requestsmanager/api/v2/) · [Operator queue](../../project/HUMAN_TEST_QUEUE.md)

3. For one organization, run Bell with the same alias and environment. Repeat after a change. Bell keeps the first observation of each distinct invoice lifecycle state. A change to Article 6 alone updates the status read. The timestamp records when Bell observed the state. The provider gives no reaction timestamp or proof of notification delivery in this reply.

   ```sh
   python bell.py --provider-events ir --reference invoice-a --organization office --environment specimen --core-port 8765 --db /private/ir.sqlite --output /private/ir-feed.json
   ```

4. On restart, add `--bell-feed /private/ir-feed.json` to Core and keep the private configuration and its `govapi-ir-observations.sqlite3` together. This journal records the matched state when Bell polls. It lets Core reopen earlier observations after a later change. Use a separate archive for a different invoice or when switching between saved and live evidence. A read-only MCP client can now call `list_notifications(country="ir", reference="invoice-a")`. [Bot setup](../../../MCP.md)
