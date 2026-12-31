# Luxembourg · public petitions in the Chamber's published register

The Chamber of Deputies publishes petition numbers and their recorded stage as open data under CC0. The official catalogue identifies the publisher and the date of the CSV edition. On November 29, 2026, the latest publisher CSV listed there was dated **March 28, 2025**. Use the petition portal to check recent activity or sign a petition. [Chamber open data](https://www.chd.lu/en/open-data) · [Dataset and field definitions](https://data.public.lu/en/datasets/liste-des-petitions/) · [Petitions portal](https://www.petitiounen.lu/)

1. Run `python serve.py --plugin plugins/lu.json`, choose **Luxembourg** and click **Check status** with `public-example`. Core reads one public petition from the dated edition without credentials.
2. To read a specific public petition, save `{"lu":{"my-petition":"<published petition number>"}}` outside the checkout and add `--status-config "<local file>"` to the command. The lookup requires a matching number, public petition type and one unambiguous status.
3. Connect a local MCP client and call `get_provider_status(country="lu", alias="my-petition")`. The result includes the edition date. Titles, petitioner details and signature counts are excluded.

The public run returned `Inadmissible (edition 2025-03-28)`. It establishes the state recorded in that publication. The edition date is the publisher's file update date. Individual case decisions and filing times have their own dates.

An existing community application, PETINDER, also helps people discover petitions. The portal lists the project as a reuse of public data. The listing describes its user interface and leaves its code license unspecified. [PETINDER listing](https://data.public.lu/en/reuses/petinder/)

## Current stage on the petitions portal

Use the same local setup with `{"lu":{"my-petition":"live:3587"}}` and call `get_provider_status(country="lu", alias="my-petition")`. A bare number still reads the dated CSV. The live lookup checks the number in the page title and requires the desktop and mobile stage labels to agree when both appear. Missing, conflicting or unknown labels stop the lookup.

The supported stages are collecting signatures, threshold not reached, verifying signatures and discussed in public debate. [3587](https://www.petitiounen.lu/fr/petition/3587) showed **Threshold not reached** and [4352](https://www.petitiounen.lu/fr/petition/4352) showed **Collecting signatures**. Both displayed step 2 of 4.

The live result includes `filing_date`, `collection_start`, `electronic_signatures`, `valid_signatures` and `threshold`. Dates use ISO format. A null count means the portal does not publish that measure at this stage. Electronic signatures can decrease after duplicate removal. Core reads the validated count from the assessment and the threshold from the individual petition.

| Petition | Filed | Collection started | Electronic | Valid | Threshold |
|---|---|---|---:|---:|---:|
| 3587 | 2025-02-21 | 2025-10-10 | null | 257 | 4500 |
| 4352 | 2026-11-08 | 2026-11-26 | 1323 | null | 5500 |

With Core running, use Bell from its checkout. Keep a separate archive per alias and petition number.

```sh
python bell.py --public-case lu --reference my-petition --organization office --environment prod --db /private/petition.sqlite --output /private/petition.json
```

Bell records the first observation and changes to the stage, either date, either count or the threshold. Existing stage-only entries show null details. The observation time is local to the check. Connect the feed to Core with `--bell-feed` and call `list_notifications(country="lu", reference="my-petition")`.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
