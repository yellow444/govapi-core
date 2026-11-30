# Namibia · Follow a notified merger

The Namibian Competition Commission (NaCC) publishes separate lists of mergers under investigation and mergers it has determined. A merging undertaking or its representative can use its existing case number to find the public record. Anyone can read the same registers on the Commission website without signing in. [Filing procedure](https://nacc.com.na/mergers-and-acquisitions) · [Under investigation](https://nacc.com.na/mergers-under-investigation) · [Determined mergers](https://nacc.com.na/determined-mergers-and-acquisitions)

## Read a case in Core

1. Locate your complete Commission case number on the receipt or in the public register. Check the transaction against your own filing. Keep the number and the participating undertakings’ names locally.
2. Create a UTF-8 JSON file outside the Core and Bell checkouts. Use your own case number in place of the placeholder.

   ```json
   {"na":{"my-merger":"<full Commission case number>"}}
   ```

3. In the Python environment running Core, install the HTML parser with `python -m pip install "beautifulsoup4>=4.12,<5"`. From the Core checkout run `python serve.py --plugin plugins/na.json --status-config "<absolute mapping path>"`.
4. Open the local address printed by Core. Select **Namibia**, choose **my-merger** and click **Check status**. A connected read-only MCP client can call `get_provider_status(country="na", alias="my-merger")`.

| Public status | Evidence Core requires |
| --- | --- |
| **Under investigation** | The complete number occurs once across both registers, in the investigation list. Its linked case page repeats the number and the receipt date. Both determination fields are empty. |
| **Approved without conditions** | The unique determined row and its case page agree on both dates. The transaction description explicitly begins with the Commission’s resolution to approve without conditions. |

Core reads both lists and the linked detail on each lookup. The receipt field `received_date` and the optional `decision_date` are calendar dates published by the Commission. Different decision wording, an ambiguous reference or a mismatch between list and detail ends the lookup. If the register reports conditions or another disposition, consult the original decision. The status response omits case numbers, party and analyst names and transaction descriptions.

## Observe the case in Bell

With Core running, import one observation from the Bell checkout. Use private paths for this organization’s database and export, and substitute the port printed by Core.

```sh
python bell.py --public-case na --reference my-merger --organization local-office --environment prod --core-port 8765 --db "<local-directory>/mergers.db" --output "<local-directory>/merger-feed.json"
```

Restart Core with the same arguments plus `--bell-feed "<local-directory>/merger-feed.json"`. Open Bell or call `list_notifications(country="na", reference="my-merger")`. Bell timestamps its first observation of each supported state. An unchanged repeat adds zero observations. The timestamp records when the operator saw the register. Delivery of a written notice to either party requires separate evidence.

## Filing, alternatives and deferred checks

NaCC describes the prescribed Forms 38 and 39 for merger notification. GovAPI reads existing cases. The public sources reviewed did not establish a filing API, a developer TEST environment or a private notification interface. The Commission's website provides the free alternative for human lookup. A public source repository for its deployed register and a licence to redistribute the corpus were not established. [NaCC merger guidance](https://nacc.com.na/mergers-and-acquisitions) · [Regional source review](../AFRICAN_MERGER_RECORDS.md)

Two existing public cases were read through the Core browser interface and an independently installed stdio MCP bridge. One was under investigation and one had unconditional approval. Bell added one observation for each case, and zero on each unchanged repeat.

A party to an existing transaction or its authorized representative can compare the Commission number and dates in its receipt and written determination with the public fields. Record the actual delivery time separately if its notice supplies one. This comparison is deferred. Keep receipts, private communications and identifiers outside Git.
