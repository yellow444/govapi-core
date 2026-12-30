# Liberia · PPCC tenders and supplier awards

## Decision by award ID

Map a local alias to `award:1670` in the status configuration, for example `{"lr":{"coupon":"award:1670"}}`. Request `get_provider_status` with `country: lr` and `alias: coupon`. Core looks up the exact award ID in the [2026 PPCC archive](https://data.open-contracting.org/en/publication/156/download?name=2026.jsonl.gz). The `decision` includes the tender ID, award ID, date, suppliers, status, value and description. A missing description is null. A missing or ambiguous award ID raises an error.

Tender 49327 has two active awards. Award 1670 covers fuel coupons for PETRO TRADE INC at USD 299,999.72. Award 1669 covers bulk fuel for AMINATA & SONS,INC at USD 266,291.55.

Upgrade Bell before Core and use a separate database per award. The first poll records a baseline. Later notifications show old and new values in `changes.value`, `changes.status` and `changes.description` for the fields that changed.

## Tenders by buyer ID

Map a local alias to `buyer:1005` in the status configuration, for example `{"lr":{"revenue":"buyer:1005"}}`. Request `get_provider_status` with `country: lr` and `alias: revenue`. Core reads the [2026 PPCC archive](https://data.open-contracting.org/en/publication/156/download?name=2026.jsonl.gz) and returns `buyer_search.tenders` with tender ID, title, buyer name, status, category and submission deadline.

Use `buyer:1005?status=active&category=goods&from=2026-07-01&to=2026-12-31` to combine optional filters. Use the published tender status and one of `goods`, `services` or `works`. The dates include both endpoints in UTC and match the submission deadline. A date filter excludes tenders without a deadline. Missing status and deadline values appear as null in an unfiltered result.

The Liberia Revenue Authority had 92 tenders in the archive on 30 December 2026. The example query matched 21. Upgrade Bell before Core and use a separate database for each query. The first poll records a baseline, including an empty result. In `list_notifications`, `changes.added` and `changes.removed` list IDs entering or leaving the results. A filter change in the source data can affect membership. `changes.deadlines` gives the old and new deadlines for IDs present in both polls.

## Awards by buyer ID

Map an alias to `buyer-awards:1005` in the status configuration, for example `{"lr":{"revenueawards":"buyer-awards:1005"}}`. Request `get_provider_status` with `country: lr` and `alias: revenueawards`. Core reads the [2026 PPCC archive](https://data.open-contracting.org/en/publication/156/download?name=2026.jsonl.gz). Each entry in `buyer_awards.awards` includes the award ID, tender ID, suppliers, status, date, amount and currency. An empty list means the archive contains no matching awards.

On 31 December 2026 the Liberia Revenue Authority had 21 awards across 19 tenders. Tender 66878 had awards 1200 and 1201. Tender 100462 had awards 1258 and 1259.

Upgrade Bell before Core and use a separate database for this alias. The first poll records a baseline. Later notifications in `list_notifications` show old and new records in `changes.awards` keyed by award ID. A new award has a null old value. An award missing from a later archive has a null new value. The archive can lag behind the portal.

## Awards by supplier ID

Map a local alias to `supplier:1195` in the Liberia status configuration, for example `{"lr":{"petro":"supplier:1195"}}`. Request `get_provider_status` with `country: lr` and `alias: petro`. Core reads the [2026 PPCC archive](https://data.open-contracting.org/en/publication/156/download?name=2026.jsonl.gz) and returns `supplier_history.awards` for the exact supplier ID. Each entry includes the tender and award IDs, status, date, suppliers and award value. An empty list means no matching awards in this archive.

On 30 December 2026, PETRO TRADE INC (1195) had 10 active awards, including tender 49327, award 1670. Upgrade Bell before Core. Use a separate Bell database for this alias. The first poll records a baseline. Later changes appear in `list_notifications` under `changes.awards`, keyed by tender and award ID. A new award has a null old value.

## Public tender status

Set the local status configuration to `{"lr":{"my-bid":"303292"}}` and start Core with `python serve.py --plugin plugins/lr.json --status-config /absolute/private/cases.json`. Call `get_provider_status(country="lr", alias="my-bid")` or select the alias in the browser. No PPCC login or saved award file is needed for a numeric tender number.

Core downloads the [2026 PPCC archive from Open Contracting Partnership](https://data.open-contracting.org/en/publication/156) and matches both the tender ID and OCID. It returns the published status, release date, submission deadline, amendments document metadata and all award decisions in `tender.awards`. The archive can lag behind the portal. A past deadline does not change the published status.

Core returns `description`, `main_procurement_category`, `submission_method`, `eligibility_criteria` and `items` sorted by ID. Each item includes its description and classification. Tender 277756 lists five service items and 292389 lists four works items. Both accept electronic submissions. Tender 264943 lists one item and requires written submission. Its release omits the status, deadline, estimate, enquiry period and eligibility criteria. Core reports `status not published` and returns null for the missing fields, including `enquiry_period_valid`.

Core reads `project_id` and `budget` from `planning.budget` and compares the budget with the tender estimate in `value`. The field `budget_matches_value` is true for equal amounts, false for different amounts and null when either amount is missing or the currencies differ. A published zero counts as an amount. For 277756 both amounts are USD 213,911. For 292389 the budget is USD 50,000 and the estimate is USD 0. For 264943 both amounts and the project ID are missing.

The tender value is the published estimate, separate from the awards. Core returns `value`, `enquiry_period` (UTC), `number_of_tenderers` and `tenderers` with IDs and names. A missing list is null, an explicit empty list is [], and a reported count of zero stays zero. Core preserves the dates as published and sets `enquiry_period_valid` to false if the end precedes the start.

Core reads the `buyer` ID and name, the `procurement_method` code and `procurement_method_details` label, the published `has_enquiries` flag and the UTC `award_period`. Tender 49441 reports questions and open bidding. Tender 49327 reports restricted bidding and no questions. Tender 302183 has only a start date for the award period. A missing end date tells us nothing about completion.

| Tender | Value | Enquiry period (UTC) | Count | List |
| --- | --- | --- | --- | --- |
| 49327 | USD 574,840 | 19 Jan 2026 12:36:35 to 29 Jan 2026 16:00 | 3 | 1195, 1200, 1355 |
| 302183 | USD 20,000 | 1 Dec 2026 14:15:19 to 5 Dec 2026 04:00 | 0 | Missing |

For tender `49327`, both decisions are active and dated 25 August 2026 at 15:12:59 UTC. The archive lists award `1669` for AMINATA & SONS,INC (USD 266,291.55) and award `1670` for PETRO TRADE INC (USD 299,999.72). Each entry includes the award ID, status, date, suppliers and value. These records establish published awards only.

Run Bell with `python bell.py --public-case lr --reference my-bid --organization office --environment prod --db watch.sqlite --output feed.json`. Use a separate database per tender. Load the feed with Core's `--bell-feed feed.json` and call `list_notifications(country="lr", reference="my-bid")`. Subsequent observations show old and new values for status, deadline, amendment IDs and dates, and document IDs and metadata hashes. File contents are outside the archive.

Bell compares awards by ID. In `changes.awards`, a new decision has a null old value and a removed decision has a null new value. Changes to suppliers, amount, currency, date or status include both versions. Reordering decisions or suppliers has no effect. Upgrade both Core and Bell together. Older observations have `awards: null` and the first upgraded observation establishes the baseline. An empty list means the release contains no awards.

Bell also compares the value, enquiry period, tenderer count and list independently. It ignores changes in list order. Older observations lack these four fields, so the first read after upgrading both programs establishes their baseline.

Upgrade Bell before Core. The first observation with project fields establishes a baseline for `project_id`, `budget` and `budget_matches_value`. Subsequent notifications show changes to each field separately, including when a difference appears or disappears.

Bell tracks the buyer, method code and label, enquiry flag and award period separately. Upgrade Core and Bell together. The first observation with these fields establishes their baseline. Changes to previously tracked fields still appear during the upgrade.

Bell tracks the description, category, submission methods and eligibility criteria. In `changes.items`, each changed ID has an old and new record. A new item has a null old value and a removed item has a null new value. Reordering items or submission methods has no effect. The first observation with these fields establishes their baseline.

| Tender | Published status | Deadline (UTC) | Amendments | Documents |
| --- | --- | --- | --- | --- |
| 303292 | active | 2026-12-01 14:00 | 1 | 1 |
| 141234 | cancelled | 2026-05-28 12:00 | 0 | 1 |
| 302183 | active | 2026-12-08 04:00 | 0 | 2 |

## Read a supplier’s active award in a PPCC compiled release

Liberia’s Public Procurement and Concessions Commission (PPCC) provides a guest records search. Core reads one **Compiled Release** downloaded from that portal. It matches the contracting process, tender, award and supplier, then returns the active award and two UTC timestamps. An export marked **GENERATED** describes file generation in the portal. To establish the award, Core reads the selected entry in the OCDS `awards` array. [PPCC public records](https://eprocurement.ppcc.gov.lr/ocds/report/home.action#/records)

## Select one procurement record

1. In the PPCC guest portal, search for your contracting process, open the record actions and choose **Compiled Release → Download**. Keep the original JSON outside Git. The reader supports one OCDS 1.1 package with one compiled release, a PPCC publisher name, and a production package URI matching the selected OCID. It checks the SHA-256 digest each time.
2. Read the release’s `ocid`, `tender.id` and the selected `awards[].id`. The award must be `active` and identify a single supplier in `awards[].suppliers`. Copy that supplier’s exact `id` and `name`. They must match one party record. A tenderer role in `parties[].roles` alone cannot establish who received the award.
3. Compute SHA-256 over the original bytes. Store the file as `<sha256>.json` in an absolute private directory and set `GOVAPI_LR_AWARD_DIR` to that directory. Keep an external JSON configuration with a local alias. Replace these placeholders with the values from the release, preserving case and punctuation.

   ```json
   {"lr":{"my-award":"sha256|ocid|tender-id|award-id|supplier-id|exact supplier name"}}
   ```

4. Start Core with `python serve.py --plugin plugins/lr.json --status-config /absolute/private/cases.json`. Choose **Liberia**, select **my-award**, and read its status. Through the installed MCP use `get_provider_status(country="lr", alias="my-award")`.
5. In the Bell checkout, poll the Core instance with the command below. Use a separate database and export for each organization and selected award. Restart Core with the same original, configuration and `--bell-feed /absolute/private/lr.json`. Call `list_notifications(country="lr", reference="my-award")` through MCP.

   ```text
   python bell.py --public-case lr --environment prod --organization office --reference my-award --core-port 8765 --db /absolute/private/lr.sqlite --output /absolute/private/lr.json
   ```

| Returned value | Source and meaning |
| --- | --- |
| `PPCC lists an active award for the selected supplier` | The matching entry carries `awards[].status = active` and identifies that supplier. A retained export describes that edition. |
| `award_at` | The UTC `date` on that individual award. |
| `package_published_at` | The package’s UTC `publishedDate`. It can coincide with the award timestamp. |
| `observed_at` | Bell’s UTC first observation on the operator’s machine. An unchanged poll adds zero events. |

## Evidence and access

On 30 November 2026, two different processes were searched individually in the production guest portal. Both downloaded compiled JSON packages identified the same award IDs, suppliers, active status and award timestamps as independent reads from the 2026 Open Contracting Partnership (OCP) archive. Two organizations appeared as tenderers in the party list and as suppliers of their respective awards. The record’s package URI points to a production PPCC endpoint. Direct HTTPS GETs for both selected URIs timed out from the test workstation, so use the portal’s download action. [PPCC records](https://eprocurement.ppcc.gov.lr/ocds/report/home.action#/records) · [OCP catalogue and annual archives](https://data.open-contracting.org/en/publication/156)

Chromium displayed both decisions and the two source timestamps. For each record Bell added one observation on the first poll and zero on the second. The installed MCP read the same status and observation after restart. Assigning the other award to the same alias caused Core to reject the original archive. The source files, party names and identifiers remained local.

**Free alternatives and code.** PPCC provides free guest lookup and JSON export. OCP provides publicly downloadable annual archives from the same publisher. Its catalogue lists 3 November 2026 as the last retrieval. The licence link in the reviewed government exports points to a vendor test site, so reuse rights for the procurement data and deployed PPCC application remain unverified. GovAPI Core and Bell use Apache-2.0. [PPCC portal](https://eprocurement.ppcc.gov.lr/ocds/report/home.action#/records) · [OCP catalogue](https://data.open-contracting.org/en/publication/156) · [GovAPI licence](../../../LICENSE)

**Deferred bidder check.** An authorized procurement officer of the issuing entity or bid manager for the named supplier can compare its own tender, supplier, individual award, status and source timestamps with the signed notification or award notice. Verify private service in the bidder’s account or actual correspondence. Contract signature, payment, private delivery, creation of new bids and a submission TEST each require separate evidence.
