# Czechia · CZ

Sources reviewed November 30, 2026.

## Portal and interfaces

| System | Available operation | Access and source |
|---|---|---|
| Datové schránky, ISDS | Legally significant electronic correspondence, separate web services for applications | Box authorization and user role: The official help describes how to connect a third-party application via a mobile key. [Portal](https://datovka.gov.cz/) · [Third-party annexes](https://datovka.gov.cz/info/cs/help/15.3.text.html) |
| Public Technical Documentation of ISDS | Customer Integration, Technical Help and Examples | From the official certificate, a transition to the developer support center is available. [ISDS documentation](https://datovka.gov.cz/info/cs/help/15.3.text.html) |

## Core and Bell

Core reads sender-side delivery metadata in ISDS TEST. Bell can archive dated milestones for one organization. A confirmed pilot can also create a single synthetic message between two test mailboxes controlled by the operator.

## Free and open-source alternatives

| Product | What works for free | Source code availability | Paid or restricted |
|---|---|---|---|
| Datovka | Reading, sending, local archive, multiple boxes, export and CLI | GPLv3 source. [Code.](https://gitlab.nic.cz/datovka/datovka) · [CLI](https://www.datovka.cz/datovka-docs/en/datovka/cli/) | Access to the box is determined by ISDS rights |
| Dokkio | One firm and user, download, archive and timing control | Publicity of the sources is not confirmed | API, webhook and command functions on tariffs. [Tariffs](https://dokkio.cz/cenik/) |

## Read sent-message delivery status in ISDS TEST

1. Use an authorized [ISDS TEST mailbox](https://datovka.gov.cz/info/cs/help/8.9.text.html) account with the `PRIVIL_VIEW_INFO` permission. Set `GOVAPI_CZ_STATUS_USERNAME` and `GOVAPI_CZ_STATUS_PASSWORD` locally.
2. Select one previously sent synthetic TEST message. Map only its ID to a local alias in the [Core status configuration](../../../README.md#read-authorized-provider-status), for example `{"cz": {"sent-test-message": "123456"}}`. Keep the configuration file outside the repository.
3. Open Czechia in Core and read the status for the alias. Core returns the delivery state and recognized event types with UTC timestamps.

Core uses the official [GetDeliveryInfo SOAP operation](https://www.datovka-test.gov.cz/static/wsdl/v20/dm_info.wsdl) on the TEST endpoint. This operation has no pickup or delivery side effect on incoming messages. Core drops sender and recipient data and the free-text event descriptions from the output. The mailbox operator selects the outbound TEST message. See section 2.8.1 of the [official ISDS technical specification](https://testrs.gov.cz/smlouva/soubor/382322/WS_manipulace_s_datovymi_zpravami.pdf).

## Send one synthetic message between two TEST mailboxes

1. Use a sender authorized to send through the ISDS TEST web service with username and password authentication, and a second TEST mailbox your organization controls and can receive messages in. The destination is set locally. Core sends a single fixed TEST subject and a small plain-text test attachment. [TEST mailbox guide](https://datovka.gov.cz/info/cs/help/8.9.text.html) · [Operating rules and API access](https://info.mojedatovaschranka.cz/info/files/2143_Provozni_rad_ISDS.pdf)
2. In the operator's local environment configure `GOVAPI_CZ_STATUS_USERNAME`, `GOVAPI_CZ_STATUS_PASSWORD` and `GOVAPI_CZ_TEST_RECIPIENT`. From Core run the following with a dedicated private directory outside the checkouts. An existing `--status-config` can be included for other message and registry-reply aliases.

   ```powershell
   python serve.py --plugin plugins/cz.json --isds-test-state "<private-operation-directory>"
   ```

3. Select **Czechia → Send one message to TEST** and confirm the destination is your configured test mailbox. Core reserves a single operation before calling `CreateMessage` on the fixed TEST service. The short alias `my-test-message` becomes available to Core and the bot. Reopening the UI or repeating the request reuses the reservation. After a timeout, check the sender's sent mail using the local sender reference. Preserve the operation directory while investigating an unknown outcome.
4. Select **my-test-message → Check status**. Core calls `GetDeliveryInfo` for the assigned message ID and checks the returned recipient and sender reference against the reservation. In Bell, archive the provider's dated events while Core is running.

   ```powershell
   python bell.py --provider-events cz --reference my-test-message --environment test --organization pilot-office --db "<archive.sqlite>" --output "<feed.json>"
   ```

5. Restart Core with the same arguments and `--bell-feed "<feed.json>"`. Use `get_provider_status(country="cz", alias="my-test-message")` for status and `list_notifications(country="cz", reference="my-test-message")` for archived events. To run Core in read-only mode, set `GOVAPI_CZ_TEST_OPERATION_DIR` to the existing operation directory, use an external status mapping `{"cz":{"my-test-message":"isds-test-pilot"}}`, and start with `--status-config "<mapping.json>"` in place of the send flag.

The local browser pilot used the official TEST contracts to validate both requests and both responses. After two Bell syncs, the installed MCP reader returned the delivery status and its archived milestone. Reopening Core after a simulated provider timeout preserved the reservation. Provider acceptance requires a run with the operator's TEST mailboxes. [CreateMessage WSDL](https://www.datovka-test.gov.cz/static/wsdl/v20/dm_operations.wsdl) · [Message schema](https://www.datovka-test.gov.cz/static/wsdl/v20/dmBaseTypes.xsd) · [GetDeliveryInfo WSDL](https://www.datovka-test.gov.cz/static/wsdl/v20/dm_info.wsdl)

## Match a Registry of Contracts TEST reply

1. Use your organization's own ISDS TEST mailbox. For a new pilot message, prepare only synthetic content with the registry's publication form. The registry describes a manual TEST workflow. Place the resulting `zverejneni.xml` first as the main attachment, add the contract attachment(s) it names, and use the official registry TEST mailbox on `czebox.cz`. A submission can publish the record to the publicly accessible TEST register. The sender should check its sent mail before retrying an interrupted dispatch. [Official TEST procedure and destination](https://smlouvy.gov.cz/stranka/testovaci-prostredi) · [Publication contract and schemas](https://www.dia.gov.cz/cs/nase-cinnosti/na-cem-pracujeme/registr-smluv/popis-aplikacniho-rozhrani-informacniho-systemu-registru-smluv)
2. Use an already sent synthetic request and the resulting reply that your organization identified in its normal mailbox workflow. Keep both ISDS message IDs local. In the same status configuration, define a second alias, for example `{"cz":{"registry-pilot":"registry:<sent-message-id>/<reply-message-id>"}}`. Replace both placeholders with decimal IDs and keep any existing aliases. [Core setup](../../../README.md#read-authorized-provider-status)
3. With the configured credentials, start Core with `--plugin plugins/cz.json --status-config <absolute-local-file>`. Select **Czechia**, choose the registry alias and click **Check status**. Core makes a `GetDeliveryInfo` call for each known message, verifies that the original recipient and reply sender are the official TEST registry, verifies the returning destination, and matches the original message ID against the reply's `dmSenderRefNumber`. This metadata lookup does not enumerate the inbox or open a message. [Registry envelope rules, section 2.2](https://testrs.gov.cz/smlouva/soubor/237198/smlouva.pdf) · [ISDS delivery rules, sections 1.8.1 and 2.8.1](https://testrs.gov.cz/smlouva/soubor/382322/WS_manipulace_s_datovymi_zpravami.pdf)
4. **Registry reply matched** confirms that the registry issued a reply to this particular request. Core shows the mailbox delivery time when ISDS supplies it. To learn whether the registry accepted or rejected publication, inspect the machine-readable XML confirmation previously received in your authorized mailbox workflow. [Registry reply format](https://smlouvy.gov.cz/stranka/popis-aplikacniho-rozhrani-isrs)

Core's correlation and mismatch handling were exercised with local SOAP fixtures. A provider run requires an authorized TEST mailbox and the two IDs from one pilot transaction. The MCP bridge exposes the same read-only lookup by local alias.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
