# Italy · App IO

The App IO plugin shows the sending status of one message from an authorized service. A processed message is available in the recipient's IO app. Read and payment information belong to separate Premium features. [Get Message](https://developer.pagopa.it/app-io/guides/io-guida-tecnica/api-e-specifiche/api-messaggi/get-message)

## Read an existing test-service message

1. Use your organization's test service and an approved test recipient. Testing an unpublished service uses the ordinary App IO infrastructure and a registered IO user. Select a message your service has already sent to that user. [Testing a service](https://developer.pagopa.it/app-io/guides/io-guida-tecnica/funzionalita/pubblicare-un-servizio/provare-un-servizio-in-test) · [Managing access](https://developer.pagopa.it/it/app-io/guides/accordi-adesione/v1.0/integrazione-tecnologica/gestione-dei-permessi)
2. Set `GOVAPI_IT_STATUS_KEY` to the service's API subscription key in the Core environment. In a status configuration file outside the checkout, add an `it` entry mapping a neutral alias to `<uppercase test recipient fiscal code>/<message ID>`. The operator requires both values. Use the message ID from the sender's existing receipt. [Sender instructions](https://developer.pagopa.it/it/app-io/guides/supporto-agli-enti/v1.0/messaggi/indice-dei-tutorial-e-dei-casi-duso/come-sapere-se-un-messaggio-e-stato-recapitato)
3. Start Core with `--plugin plugins/it.json --status-config <absolute-local-file>`. Select **Italy**, choose the alias and click **Check status**. Core calls the sender's Get Message operation, matches both identifiers and displays only the standard sending status. The underlying response can contain message content, which the adapter discards. [Core setup](../../../README.md#read-authorized-provider-status) · [Get Message](https://developer.pagopa.it/en/app-io/guides/io-technical-guide/apis-and-specifications/message-api/get-message)

## Public code and verification

PagoPA publishes the IO mobile app and its messaging backend. The sender API requires an onboarded service. [IO mobile app](https://github.com/pagopa/io-app) · [IO messaging backend](https://github.com/pagopa/io-messages)

Core's response handling was exercised with synthetic fixtures. Provider verification requires the service key and an authorized recipient/message pair.

## Send one message to the sandbox citizen

A developer registered for the IO sandbox can test standard messaging with the synthetic citizen designated by PagoPA. This uses the shared IO gateway. Use the sandbox subscription and **its own service ID**. The gateway may send a notification to the email address registered by that developer. The pilot requires no action from a citizen or from that mailbox. PagoPA says it plans to retire the legacy developer portal, so confirm that your institution still has access to this sandbox entitlement. [PagoPA sandbox registration](https://developer.pagopa.it/en/app-io/guides/io-technical-guide/initial-setup/registration-as-a-portal-developer) · [Official IO API contract](https://raw.githubusercontent.com/teamdigitale/io-functions-services/master/openapi/index.yaml)

1. Select one organization and create an empty private directory outside every Git checkout. Set `GOVAPI_IT_SANDBOX_KEY` and `GOVAPI_IT_SANDBOX_SERVICE` in the Core process environment from your sandbox subscription. Copy the exact synthetic fiscal code from [PagoPA’s sandbox registration guide](https://developer.pagopa.it/en/app-io/guides/io-technical-guide/initial-setup/registration-as-a-portal-developer) into the local environment variable `GOVAPI_IT_TEST_RECIPIENT`. Core verifies its SHA-256 against the published fixture before opening the journal or connecting. The existing status-only configuration uses its own `GOVAPI_IT_STATUS_KEY`.
2. Start Core from its checkout. Replace the path with the private directory.

   ```sh
   python serve.py --plugin plugins/it.json --io-sandbox-dir "/absolute/path/to/io-pilot"
   ```

3. Open the displayed loopback URL. Select **Italy**, choose **Send one sandbox message** and confirm. Core checks the fixed citizen's sender preference before submitting one fixed standard message. The form accepts no address, payment or custom message. A 201 response with a message ID records creation. A lost or uncertain creation response leaves an **Outcome unknown** journal entry. Keep this directory and reconcile the attempt with your service administrator before any further send.
4. Select **my-io-test** and **Check status**. Core matches the stored message ID, the sandbox citizen, the sender service and the submitted content. It displays the current sending status and the provider's creation time. `PROCESSED` means IO has made the message available in its app. The creation timestamp refers to message creation regardless of its current state. [Get Message fields and states](https://developer.pagopa.it/en/app-io/guides/io-technical-guide/apis-and-specifications/message-api/get-message)
5. From the Bell checkout, archive the matched creation for the organization. Use external paths and repeat with the same database to check that the count stays at one.

   ```sh
   python bell.py --provider-events it --reference my-io-test --organization local-team --environment test --db "/absolute/path/to/io-pilot/bell.sqlite" --output "/absolute/path/to/io-pilot/bell.json"
   ```

6. Restart Core with the same arguments and add `--bell-feed "/absolute/path/to/io-pilot/bell.json"`. The read-only MCP tools are `get_provider_status(country="it", alias="my-io-test")` and `list_notifications(country="it", reference="my-io-test")`. Bell shows **Sandbox message created**. Delivery to an inbox, app open, and reading are separate operations.

### Verification

The public profile endpoint returned HTTP 401 to an unauthenticated GET. With a synthetic PagoPA transport, the loopback UI endpoint submitted one message, Core read its matched status and two Bell imports added one then zero events. After restarting Core, an installed MCP wheel read the status and the original creation time. A separate exercise confirmed that a lost response leaves the journal locked against resubmission. No credentialed submission was exercised.

**Pending operator check.** An institution's registered IO sandbox developer with a sandbox-only subscription and its service ID runs steps 1–6. Confirm that the test citizen permits the sender, that one submission is created, that the matched status and creation date are returned and that two Bell imports retain one event. Record the result and access date without copying the key, service or message identifier into the project.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
