# South Sudan

## Obtain customs declaration C17

The South Sudan Revenue Authority's [Trade Information Hub procedure](https://tradeinfohub.gov.ss/procedure/296/step/159) describes obtaining declaration form C17. The workflow begins with an arrival number, then document and goods verification, HS classification and valuation, registration and payment authorization, invoice, bank payment, payment confirmation and release of C17.

## Status and follow-up

The published procedure establishes administrative stages and a payment confirmation step. It does not document an online case lookup, a reusable declaration reference, provider events or electronic notices. An authorized importer or broker should ask the Customs revenue division which reference identifies a case after arrival and whether a holder can retrieve its stage or payment confirmation remotely. Do not treat bank payment alone as a customs decision.

## Business registration in eTax

The [Revenue Authority's business instructions](https://etax.nra.gov.ss/) require Ministry of Justice validation and a registered director. A business can apply for a taxpayer identification number (TIN) through eTax or use **add business** from a registered individual's profile. On completion the authority issues a TIN and describes a notification through the supplied phone number or email address.

For a business return, ask the authority for the specific return type, filing period and acknowledgement reference. A TIN identifies the taxpayer. Confirm separately which field identifies a return and whether an authorized representative can read it again. The registration notice cannot establish acceptance of a return.

## Business profits tax return

Section 84 of the [Taxation Act, 2021 revised edition](https://cms.nra.gov.ss/uploads/TAXATION_ACT_2021_R_E_CONSOLIDATED_f4f9ed8876.pdf#page=61) identifies the business profits tax return and its taxable income and tax paid fields. Ask the Revenue Authority whether eTax accepts this return and what reference a filing representative receives. The statute establishes the filing obligation. The reviewed eTax instructions cover registration.

## Public provider registrations

Use the exact registration number from the [active list](https://tenderportal.ppdaa.gov.ss/active-providers)
or [suspended list](https://tenderportal.ppdaa.gov.ss/suspended-providers). No account is needed.
Core checks both lists, up to ten pages each. A missing number in both complete lists returns
`Unlisted`. A conflicting match or incomplete read fails the check. The expiry date never determines status.

Set a local alias in the Core status configuration and call `get_provider_status` with country
`ss` and alias `supplier`.

```json
{"ss":{"supplier":"PPDAA/LC1-001"}}
```

The `registration` object includes the published name, category, eligibility ceiling and validity date.
For example, PPDAA/LG5-019 lists category LG4 and a blank validity date (`null`).

```sh
python bell.py --public-case ss --reference supplier --environment prod --organization office --db /private/provider.sqlite --output /private/provider.json
```

Repeat the check with the same database. Bell records the first observation and subsequent changes.
Use `list_notifications` with country `ss` and reference `supplier` to read the history from the configured feed.

## Public procurement contract status

Anyone can open the PPDAA [awarded contracts list](https://tenderportal.ppdaa.gov.ss/awarded-contracts) and follow a contract link without signing in. For a Core status lookup, use the numeric record ID and exact bid number. Core searches up to three pages of the list and checks the bid number on both the list and the detail page. Some list entries show `null` for the bid number. Never use that value as an identifier.

Two direct reads of [contract 484](https://tenderportal.ppdaa.gov.ss/484/contract_award/intention-award-procurement-furniture-and-fixtures-new-piu-office-building) returned the same fields for `SS-MWRI-556003-GO-RFB`. The title begins with “Intention to Award”. Read the explicit **Status** field, which showed **Awarded**. The amount was USD 118,078.00, the provider was ACME General Trading Limited and the award date was 28 September 2026. The page lists a separate signing date of 15 September 2026. Preserve both dates as published.

### Bell change tracking

Use the first successful read as the baseline. Revisit the same detail URL and verify the record ID and bid number before comparing status, amount and currency, provider, award date and signing date. Ignore whitespace and display formatting. Report each changed field with its old and new values and the observation time. An unchanged read produces no event.

Keep the last valid snapshot if the request fails, the record disappears from the list, the identity changes or required fields are missing. Flag the failed check separately. A public change records what Bell observed. Delivery of a notice to a bidder requires separate evidence.

### Local check

Save this mapping in a private status configuration file. Use the numeric contract ID followed by a vertical bar and the exact bid number. Existing configurations can still use the full HTTPS detail URL in place of the ID. Start a new Bell database when changing the reference format.

```json
{"ss":{"my-contract":"484|SS-MWRI-556003-GO-RFB"}}
```

Start Core with `python serve.py --plugin plugins/ss.json --status-config /private/status.json` and request `/api/provider-status?country=ss&reference=my-contract`. Run the Bell public case check twice using the same alias and database. The first read records a baseline. Core displays previous and current values for each changed field when reading the Bell export. A live transition and private delivery remain unverified.

## Public tender notices

Use a separate alias for each notice. The reference is `bid|ID|bid number`.

```json
{"ss":{"my-bid":"bid|492|SS-MGCSW-580060-GO-RFQ"}}
```

Core checks up to five pages each of [current](https://tenderportal.ppdaa.gov.ss/current-bids) and [closed](https://tenderportal.ppdaa.gov.ss/closed-bids) notices and verifies the bid number on the detail page. The list determines the stage. Core preserves the displayed time without assigning a time zone. The `bid.dates_match` flag compares calendar dates only. Check both dates before relying on a deadline.

Core reads `bid.procurement_type`, `bid.procurement_method` and `bid.procuring_entity` from the notice.
Notice 492 lists Goods and National Competitive Bidding. Notice 493 lists Consultancy Services and
Consultant's Qualification Selection. Both name the Ministry of Gender, Child and Social Welfare
and its South Sudan Women’s Social and Economic Empowerment Project (SSWSEEP).
Use the published method even when the bid number suggests a different one.

On 28 December 2026, notice 492 was closed. Its list showed 18 December 2026 at 02:00 and its detail page showed 17 December. Notice 493 (SS-MGCSW-563353-CS-CQS) was current. Both pages showed 12 January 2027, with 06:00 on the list.

Install `beautifulsoup4` and `pypdf` in Core for tender checks. Core reads up to 100 pages and 8 MiB from the linked PDF and hashes the bytes with SHA-256. It recognizes explicit English submission instructions with a day, month, year and AM or PM time. A missing, unsupported or ambiguous instruction yields a null `bid.pdf_deadline` and null comparison flags. An unreadable document fails the check.

For 492 the PDF gives no submission time. For 493 the [instructions on page 7](https://tenderportal.ppdaa.gov.ss/sites/default/files/2026-12/TERMS%20OF%20REFERENCE%20FINAL.pdf#page=7) give 12 January 2027 at 17:00. The PDF agrees with the card date (`pdf_matches_card`) but differs from the list time (`pdf_matches_list`). Core compares the displayed values without inferring a time zone or choosing a controlling deadline.

Bell tracks the stage, procurement type, method, procuring entity, available deadlines and PDF digest, including replacements at the same URL. Earlier observations may show null for the new fields or PDF deadline. The first populated values can reflect a reader upgrade. A failed check leaves the previous observation intact.

```sh
python bell.py --public-case ss --reference my-bid --organization office --environment prod --db watch.sqlite --output feed.json
```
