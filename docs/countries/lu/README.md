# Luxembourg · public petitions in the Chamber's published register

The Chamber of Deputies publishes petition numbers and their recorded stage as open data under CC0. The official catalogue identifies the publisher and the date of the CSV edition. On November 29, 2026, the latest publisher CSV listed there was dated **March 28, 2025**. Use the petition portal to check recent activity or sign a petition. [Chamber open data](https://www.chd.lu/en/open-data) · [Dataset and field definitions](https://data.public.lu/en/datasets/liste-des-petitions/) · [Petitions portal](https://www.petitiounen.lu/)

1. Run `python serve.py --plugin plugins/lu.json`, choose **Luxembourg** and click **Check status** with `public-example`. Core reads one public petition from the dated edition without credentials.
2. To read a specific public petition, save `{"lu":{"my-petition":"<published petition number>"}}` outside the checkout and add `--status-config "<local file>"` to the command. The lookup requires a matching number, public petition type and one unambiguous status.
3. Connect a local MCP client and call `get_provider_status(country="lu", alias="my-petition")`. The result includes the edition date. Titles, petitioner details and signature counts are excluded.

The public run returned `Inadmissible (edition 2025-03-28)`. It establishes the state recorded in that publication. The edition date is the publisher's file update date. Individual case decisions and filing times have their own dates.

An existing community application, PETINDER, also helps people discover petitions. The portal lists the project as a reuse of public data. The listing describes its user interface and leaves its code license unspecified. [PETINDER listing](https://data.public.lu/en/reuses/petinder/)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
