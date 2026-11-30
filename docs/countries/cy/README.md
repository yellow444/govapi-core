# Cyprus · CY Notify for a public-sector service

CY Notify lets an enrolled government service send an email or SMS to a citizen or organization. A service can use it to send news about an application it manages. The sending service owns the application's case reference and its processing state. CY Notify documents a synchronous response for the message itself. [Official service overview](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/65/Overview)

## Connect a development account

1. The department's service owner identifies the sending service and requests a development Notification Client Account through the Connecting Digital Services team. The owner can designate an engineer and a recipient they control. Use the separate account provisioned for that environment. [DSF onboarding](https://dsf.dmrid.gov.cy/2025/07/30/dsf-onboarding-and-deployment-guide/) · [Service delivery guide](https://dsf.dmrid.gov.cy/2025/08/01/service-delivery-team-onboarding-and-service-delivery-guide/)
2. For a service outside the government network the documented TEST base URL is `https://cynotify.aztest.cyprus.gov.cy:8444/`. The official guide also identifies the internal network route. Both use HTTPS. The department supplies its notification account using HTTP Basic authentication. [Message specifications and environments](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/71/Message-Specifications)
3. For an approved operator check, send one synthetic text to one controlled mailbox using `POST /api/v1.0/notification/simple-message`. The JSON includes `Body`, `Channel` (choose `eMail`) and `Recipients`. A short subject is optional for email. The same service has a template-message operation and an SMS channel. The TEST account's permitted recipients and any delivery or billing conditions need confirmation from the service owner before use. [Simple message API](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/89/Simple-Message) · [Payload and reply fields](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/72/Data-Specifications)
4. Record the HTTP status and `X-RequestID` privately. The service documents that header on every response, including failures. A 200 indicates the request succeeded. The successful reply can contain `MessageId`, which the schema makes optional. For proof of delivery, the authorized operator can compare the administration view with the controlled mailbox. The public wiki identifies an administration interface. A per-message delivery API or callback remains unverified. [Response semantics](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/89/Simple-Message)

## Send one controlled TEST email from Core

An enrolled department’s designated integrator needs a TEST notification account, its approved outbound IP and permission from the mailbox controller for this synthetic check. Confirm the account’s permitted recipients and charges with the service owner. No public self-service credentials or free department delivery tier were established. [Official onboarding](https://dsf.dmrid.gov.cy/2025/07/30/dsf-onboarding-and-deployment-guide/) · [Gateway environment](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/71/Message-Specifications)

1. Create a private directory outside a Git checkout with access limited to the integration operator. In the Core process environment set `GOVAPI_CY_TEST_ACCOUNT`, `GOVAPI_CY_TEST_PASSWORD` and `GOVAPI_CY_TEST_RECIPIENT` from local protected settings. The recipient must be one controlled email address.
2. Start Core from its repository with `python serve.py --plugin plugins/cy.json --cy-notify-test-dir PRIVATE_DIRECTORY`. Open the displayed localhost address and choose **Cyprus → Send one TEST email**. The confirmation authorizes the fixed subject and synthetic body for the configured mailbox. The request goes only to the external TEST host listed above.
3. Select `my-cy-test-email` and check its status. Core reads the original synchronous response saved in the local SQLite journal. **Email request accepted by CY Notify TEST** means a 200 JSON response with a usable body `MessageId` and the documented `X-RequestID` header. An empty valid success object, an incomplete receipt, a rejection or an ambiguous transport outcome has its own status. Each journal reserves the attempt before transmission. Repeated clicks, process restarts and timeouts preserve that reservation. After an uncertain outcome, retain the journal and reconcile it with the gateway team before considering a new attempt.
4. To observe acceptance for one organization, run the following from GovAPI Bell. Substitute a local organization alias, the Core port and private file paths. Repeat the command to refresh. Bell keeps one entry with the original local observation time.

```sh
python bell.py --provider-events cy --environment test --organization department --reference my-cy-test-email --core-port CORE_PORT --db PRIVATE_BELL_DB --output PRIVATE_FEED
```

5. Restart Core with the same Cyprus directory, account, recipient and `--bell-feed PRIVATE_FEED`. Omit the password for read-only operation. In the local MCP client, call `get_provider_status` with country `cy` and alias `my-cy-test-email`, then `list_notifications` with country `cy` and the same reference. The notification’s `observed_at` is the first time Bell saw the matched receipt. Core and MCP expose the outcome under its local alias. Keep the journal, Bell database, export, address and identifiers local.

## Evidence and deferred operator check

The automated replay validates a synthetic request and response against the provider’s published Swagger models. It exercises Chromium confirmation, repeat and restart, one Bell observation and read-only MCP. A credentialed TEST exchange and mailbox arrival remain deferred. The documented gateway interface exposes sends and a service test. A per-message delivery lookup or callback was not established. [Official Swagger download under Message Specifications](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/71/Message-Specifications) · [Simple Message response](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/89/Simple-Message)

For the deferred acceptance check, the enrolled department’s authorized operator uses the approved TEST account and one consented mailbox. Choose a private journal and confirm once. Compare Core’s state with the saved HTTP code, `request_id` and `message_id` in the journal’s `attempt` table. The gateway administrator can reconcile the trace. The mailbox controller checks actual arrival of the matching synthetic subject and body independently and records its observed time privately. Missing receipt evidence or an empty inbox should be recorded as observed. [Human test queue](../../project/HUMAN_TEST_QUEUE.md)

## Public alternatives and source

The government's public .NET REST template demonstrates authentication, API versioning and sample endpoints. The repository includes an MIT license and a non-production usage statement in its README. Source and pricing for the deployed CY Notify gateway remain unconfirmed. [Government REST template](https://github.com/gov-cy/dsf-api-template-net6) · [Official service overview](https://dev.azure.com/cyprus-gov-cds/Documentation/_wiki/wikis/Documentation/65/Overview)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
