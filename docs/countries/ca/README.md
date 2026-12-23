# Canada · GC Notify and GC Forms

GC Notify lets Canadian federal public servants send email and text messages. The status API reports delivery for messages already sent by their service. The sending department owns the underlying application or decision. [GC Notify](https://notification.canada.ca/) · [Status API](https://documentation.notification.canada.ca/en/status.html)

## Read and archive one delivery

1. Obtain a test key from an authorized service and select a queryable test notification created through the integration testing workflow. Keep the key and notification UUID locally. [Testing guidance](https://documentation.notification.canada.ca/en/testing.html)
2. Set `GOVAPI_CA_STATUS_KEY` in the environment of Core. In a JSON file outside the checkout, map a neutral alias under `ca` to the notification UUID. Start Core with `--plugin plugins/ca.json --status-config <absolute-local-file>`.
3. Select **Canada**, choose the alias and click **Check status**. To keep a record of delivery changes, run Bell for that alias and connect its local export to Core. The timestamp in the Bell archive records when the operator first observed that state. [Bell setup](../../../README.md#show-notify-delivery-in-bell)

## Free service and public source

GC Notify offers eligible federal services a free annual email and SMS allowance and publishes its API backend. GovAPI adds a local delivery archive and read-only access for a bot alongside other countries. [Hosted service and allowances](https://notification.canada.ca/) · [Public backend](https://github.com/cds-snc/notification-api)

The adapter and archive have been exercised with local synthetic responses. A provider run requires a service test key and a queryable notification.

## GC Forms · departmental form intake

People submit responses through a department's published web form. After publication, the form team can grant access to those responses to individual GC Forms account holders within the same department or agency. An authorized departmental integration can retrieve responses once the team enables API delivery for that form and provisions credentials. The API uses a short-lived access token scoped to the form. [Response access in GC Forms](https://articles.alpha.canada.ca/forms-formulaires/collaborating-in-gc-forms/) · [API setup](https://cds-snc.github.io/forms-api/getting-started/) · [Authentication](https://cds-snc.github.io/forms-api/authentication/)

With authorized access, a future Bell reader could poll `GET /forms/{formID}/submission/new` and record when it first sees a submission. It could deduplicate entries using a local reference derived from the form and submission reference, and keep the provider's submission time (`createdAt`) separate from Bell's first observation. The list supplies the metadata for this check, so Bell could leave answers and attachments in GC Forms. The API returns the 100 oldest submissions still marked New. A backlog can hide recent entries, and a missing entry leaves receipt of the submission unconfirmed. [List new submissions](https://cds-snc.github.io/forms-api/making-requests/#retrieving-new-form-submissions)

Bell would leave retrieval confirmation to the department's existing workflow. Confirmation changes the submission state and is part of the response removal workflow. A listed entry establishes form intake. Processing status, a decision, and delivery of a notice to the applicant each require a separate source. The existing GC Notify path can track a separately sent message when the team already has a queryable message reference. GC Forms evidence is `source_only` pending an authorized provider check. [GC Forms request and confirmation semantics](https://cds-snc.github.io/forms-api/making-requests/) · [Bell's GC Notify workflow](https://github.com/yellow444/govapi-bell/blob/main/SINGLE_ORGANIZATION.md#5-observe-a-notify-delivery)
