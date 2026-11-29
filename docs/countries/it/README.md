# Italy · App IO

The App IO plugin shows the sending status of one message from an authorized service. A processed message is available in the recipient's IO app. Read and payment information belong to separate Premium features. [Get Message](https://developer.pagopa.it/app-io/guides/io-guida-tecnica/api-e-specifiche/api-messaggi/get-message)

## Read an existing test-service message

1. Use your organization's test service and an approved test recipient. Testing an unpublished service uses the ordinary App IO infrastructure and a registered IO user. Select a message your service has already sent to that user. [Testing a service](https://developer.pagopa.it/app-io/guides/io-guida-tecnica/funzionalita/pubblicare-un-servizio/provare-un-servizio-in-test) · [Managing access](https://developer.pagopa.it/it/app-io/guides/accordi-adesione/v1.0/integrazione-tecnologica/gestione-dei-permessi)
2. Set `GOVAPI_IT_STATUS_KEY` to the service's API subscription key in the Core environment. In a status configuration file outside the checkout, add an `it` entry mapping a neutral alias to `<uppercase test recipient fiscal code>/<message ID>`. The operator requires both values. Use the message ID from the sender's existing receipt. [Sender instructions](https://developer.pagopa.it/it/app-io/guides/supporto-agli-enti/v1.0/messaggi/indice-dei-tutorial-e-dei-casi-duso/come-sapere-se-un-messaggio-e-stato-recapitato)
3. Start Core with `--plugin plugins/it.json --status-config <absolute-local-file>`. Select **Italy**, choose the alias and click **Check status**. Core calls the sender's Get Message operation, matches both identifiers and displays only the standard sending status. The underlying response can contain message content, which the adapter discards. [Core setup](../../../README.md#read-authorized-provider-status) · [Get Message](https://developer.pagopa.it/en/app-io/guides/io-technical-guide/apis-and-specifications/message-api/get-message)

## Public code and verification

PagoPA publishes the IO mobile app and its messaging backend. The sender API requires an onboarded service. [IO mobile app](https://github.com/pagopa/io-app) · [IO messaging backend](https://github.com/pagopa/io-messages)

Core's response handling was exercised with synthetic fixtures. Provider verification requires the service key and an authorized recipient/message pair.
