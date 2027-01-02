# South Africa · National Treasury eTenders

## Read a procurement directly by OCID

Use the full process ID in a private `status.json`. Core reads the [Treasury OCDS API](https://ocds-api.etenders.gov.za/index.html) on each request. No monthly file is needed.

```json
{"za":{"purchase":"ocds-9t57fa-164794","second":"ocds-9t57fa-163705"}}
```

Run `python serve.py --plugin plugins/za.json --status-config ../private/status.json` and select the alias or call `get_provider_status(country="za", alias="purchase")`. Core checks both the OCID and tender ID. Each award includes supplier IDs and names. An empty tender status appears as `Status not published`. The award status is separate.

The [164794 release](https://ocds-api.etenders.gov.za/api/OCDSReleases/release/ocds-9t57fa-164794) lists supplier 104119 under award 74331 and contract 6572. The [163705 release](https://ocds-api.etenders.gov.za/api/OCDSReleases/release/ocds-9t57fa-163705) lists supplier 100618 under award 73785 and no contracts.

With Core running, repeat this command in Bell to observe supplier changes. Use one database per alias and OCID. Read the history in Bell or its JSON export.

```sh
python bell.py --public-case za --reference purchase --organization office --environment prod --db ../private/purchase.db --output ../private/purchase.json
```

## Look up a procurement in a monthly file

Save the [original July monthly file](https://data.etenders.gov.za/Home/DownloadFile/?fileName=01072026.json) beside a private `status.json` outside the checkout. Use the monthly filename and tender ID, optionally followed by an award ID to select one decision.

```json
{"za":{"purchase":"01072026.json:164794","decision":"01072026.json:163705:73785"}}
```

Run `python serve.py --plugin plugins/za.json --status-config ../private/status.json` and select the alias in Core or call `get_provider_status(country="za", reference="purchase")`. Core checks the tender ID against the OCID and returns the published status, submission dates and award amounts as decimal strings with currencies. Missing dates and amounts are null. Identical releases count once. Conflicting releases fail the lookup. The file is a snapshot, so check the published deadline before bidding.

Core returns `contracts` with the status, value, signing date and period dates for each contract. Selecting an award limits the list to its contracts. Each contract is compared individually with the award linked by `awardID`. The `amount_comparison` result is `match`, `mismatch`, `currency_mismatch`, `amount_missing` or `award_missing`. A difference alone does not establish an error. The Treasury placeholder date in year 0001 is returned as null.

In July, procurement 164794 had contract 6572 for 1 ZAR against award 74331 for 10 ZAR. Procurement 163705 had three identical releases and no contracts.

## Track new procurements, awards and contract changes

From Bell, run the following for each [monthly export](https://data.etenders.gov.za/Home/ReleasesFiles) using the same database.

```sh
python bell.py --za-monthly ../private/01072026.json --organization office --db ../private/etenders.db --output ../private/etenders.json
```

The first import establishes the baseline. Each process and each award ID within it gets one local observation. Bell records each contract once and adds a revision when its linked award, status, amount, currency, signing date or period dates change. Import in observation order. Conflicting contract values in one file stop the import. A missing contract leaves its last state intact.

The July file yielded 690 procurements, 28 awards and 7 contracts. Repeating the import added zero. Reimport to add contracts to an existing monthly archive. Read the history in Bell or its JSON export. For Core notifications use the separate selected award archive below.

## Observe a selected active award

South Africa's National Treasury publishes monthly eTenders data. An organization can use Bell to follow a specific award that it knows about. An observation means the award was marked `active` in the selected file. Coverage is limited to procurement data shared with Treasury. [National Treasury publication policy](https://data.etenders.gov.za/Home/LearnMore)

1. Open the monthly downloads and save the original **JSON** outside both checkouts. No credentials are required. Bell accepts files up to 64 MiB. Use the unmodified monthly export with capitalized package keys such as `Releases`. [National Treasury monthly downloads](https://data.etenders.gov.za/Home/ReleasesFiles)
2. Identify the complete process `ocid` and the exact `awards[].id` that you follow. Keep both in an external mapping file. Use a neutral organization alias and a different alias for each award. For example:

   ```json
   {
     "country": "za", "organization": "purchasing-team", "environment": "prod",
     "references": {
       "tracked-award": {"ocid": "<Treasury process OCID>", "award_id": "<award ID as a string>"}
     }
   }
   ```

3. In the Bell checkout, import the monthly file. The process must appear exactly once as a compiled release. Repeated process entries, repeated award IDs within a release, and inactive awards are rejected. The first successful import records the local observation time. Further imports of the same active award preserve that time. Reassigning the alias to another award in the same archive is rejected.

   ```sh
   python receipt_snapshot.py --config "<mapping.json>" --reference tracked-award --input "<monthly.json>" | python bell.py --db "<awards.db>" --input - --output "<south-africa-feed.json>"
   ```

4. In the Core checkout run `python serve.py --plugin plugins/za.json --bell-feed "<south-africa-feed.json>"`. Open **South Africa → Notifications** or call `list_notifications(country="za", reference="tracked-award")` through the local MCP server. Read the timestamp as **first observed locally**. The public record establishes award status only. It does not establish the award decision date, a specific supplier's registered identity, or receipt of an official message.

**Source and reuse.** The original publisher is the National Treasury of South Africa. Its portal labels the monthly files CC BY 4.0 and requires the original link for republication. The July 2026 JSON also declares ODC PDDL 1.0 in its own package metadata. Keep the Treasury link and attribution when sharing a derived result and identify Bell's observation and timestamp as your local transformation. [Source and portal license](https://data.etenders.gov.za/) · [Publication policy](https://data.etenders.gov.za/Home/LearnMore) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [ODC PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/)

**Live file check, 30 November 2026.** The July monthly file contained 849 compiled releases and 42 active award rows. Eighteen rows had a unique process, as required by this profile. None of the 42 rows had an award decision date, and every embedded supplier ID was zero. Two imports of one eligible award produced one redacted archive entry. Both Core HTTP and a separately installed local MCP server returned its status, first-observed timestamp and Treasury source. Mismatched process and award selections were rejected. The data is editable JSON, so download it directly from Treasury. [Official July 2026 file](https://data.etenders.gov.za/Home/DownloadFile/?fileName=01072026.json)
