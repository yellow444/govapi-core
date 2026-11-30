# Monaco · Find the court date for a building-permit ruling

A resident, architect or procurement team following a case can check when the Tribunal Suprême ruled on a building-permit matter. Legimonaco is the Government of Monaco's free legal database. It publishes a selection of judgments. A missing entry gives no information about whether a permit application or a court case is pending. [About Legimonaco](https://legimonaco.mc/about.html) · [Tribunal Suprême decisions](https://www.tribunal-supreme.mc/decisions/)

1. Find the judgment in Legimonaco. Check that **Juridiction** is **Tribunal Suprême** and that **Thématique** includes **Permis de construire**. The decision page lists its database identifier as **IDBD**. Copy the last two parts of the address, in the form `YYYY/MM-DD-IDBD`. [Legimonaco](https://legimonaco.mc/)
2. Save a UTF-8 JSON file outside the checkout. Use `{"mc":{"my-ruling":"<YYYY/MM-DD-IDBD>"}}` and replace the placeholder with the two parts you copied.
3. Run `python serve.py --plugin plugins/mc.json --status-config "<local mapping.json>"` from the Core checkout. Select **Monaco → my-ruling → Check status**. A locally connected bot can call `get_provider_status(country="mc", alias="my-ruling")`.
4. **Building permit court decision published** means the selected judgment contains an operative section and carries the building-permit classification. The returned `decision_date` is the court's decision date. Consult the operative articles to see which claims the court granted or dismissed. The original permit, notification to the parties, and any later court proceedings are separate records.

Core fetches one public page from the official host and checks its court, subject, IDBD, page address and date. It keeps court texts, party names, addresses and case references out of the response. This profile provides a read on request. On 30 November 2026 Core HTTP and a separate local MCP stdio client returned the same court date for a published ruling by local alias.

## Access and reuse

Anyone can consult Legimonaco for free. Its terms explicitly allow public and private sites to link to it. The Administration or identified third parties retain rights to the published content. The stated permission for data reuse covers reuse free of charge. A company can consult the public service. For a paid product redistributing Legimonaco data, obtain terms from the Administration that cover that use. Personal-data law also applies to reuse involving identifiable people. [Legimonaco terms, particularly “Propriété intellectuelle”](https://legimonaco.mc/CGU.html)

The terms reviewed on 30 November 2026 set general fair-use and non-disruption obligations. They do not specify a public bulk API, an automated extraction quota or a separate licence to mirror an offline collection of judgments. This profile issues a single HTTPS request for the operator's chosen page and returns only two facts. It stores no source documents. Apache-2.0 applies to GovAPI's reader code. [Terms of use](https://legimonaco.mc/CGU.html) · [GovAPI licence](../../../LICENSE)

The Supreme Tribunal also has its own free decision search. We did not establish a public source-code release of either case-law service. [Tribunal decision search](https://www.tribunal-supreme.mc/decisions/) · [Nearby official registers](../EUROPEAN_SMALL_STATES.md)
