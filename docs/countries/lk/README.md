# Sri Lanka · Read the decision date on an RTI appeal order

A citizen who appealed an information request, or an organization following a published case, can check the date the Right to Information Commission decided it. The Commission explains the citizen's section 32 right to appeal and publishes individual orders. Reading an order is public and free. [Commission orders, decisions and filing provisions](https://www.rticommission.lk/web/index.php?option=com_content&view=article&id=6&Itemid=109&lang=en)

1. Open the Commission's individual case page and its English-language PDF order. Copy the **numeric** part of the page's `id=` query value before any colon. Record the **RTI NO.** from the heading, including the year. Supported orders have both **RTIC App/No** and **Decided on** on the first page.
2. Save a UTF-8 JSON file outside the checkout with `{"lk":{"my-appeal":"<article ID>|<appeal number/year>"}}`. The article identifies a publication and the independent appeal number verifies which case it concerns.
3. In the Python environment used to start Core, run `python -m pip install pypdf==6.13.1`. Then run `python serve.py --plugin plugins/lk.json --status-config "<local mapping.json>"`.
4. Choose **Sri Lanka → my-appeal → Check status**, or use the local MCP tool `get_provider_status(country="lk", alias="my-appeal")`. **RTI Commission order published** and `decision_date` identify the published order and its decision date. Consult the original for the remedy and any subsequent obligations of the public authority.

Core checks the HTML case heading, the official PDF link in the article body, the exact appeal number in the document and the labelled decision date. A hearing date, a scanned page without an English text layer, an unfamiliar layout or inconsistent references cannot establish this result. The read returns no addresses, party names or order text. On 30 November 2026 Core HTTP and a separate MCP stdio client returned the same decision date from an official 15-page order matched to its case page.

The Commission's own order index and downloads already serve the manual lookup. The reviewed index did not identify a public backend repository or a separate open-data licence for republication of the orders. The Apache-2.0 licence applies to the GovAPI reader software. [Official order index](https://www.rticommission.lk/web/index.php?option=com_content&view=article&id=6&Itemid=109&lang=en) · [GovAPI licence](../../../LICENSE)

## Observe the published order with Bell

An organization following a published case can record when its own system first saw the matched order. Use the running Core instance and fixed alias from step 3. Keep a dedicated database and export outside both checkouts.

1. In the Bell checkout run `python bell.py --public-case lk --reference my-appeal --organization local-team --environment prod --db "<local/lk.db>" --output "<local/lk.json>"`.
2. Restart Core with the same plugin and mapping, adding `--bell-feed "<local/lk.json>"`. Open **Sri Lanka → Notifications** or call `list_notifications(country="lk", reference="my-appeal")`. Expect one **RTI Commission order published** observation.
3. Run the Bell command again. The first `observed_at` stays the same. To answer when the Commission decided the appeal, call `get_provider_status(country="lk", alias="my-appeal")` and read `decision_date`. Bell records a local observation. Service of the order on the appellant and compliance by the public authority require separate evidence.

Bell binds the alias to the Commission article, appeal number and decision date. A different matching order requires a new alias. A failed lookup leaves the archive intact.

On 30 November 2026 a separate MCP client read the 24 September 2026 decision date and one Bell observation for the same local alias. A second Bell import added zero items.
