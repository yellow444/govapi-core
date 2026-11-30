# Ireland · Revenue customs submission receipt

For a separate read-only planning route, see [An Coimisiún Pleanála case
read](PLANNING_APPEALS.md). It does not change this Revenue/Bell receipt flow.

When a trader files an import or export message, Revenue Online Service (ROS) returns a synchronous XML acknowledgement. Bell can import this saved response for a single operator-owned transaction. A positive result records acceptance for processing. Customs clearance and the business decision arrive separately. [Revenue Customs & Excise common specification, sections 3–5](https://www.revenue.ie/en/online-services/support/software-developers/documents/customs-excise-web-services-common-specification.pdf)

1. In your organization's authorized customs client, locate the original XML `MessageAcknowledgement` and expected transaction UUID for an existing filing. Start with a synthetic filing from Public Interface Testing (PIT). Keep both outside the repositories. [Revenue PIT environments and public sample messages](https://www.revenue.ie/en/online-services/support/software-developers/pit/index.aspx)
2. Create an external mapping such as `{"country":"ie","organization":"sample-office","environment":"test","references":{"sample-filing":{"transaction_id":"<original-transaction-uuid>"}}}`. Give each filing a lasting local alias. Store the file in the same protected local workspace as the receipt.
3. From the Bell checkout, substitute absolute local paths in the following command. Keep the database and its export outside Git.

   ```shell
   python receipt_snapshot.py --config "<mapping.json>" --reference sample-filing --input "<acknowledgement.xml>" | python bell.py --input - --db "<ireland.db>" --output "<ireland.json>"
   ```

4. From Core, run `python serve.py --plugin plugins/ie.json --bell-feed "<ireland.json>"`. Select **Ireland** to view the receipt. The read-only MCP tool accepts `list_notifications(country="ie", reference="sample-filing")`. Its `observed_at` is when Bell first saw this receipt state. Re-importing it into the same archive keeps that first timestamp.

Bell checks the ROS namespace and transaction ID. It records acceptance, prior acceptance of a reused transaction ID, or rejection. For prior acceptance it recognizes the literal `ALREADY ACCEPTED` in the XSD and XML example and `ALREADY_ACCEPTED` in the specification's table. An error-only response without the transaction ID cannot identify the filing and is rejected by the importer. Keep the original response as evidence. The Bell export contains the local alias, normalized result and observation time. [Revenue acknowledgement XSD](https://www.revenue.ie/en/online-services/support/software-developers/documents/ais/ros-xsds/messageacknowledgement.xsd)

ROS `mailboxCollect` takes no transaction filter and returns up to 50 items. A subsequent acknowledgement removes the selected items from the mailbox. The separately named Export Release Verification Service can fulfil an arrival-at-exit or exit-notification obligation. For a human checking the actual declaration status, Revenue provides an MRN lookup. A public source release of the customs backend was not established. [Mailbox and declaration interfaces](https://www.revenue.ie/en/online-services/support/software-developers/documents/customs-excise-web-services-common-specification.pdf) · [Revenue's exit process and MRN lookup](https://www.revenue.ie/en/customs/businesses/electronic-systems/aes/process-flow-exit-goods-from-eu.aspx)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
