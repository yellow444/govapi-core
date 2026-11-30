# Norway · NO

Sources verified November 25, 2026.

## Portal and interfaces

Altinn Dialogporten brings together the dialogues of different departments, Altinn Correspondence has a guide for system vendors, describes the authorization and test interfaces. [OpenAPI Dialogporten](https://docs.altinn.studio/en/dialogporten/reference/openapi/) · [Correspondence for Supplier](https://docs.altinn.studio/en/correspondence/getting-started/developer-guides/systemprovider/)

## Core and Bell use cases

Core can read an owned dialog's aggregate status through the service-owner API in TT02, the staging environment Altinn recommends for integration. Set `GOVAPI_NO_STATUS_TOKEN` to a TT02 Maskinporten access token with the `digdir:dialogporten.serviceprovider` scope. The organization must be an authorized service owner or an authorized delegated supplier. Configure the owned dialog UUID under a neutral alias with `--status-config` and load `plugins/no.json`. [Core setup](../../../README.md#read-authorized-provider-status) · [Dialogporten authentication](https://docs.altinn.studio/en/dialogporten/user-guides/authenticating/) · [Staging OpenAPI](https://docs.altinn.studio/en/dialogporten/reference/openapi/)

The adapter calls the fixed service-owner GET endpoint without the `EndUserId` parameter. The official handler writes a seen entry only when that parameter is supplied. Core exposes the aggregate status and an empty event list. Bell aggregation remains a separate integration. An authenticated TT02 run requires an authorized service owner and dialog. [Service-owner GET implementation](https://github.com/Altinn/dialogporten/blob/main/src/Digdir.Domain.Dialogporten.Application/Features/V1/ServiceOwner/Dialogs/Queries/Get/GetDialogQuery.cs)

## Free and open-source alternatives

Altinn publishes its Correspondence implementation, a local Docker setup and sample requests. Digdir's 2027 service-owner tariff lists NOK 0.8452 per message excluding VAT. A charge for this specific TT02 exercise has not been established. [Official source and examples](https://github.com/Altinn/altinn-correspondence) · [Digdir pricing](https://samarbeid.digdir.no/felleslosninger/faq-og-informasjon-om-nye-priser-altinn-tjenester/3604)

Dialogporten source under MIT. There's a system vendor demo application. Access to a particular recipient's data depends on registration and the rights granted. [Code.](https://github.com/altinn/dialogporten) · [Example](https://docs.altinn.studio/en/authorization/guides/system-vendor/system-user/democlient/)

## Open questions

Permissions for a specific type of correspondence and the utility of an external queue over the platform’s capabilities.

## Proposed TT02 pilot for one service-owner message

This is a documented candidate for Core and Bell. A credentialed operator run is pending. The existing GovAPI reader above handles Dialogporten. [Correspondence service-owner guide](https://docs.altinn.studio/en/correspondence/getting-started/developer-guides/serviceowner/)

1. An authorized service owner selects its published TT02 Correspondence resource and one synthetic Tenor recipient. Direct Maskinporten authentication requires both `altinn:serviceowner` and `altinn:correspondence.write`. The documented Altinn token-exchange alternative uses `altinn:correspondence.write`. An end-user software vendor can ask the service desk to provide an incoming test message. [Service owner](https://docs.altinn.studio/en/correspondence/getting-started/developer-guides/serviceowner/) · [System vendor and test recipients](https://docs.altinn.studio/en/correspondence/getting-started/developer-guides/systemprovider/)
2. Confirm a fixed message locally and persist its sender reference, content digest and a single GUID `idempotentKey` before sending. On `platform.tt02.altinn.no`, use `POST /correspondence/api/v1/correspondence` for one recipient. Omit attachments and email/SMS notifications. Match the sole returned recipient and save its `correspondenceId`. If a receipt is lost or the API returns 409/1034, look up the original via `GET /correspondence/api/v1/correspondence?resourceId=<resource>&role=Sender&idempotentKey=<key>`. Accept only one matching record. Altinn retains the key indefinitely and does not compare message bodies on a collision. [Idempotency and recovery](https://docs.altinn.studio/en/correspondence/getting-started/developer-guides/idempotency/)
3. With sender access, call `GET /correspondence/api/v1/correspondence/{correspondenceId}/details`. Match the identifier, resource, recipient and sender reference. Check the current state and the `Published` entry's `statusChanged` in `statusHistory`. That timestamp establishes availability to the recipient. A recipient-side GET can itself record access. The proposed Bell check polls only as sender and retains one publication event after a repeat and restart. [API controller](https://github.com/Altinn/altinn-correspondence/blob/main/src/Altinn.Correspondence.API/Controllers/CorrespondenceController.cs) · [Sender and recipient behavior](https://github.com/Altinn/altinn-correspondence/blob/main/src/Altinn.Correspondence.Application/GetCorrespondenceDetails/GetCorrespondenceDetailsHandler.cs)
4. For the deferred human check, the operator first records the sender result, then signs into `af.tt02.altinn.no` as the test recipient to verify the message. A future webhook integration can match the official event's `resourceinstance` to the same correspondence ID. Altinn has deprecated its sender-side publication webhook and documents the recipient event as its replacement. [Official test procedure](https://docs.altinn.studio/en/correspondence/getting-started/developer-guides/serviceowner/) · [Event contract](https://docs.altinn.studio/en/correspondence/getting-started/developer-guides/events/)
