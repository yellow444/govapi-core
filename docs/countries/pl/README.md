# Poland · PL

Sources reviewed November 29, 2026.

## Portal and interfaces

Poland's e-Doręczenia service provides electronic registered delivery. The User Agent API v3 connects an authorized organization's document management system to its mailbox. The Core plugin reads processing status for a sender-side dispatch task in the integration environment (INT). Proof of delivery is a separate operator record. [Official interfaces and UA OpenAPI](https://www.gov.pl/web/e-doreczenia/interfejsy-api)

## Read a dispatch task in Core

1. An organization representative requests INT access using the signed form, then applies for a test e-Delivery address (ADE) and connects its external system. The ministry publishes separate mailbox instructions for public and non-public organizations. [Access forms and onboarding](https://www.gov.pl/web/e-doreczenia/srodowisko-testowe-dla-podmiotow-publicznych-i-niepublicznych)
2. Use the registered system's signed client assertion to obtain an INT bearer token for the mailbox with permission to read messages. Set `GOVAPI_PL_STATUS_MAILBOX` to the raw ADE starting with `AE:PL-` and `GOVAPI_PL_STATUS_TOKEN` to the current access token in the Core process environment. Restart with a fresh token when it expires. [Official INT integration guide, sections 4.1–4.12](https://www.gov.pl/attachment/b0bbf5ef-8909-43ff-851d-d1183e96d02a)
3. Locate the `messageTaskId` recorded by your sending system for a synthetic INT dispatch. Map it to a neutral alias such as `test-dispatch` under `pl` in the status configuration file outside the checkout. Start Core with `--plugin plugins/pl.json --status-config <absolute-local-file>`. [Core setup](../../../README.md#read-authorized-provider-status)
4. Select **Poland**, choose the alias and click **Check status**. Core reads the UA API `messages/tasks/{messageTaskId}/status` resource. `PENDING` and `FINISHED` refer to dispatch task processing. The adapter opens no recipient mail and returns an empty event list. [UA API v3](https://www.gov.pl/web/e-doreczenia/interfejsy-api)

## Check an invoice as its buyer

The KSeF TEST buyer can compare its copy of one invoice to the original FA(3). Bell records the first successful local verification. [Buyer setup and live TEST evidence](KSEF_BUYER.md)

## Free and open-source alternatives

Poland also provides a separate public fiscal integration environment for e-invoice submission, processing status and the official UPO receipt. [KSeF TEST contract and pilot procedure](KSEF_TEST.md)

A third-party MIT-licensed PHP SDK covers mailbox operations and authentication. Its maintainers describe verification against official specifications and list live INT verification as outstanding. [Public PHP SDK](https://github.com/b44x/edoreczenia-php)

## Verification

The Core adapter was exercised with local synthetic responses from the UA API v3 contract. A provider run requires an approved INT mailbox, current token and its existing dispatch task.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
