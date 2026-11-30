# Latvia · Follow one BIS construction case

Latvia's State Construction Control Bureau publishes the stage of construction cases in the national open data portal. An applicant, neighbour or bot can look up a published case without an account. The authority excludes restricted cases and projects still in the idea stage. [BIS public information](https://bis.gov.lv/sabiedribas-informesana/buvnieciba) · [Case list and CC0 data licence](https://data.gov.lv/dati/lv/dataset/bis_jlyakg7hgslonjnwyrwc6w)

1. Start Core with `python serve.py --plugin plugins/lv.json`. Select **Latvia → public-example → Check status**. The sample selects one currently published row at the construction work stage. Its identity can change between reads.
2. To follow a particular case, copy its complete public number from BIS. Save a UTF-8 JSON mapping outside the checkout, for example `{"lv":{"my-project":"<public BIS case number>"}}`. Keep the exact prefix, digits and separators. Run `python serve.py --plugin plugins/lv.json --status-config "<mapping.json>"` and select **my-project**. A connected bot can call `get_provider_status(country="lv", alias="my-project")`.
3. To retain the first observation of each stage, run the following from the Bell checkout while Core is running. Use a separate database and export for one organization.

   ```powershell
   python bell.py --public-case lv --reference my-project --environment prod --organization my-office --db "<archive.sqlite>" --output "<feed.json>"
   ```

4. Restart Core with its previous options plus `--bell-feed "<feed.json>"`. Open the Latvia notifications pane or ask the bot for `list_notifications(country="lv", reference="my-project")`. Bell timestamps the observation locally. The register supplies the current stage and can change between observations.

| BIS field value | Core and Bell |
|---|---|
| Iecere | Construction proposal |
| Projektēšanas nosacījumu izpilde | Design conditions stage |
| Būvdarbu uzsākšanas nosacījumu izpilde | Pre-construction conditions stage |
| Būvdarbi | Construction work |
| Nodošana ekspluatācijā | Commissioning |
| Ekspluatācija | In service |
| Izbeigta | Proceedings ended |

The last stage alone does not establish why proceedings ended. Core queries only the case number and stage from the publisher's current CKAN DataStore resource. The response to the bot contains the stage. Filing, private documents and official notifications belong to the authenticated BIS workflow. Residents can also search the official BIS portal or download the free CSV directly. CKAN publishes its platform source under AGPL-3.0. Public source for the BIS case-management system has not been confirmed. [Bureau's guide to the free CSV](https://bis.gov.lv/lv/faq/items?id=31) · [CKAN source](https://github.com/ckan/ckan)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
