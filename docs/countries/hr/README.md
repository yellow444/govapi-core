# Croatia · Published constitutional complaint decision

A complainant, a representative or a member of the public can use Core to read a selected Croatian Constitutional Court decision in *Narodne novine*, the official gazette. The supported outcome is **Constitutional complaint upheld in the published decision**. Core shows the day the Court decided the case and the day the gazette published it. [Official gazette and access terms](https://narodne-novine.nn.hr/data_access.aspx)

## Read one case

1. Search for the exact **U-III** case number on the gazette website. Open the decision headed *Odluka Ustavnog suda Republike Hrvatske* and find its ELI link. Compare the number in the heading and below the signed ruling with your case. Read operative point I. The supported wording expressly upholds the complaint in that point. A partial disposition, dismissal, separate opinion or another decision format requires reading the original. [Official gazette search](https://narodne-novine.nn.hr/)
2. Create a JSON file **outside Git**. Set `{"hr":{"my-complaint":"<court-case-number>|<year>/<issue>/<act>"}}`. The three numbers after the vertical bar come from the gazette URL following `/eli/sluzbeni/`. Keep the original document and identifiers locally.
3. Install `beautifulsoup4` in the Python environment used by Core. From the Core checkout run `python serve.py --plugin plugins/hr.json --status-config "<private-path>/cases.json" --port 8765`. Open the loopback interface, select **Croatia**, then **my-complaint** and check the status. A read-only MCP client can call `get_provider_status(country="hr", alias="my-complaint")`.
4. Compare `decision_date` with the Court date in the Croatian heading. Core requires agreement with the ELI `date_document` metadata. The separate `publication_date` comes from the chosen act's `date_publication`. Both are calendar dates. Article 30(4) addresses the legal effect of gazette publication. Physical receipt of an official copy and any subsequent proceedings are separate matters. [Gazette's ELI data model and access](https://narodne-novine.nn.hr/data_access.aspx)

## Observe the decision in Bell

With Core running, execute the following in the Bell checkout. Keep both output files in a directory reserved for this organization and case.

```sh
python bell.py --public-case hr --reference my-complaint --organization local-office --environment prod --core-port 8765 --db "<private-path>/complaint.sqlite" --output "<private-path>/complaint-feed.json"
```

Repeat the command to poll again. Start Core with the same configuration and add `--bell-feed "<private-path>/complaint-feed.json"`. In the interface or through `list_notifications(country="hr", reference="my-complaint")`, the event records when Bell first observed the published ruling, in UTC. Its source attribution accompanies the archive. Use the status tool for the Court and publication dates.

## Access, existing tools and verification

The applicant or authorized representative can use the Court's free form and instructions to file a constitutional complaint under the applicable admissibility rules. Anyone can search and read published decisions free of charge without signing in. The gazette also provides machine-readable ELI records and an API, and asks bots to stay within three requests per second. GovAPI reads the single configured public act and its operative wording. Public source code for the deployed gazette backend was not identified. The gazette publishes its own copyright terms. GovAPI Core and Bell are licensed under Apache-2.0. [Court form and instructions](https://www.usud.hr/en/constitutional-complaint-instructions-0) · [Constitutional Act, articles 30, 62 and 78](https://sabor.hr/en/information-access/important-legislation/constitutional-act-constitutional-court-republic-croatia) · [Gazette access and terms](https://narodne-novine.nn.hr/data_access.aspx) · [Gazette API](https://narodne-novine.nn.hr/nn_api.aspx)

On 30 November 2026, Core matched three live, publicly accessible original decisions. Court and publication dates were respectively **1 October / 19 November 2025**, **4 December 2025 / 23 January 2026**, and **22 October / 16 November 2026**. Chromium and the installed MCP bridge read the second decision. Two consecutive Bell polls added one observation, then zero. After restart the archive retained the first observation. The applicant-side check remains open. A complainant or their representative can compare the Court's served copy with the public ruling and confirm their service date independently.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
