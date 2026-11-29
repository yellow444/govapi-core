# Norway · NO

Sources verified November 25, 2026.

## Portal and interfaces

Altinn Dialogporten brings together the dialogues of different departments, Altinn Correspondence has a guide for system vendors, describes the authorization and test interfaces. [OpenAPI Dialogporten](https://docs.altinn.studio/en/dialogporten/reference/openapi/) · [Correspondence for Supplier](https://docs.altinn.studio/en/correspondence/getting-started/developer-guides/systemprovider/)

## Core and Bell use cases

Core can read an owned dialog's aggregate status through the service-owner API in TT02, the staging environment Altinn recommends for integration. Set `GOVAPI_NO_STATUS_TOKEN` to a TT02 Maskinporten access token with the `digdir:dialogporten.serviceprovider` scope. The organization must be an authorized service owner or an authorized delegated supplier. Configure the owned dialog UUID under a neutral alias with `--status-config` and load `plugins/no.json`. [Core setup](../../../README.md#read-authorized-provider-status) · [Dialogporten authentication](https://docs.altinn.studio/en/dialogporten/user-guides/authenticating/) · [Staging OpenAPI](https://docs.altinn.studio/en/dialogporten/reference/openapi/)

The adapter calls the fixed service-owner GET endpoint without the `EndUserId` parameter. The official handler writes a seen entry only when that parameter is supplied. Core exposes the aggregate status and an empty event list. Bell aggregation remains a separate integration. An authenticated TT02 run requires an authorized service owner and dialog. [Service-owner GET implementation](https://github.com/Altinn/dialogporten/blob/main/src/Digdir.Domain.Dialogporten.Application/Features/V1/ServiceOwner/Dialogs/Queries/Get/GetDialogQuery.cs)

## Free and open-source alternatives

Dialogporten source under MIT. There's a system vendor demo application. Access to a particular recipient's data depends on registration and the rights granted. [Code.](https://github.com/altinn/dialogporten) · [Example](https://docs.altinn.studio/en/authorization/guides/system-vendor/system-user/democlient/)

## Open questions

Permissions for a specific type of correspondence and the utility of an external queue over the platform’s capabilities.
