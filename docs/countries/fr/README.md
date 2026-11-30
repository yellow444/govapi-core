# France · Démarche numérique

Core supports reading the status of one authorized dossier through the published Démarche numérique GraphQL endpoint. Use the number of a dossier in a procedure you administer or operate.

1. Obtain a read-only API token from the procedure administrator. Limit it to the selected procedures and set it locally through `GOVAPI_FR_STATUS_TOKEN`. [Authentication and token scopes](https://doc.demarche.numerique.gouv.fr/api-graphql/jeton-dauthentification)
2. Choose a synthetic dossier in an authorized procedure. Map a local alias to its number in a file outside the Core checkout and pass the file with `--status-config`. For example, `{"fr": {"test-dossier": "123456"}}` uses a placeholder number. [Core setup](../../../README.md#read-authorized-provider-status)
3. Read the normalized status and available milestones using the local alias. The GraphQL request uses the configured dossier number and asks only for the state and timestamps for filing, review and processing. The result represents those recorded dates. [Single-dossier query](https://doc.demarche.numerique.gouv.fr/api-graphql/cas-dusages-exemple-dimplementation/recuperer-un-dossier) · [Dossier schema](https://demarche.numerique.gouv.fr/graphql/schema/types/Dossier)

The adapter was verified against local response fixtures. Live provider verification requires a scoped token and an authorized synthetic dossier. The official endpoint is the provider's production service.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
