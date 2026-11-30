# Finland · FI

Core supports the City of Helsinki's public feedback service and the Suomi.fi Messages organization QA service. For a city feedback request, see [Track published Helsinki feedback](HELSINKI_FEEDBACK.md).

## Portal and interfaces

Suomi.fi Messages delivers electronic or paper correspondence on behalf of participating organizations. Its REST API exposes an organization event stream. Core reads QA events from that stream and correlates them locally to the configured service and sent message. [REST API](https://kehittajille.suomi.fi/services/messages/technical-description/rest-api) · [Monitoring message states](https://kehittajille.suomi.fi/services/messages/functionalities/monitoring-the-state-information-of-messages)

## Read outbound events for a QA message

1. Complete DVV's QA onboarding for the organization. The system must use a network address allowed by the agency. Select an existing synthetic message sent by your organization's service. DVV supplies identities for integration testing. [QA onboarding and tests](https://kehittajille.suomi.fi/services/messages/deployment/technical-deployment/testing-instructions) · [Network restrictions](https://kehittajille.suomi.fi/topical/changes-to-the-suomi-fi-messages-rest-api-tls-1-3-recommendation-and-ip-address-restrictions)
2. Obtain an access token from the QA `/v1/token` endpoint using your system credentials. In the Core process environment set `GOVAPI_FI_STATUS_TOKEN` and `GOVAPI_FI_STATUS_SERVICE` to the current token and sender service ID. Restart Core with a fresh token after expiry. [QA OpenAPI](https://api.messages-qa.suomi.fi/docs/messages-api.yaml)
3. Under `fi` in your local status configuration outside the checkout, map a neutral alias to the numeric `messageId` from a previously sent QA message. Use a JSON string for the ID. Start Core with `--plugin plugins/fi.json --status-config <absolute-local-file>`. [Core setup](../../../README.md#read-authorized-provider-status)
4. Select **Finland**, choose the alias and click **Check status**. Core reads pages from `GET /v2/events` until the API returns an empty page. Only outbound event names and UTC timestamps matching the configured service and message are displayed. The latest observed event appears as the status. The provider retains events for 60 days. [Official monitoring procedure](https://kehittajille.suomi.fi/services/messages/functionalities/monitoring-the-state-information-of-messages) · [QA OpenAPI](https://api.messages-qa.suomi.fi/docs/messages-api.yaml)

Core keeps its own continuation token and matching events in memory. A lookup that reaches eight nonempty pages reports unavailable. Repeat the lookup to continue from the saved position. A complete scan with zero matching events also reports unavailable. Restarting Core rereads the retained stream. Incoming message content and recipient identifiers stay outside the result.

## Free and open-source alternatives

DVV publishes the QA OpenAPI and lists commercial and organizational integration options. A freely licensed sender client for the current REST contract has yet to be established here. [QA OpenAPI](https://api.messages-qa.suomi.fi/docs/messages-api.yaml) · [System provider options](https://kehittajille.suomi.fi/services/messages/deployment/standard-software-and-messages-deployment)

## Verification

The adapter was exercised with synthetic multipage QA responses. A provider run requires a whitelisted address, a current system token and an existing synthetic message from that service.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
