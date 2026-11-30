# United Kingdom · GOV.UK Notify

For a business filing pilot, the UK plugin can also submit one synthetic nine-box VAT return in HMRC's stateful sandbox and match its processing receipt to the filed values. [HMRC VAT setup](HMRC_VAT.md)

GOV.UK Forms accepts forms. Notify sends emails, SMS and letters for eligible public-sector services and exposes message delivery status to the sender. A department needs a separate source to expose the processing status of an application. [GOV.UK Forms](https://www.forms.service.gov.uk/about) · [Notify REST API](https://docs.notifications.service.gov.uk/rest-api.html)

## Read and archive one delivery

1. Obtain the authorized service's test key and choose a queryable synthetic notification. Use the integration testing guidance for the message channel. [Testing](https://docs.notifications.service.gov.uk/rest-api.html#integration-testing) · [Eligibility](https://www.notifications.service.gov.uk/features/who-can-use-notify)
2. Set `GOVAPI_GB_STATUS_KEY` for Core and map a local alias under `gb` to that notification's UUID in a file outside the checkout. Start Core with `--plugin plugins/gb.json --status-config <absolute-local-file>`.
3. Select **United Kingdom**, choose the alias and click **Check status**. Bell can archive each distinct observed state for the same message. Connect the export to Core to read it from the notifications view or your bot. [Bell setup](../../../README.md#show-notify-delivery-in-bell)

## Free service and public source

Eligible services can send email free of charge. SMS has an allowance and letters are chargeable. Both Notify's API and GOV.UK Forms have published source. [Notify pricing](https://www.notifications.service.gov.uk/pricing) · [Notify backend](https://github.com/alphagov/notifications-api) · [Forms](https://github.com/govuk-forms/forms)

The adapter and archive have been exercised with local synthetic responses. A provider run requires an authorized test key and a queryable notification.

## Northern Ireland VAT registration for EU goods trade

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
