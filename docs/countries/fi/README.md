# Finland · FI

Core reads public Finnish Trade Register company status, published Helsinki feedback status and Suomi.fi Messages organization QA events. See [PRH company status](PRH_COMPANY_STATUS.md) or [Track published Helsinki feedback](HELSINKI_FEEDBACK.md).

## Portal and interfaces

Suomi.fi Messages delivers electronic or paper correspondence on behalf of participating organizations. Its REST API exposes an organization event stream. Core reads QA events from that stream and correlates them locally to the configured service and sent message. [REST API](https://kehittajille.suomi.fi/services/messages/technical-description/rest-api) · [Monitoring message states](https://kehittajille.suomi.fi/services/messages/functionalities/monitoring-the-state-information-of-messages)

## Read outbound events for a QA message

1. Complete DVV's QA onboarding for the organization. The system must use a network address allowed by the agency. Select an existing synthetic message sent by your organization's service. DVV supplies identities for integration testing. [QA onboarding and tests](https://kehittajille.suomi.fi/services/messages/deployment/technical-deployment/testing-instructions) · [Network restrictions](https://kehittajille.suomi.fi/topical/changes-to-the-suomi-fi-messages-rest-api-tls-1-3-recommendation-and-ip-address-restrictions)
2. Obtain an access token from the QA `/v1/token` endpoint using your system credentials. In the Core process environment set `GOVAPI_FI_STATUS_TOKEN` and `GOVAPI_FI_STATUS_SERVICE` to the current token and sender service ID. Restart Core with a fresh token after expiry. [QA OpenAPI](https://api.messages-qa.suomi.fi/docs/messages-api.yaml)
3. Under `fi` in your local status configuration outside the checkout, map a neutral alias to the numeric `messageId` from a previously sent QA message. Use a JSON string for the ID. Start Core with `--plugin plugins/fi.json --status-config <absolute-local-file>`. [Core setup](../../../README.md#read-authorized-provider-status)
4. Select **Finland**, choose the alias and click **Check status**. Core reads pages from `GET /v2/events` until the API returns an empty page. Only outbound event names and UTC timestamps matching the configured service and message are displayed. The latest observed event appears as the status. The provider retains events for 60 days. [Official monitoring procedure](https://kehittajille.suomi.fi/services/messages/functionalities/monitoring-the-state-information-of-messages) · [QA OpenAPI](https://api.messages-qa.suomi.fi/docs/messages-api.yaml)

Core keeps its own continuation token and matching events in memory. A lookup that reaches eight nonempty pages reports unavailable. Repeat the lookup to continue from the saved position. A complete scan with zero matching events also reports unavailable. Restarting Core rereads the retained stream. Incoming message content and recipient identifiers stay outside the result.

## Free and open-source alternatives

DVV says deployment and sending electronic messages through Suomi.fi Messages are free for eligible client organizations. This does not make the whole integration cost-free: the organization pays to build and maintain its connection and any supplier software, and it pays for paper delivery through the printing, enveloping and distribution service. The official integration route is for public-sector organizations with a duty or right to use the service; private actors qualify only when performing a public task. This is a usable free electronic-message route for an eligible organization, not a free anonymous API or a free software client. [Eligibility and deployment](https://www.suomi.fi/services/deployment-of-suomi-fi-messages-in-an-organisation-digital-and-population-data-services-agency/5a6ab4a9-e6cb-4069-96c6-446cf0e0d538) · [Official cost breakdown, updated 11 September 2026](https://kehittajille.suomi.fi/services/messages/deployment) · [FAQ, updated 29 May 2026](https://kehittajille.suomi.fi/services/messages/frequently-asked-questions)

The QA OpenAPI is available to read, but an open-source client license for the current REST API was not established in this review. A published API contract does not itself license a client implementation. [QA OpenAPI](https://api.messages-qa.suomi.fi/docs/messages-api.yaml) · [System provider options](https://kehittajille.suomi.fi/services/messages/deployment/standard-software-and-messages-deployment)

## Verification

The adapter was exercised with synthetic multipage QA responses. A provider run requires a whitelisted address, a current system token and an existing synthetic message from that service.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
