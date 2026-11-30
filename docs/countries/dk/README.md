# Denmark · Parliamentary resolution status

To keep the first time Bell observes each Danish parliamentary stage, assign the chosen proposal a fixed alias separate from the rotating public sample. [Public status observations](../../PUBLIC_STATUS_OBSERVATIONS.md)

Folketinget publishes parliamentary case metadata over OData. This connector reads the status of a **Beslutningsforslag** (resolution proposal). It displays Folketinget’s original Danish wording, for example **Fremsat** (introduced) or **Forkastet** (rejected). Denmark's Digital Post organizational mailbox is a different service with its own TEST onboarding. [Folketinget data, terms and model](https://www.ft.dk/dokumenter/aabne_data) · [Digital Post candidate](../../project/COUNTRY_ROLLOUT.md#next-routes-with-a-documented-test-environment)

1. Run `python serve.py --plugin plugins/dk.json`. Choose **Denmark**, select **public-example** and click **Check status**. No credentials are required. The sample reads the published resolution proposal with the highest case ID, so it can change between reads.
2. In the Folketinget data browser, choose a specific **Sag** whose **Sagstype** is **Beslutningsforslag**. Put its integer case ID under a neutral alias in a local JSON file outside Git, for example `{"dk":{"my-proposal":"<public case ID>"}}`. Restart Core with `--status-config "<file>"` to follow that record. [Official data browser](https://oda.ft.dk/) · [Browser and OData manual](https://www.ft.dk/-/media/sites/ft/pdf/dokumenter/aabne-data/oda-browser_brugervejledning.pdf)
3. A bot can call `get_provider_status(country="dk", alias="public-example")` or use its own alias. The kind identifies Folketinget as the source. The fixed-record request reads the case ID, proposal type and published parliamentary status and matches the case ID before returning the result. Retain the Folketinget attribution in any downstream display.

The adapter read the public service directly. The official data browser already offers free human access. The published OData model provides the integration contract. An open release of the deployed parliamentary backend remains unconfirmed.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
