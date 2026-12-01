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

## Read a public food hygiene rating

The FSA publishes the latest rating for establishments in England, Wales and Northern Ireland (FHRS) and Scotland (FHIS). The rating reflects the inspection result; it is not an application status or proof that an inspection notice reached the business. The free v2 API accepts a numeric FHRSID and requires no registration. An ID is a current directory selector, not a durable identity guarantee if local authority records are merged or reused. [FSA API v2](https://api.ratings.food.gov.uk/Help/Api/GET-Establishments-id) · [FSA rating vocabulary](https://ratings.food.gov.uk/open-data-resources/documents/api-guidance.pdf#page=20) · [Open data and update notes](https://ratings.food.gov.uk/open-data)

1. Put the exact published ID in a local alias as `fhrs:<numeric-id>` in the existing `gb` status configuration. This route does not need a Notify key. Keep IDs and business details in the local configuration.
2. Select the United Kingdom alias and check the rating. Core shows the scheme, source rating, rating date when supplied, and its own read time. `NewRatingPending` means the FSA marks an unpublished update; it does not establish a specific notification, delivery or appeal outcome.
3. Attribute the data to the Food Standards Agency and link the [FSA open data page](https://ratings.food.gov.uk/open-data) and [Open Government Licence v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Ratings can change; consult the FSA source for the current entry. The FSA logo and rating badge are not included.

One public FHRS record was matched through the Core MCP stdio reader on 2026-12-01 at 21:26:43 UTC. The source rating date was kept separate from that read time, and the returned `NewRatingPending` flag was false. This read did not establish whether an individual notice was sent or received; it created no Bell observation and was not a provider TEST. The public evidence omits the establishment ID, business name, rating and source rating date.
