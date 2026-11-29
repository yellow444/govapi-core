# Canada · GC Notify

GC Notify lets Canadian federal public servants send email and text messages. The status API reports delivery for messages already sent by their service. The sending department owns the underlying application or decision. [GC Notify](https://notification.canada.ca/) · [Status API](https://documentation.notification.canada.ca/en/status.html)

## Read and archive one delivery

1. Obtain a test key from an authorized service and select a queryable test notification created through the integration testing workflow. Keep the key and notification UUID locally. [Testing guidance](https://documentation.notification.canada.ca/en/testing.html)
2. Set `GOVAPI_CA_STATUS_KEY` in the environment of Core. In a JSON file outside the checkout, map a neutral alias under `ca` to the notification UUID. Start Core with `--plugin plugins/ca.json --status-config <absolute-local-file>`.
3. Select **Canada**, choose the alias and click **Check status**. To keep a record of delivery changes, run Bell for that alias and connect its local export to Core. The timestamp in the Bell archive records when the operator first observed that state. [Bell setup](../../../README.md#show-notify-delivery-in-bell)

## Free service and public source

GC Notify offers eligible federal services a free annual email and SMS allowance and publishes its API backend. GovAPI adds a local delivery archive and read-only access for a bot alongside other countries. [Hosted service and allowances](https://notification.canada.ca/) · [Public backend](https://github.com/cds-snc/notification-api)

The adapter and archive have been exercised with local synthetic responses. A provider run requires a service test key and a queryable notification.
