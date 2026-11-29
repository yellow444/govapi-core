# Czechia · CZ

Sources reviewed November 29, 2026.

## Portal and interfaces

| System | Available operation | Access and source |
|---|---|---|
| Datové schránky, ISDS | Legally significant electronic correspondence, separate web services for applications | Box authorization and user role: The official help describes how to connect a third-party application via a mobile key. [Portal](https://datovka.gov.cz/) · [Third-party annexes](https://datovka.gov.cz/info/cs/help/15.3.text.html) |
| Public Technical Documentation of ISDS | Customer Integration, Technical Help and Examples | From the official certificate, a transition to the developer support center is available. [ISDS documentation](https://datovka.gov.cz/info/cs/help/15.3.text.html) |

## Core and Bell

Core reads delivery metadata in ISDS TEST. It can also correlate the registry's reply envelope with a previously sent request. A Bell importer for Czech correspondence remains a separate integration.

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

## Match a Registry of Contracts TEST reply

1. Use your organization's own ISDS TEST mailbox. For a new pilot message, prepare only synthetic content with the registry's publication form. The registry describes a manual TEST workflow. Place the resulting `zverejneni.xml` first as the main attachment, add the contract attachment(s) it names, and use the official registry TEST mailbox on `czebox.cz`. A submission can publish the record to the publicly accessible TEST register. The sender should check its sent mail before retrying an interrupted dispatch. [Official TEST procedure and destination](https://smlouvy.gov.cz/stranka/testovaci-prostredi) · [Publication contract and schemas](https://www.dia.gov.cz/cs/nase-cinnosti/na-cem-pracujeme/registr-smluv/popis-aplikacniho-rozhrani-informacniho-systemu-registru-smluv)
2. Use an already sent synthetic request and the resulting reply that your organization identified in its normal mailbox workflow. Keep both ISDS message IDs local. In the same status configuration, define a second alias, for example `{"cz":{"registry-pilot":"registry:<sent-message-id>/<reply-message-id>"}}`. Replace both placeholders with decimal IDs and keep any existing aliases. [Core setup](../../../README.md#read-authorized-provider-status)
3. With the configured credentials, start Core with `--plugin plugins/cz.json --status-config <absolute-local-file>`. Select **Czechia**, choose the registry alias and click **Check status**. Core makes a `GetDeliveryInfo` call for each known message, verifies that the original recipient and reply sender are the official TEST registry, verifies the returning destination, and matches the original message ID against the reply's `dmSenderRefNumber`. This metadata lookup does not enumerate the inbox or open a message. [Registry envelope rules, section 2.2](https://testrs.gov.cz/smlouva/soubor/237198/smlouva.pdf) · [ISDS delivery rules, sections 1.8.1 and 2.8.1](https://testrs.gov.cz/smlouva/soubor/382322/WS_manipulace_s_datovymi_zpravami.pdf)
4. **Registry reply matched** confirms that the registry issued a reply to this particular request. Core shows the mailbox delivery time when ISDS supplies it. To learn whether the registry accepted or rejected publication, inspect the machine-readable XML confirmation previously received in your authorized mailbox workflow. [Registry reply format](https://smlouvy.gov.cz/stranka/popis-aplikacniho-rozhrani-isrs)

Core's correlation and mismatch handling were exercised with local SOAP fixtures. A provider run requires an authorized TEST mailbox and the two IDs from one pilot transaction. The MCP bridge exposes the same read-only lookup by local alias.
