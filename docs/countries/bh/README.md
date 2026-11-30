# Bahrain · Read one supplier’s tender opening result

The Bahrain Tender Board publishes a **Tender Opening Report** for selected tenders. Each bidder row identifies a supplier, its offer type and its opening status. GovAPI recognizes **Financial Bid Opened** for one exact tender, supplier and offer. This establishes that the Board opened that financial bid. Contract awards are published separately in the Board’s monthly reports. [Public eTendering dashboard](https://etendering.tenderboard.gov.bh/Tenders/publicDash) · [Tender Board process](https://www.tenderboard.gov.bh/Services/Process/) · [Awarded tenders](https://www.tenderboard.gov.bh/Tenders/AwardedTenders/)

## Capture your offer

1. In the public dashboard, choose **Opened** and select **View Tender Opening Status** beside the tender. Copy the full **Tender (PA Ref.) No** from the report heading and the **Supplier Name** and **Offer Type** from the same row. Preserve the punctuation, spelling and case. A supplier may have both a `Main` and one or more `Alternate` offers. The same supplier name can appear several times.
2. Make a private directory outside Git and set its absolute path in the Core process environment as `GOVAPI_BH_REPORTS_DIR`. Inside it, create `selected-offer.json` with the three values. A local selector uses this shape.

   ```json
   {
     "tender_reference": "<complete tender and PA reference from the heading>",
     "supplier": "<exact supplier name>",
     "offer": "Main"
   }
   ```

3. From the Core checkout, install `beautifulsoup4` and `playwright` in the Core Python environment, then run `python -m playwright install chromium`. Capture the selected original with `python -m adapters.bahrain_capture selected-offer`. The helper uses the public listing and clicks its report control in a new browser session. It validates the document title, tender heading, table headers and unique supplier/offer row before saving the response bytes under their SHA-256. The local slot then points to that digest. Refreshing the capture replaces the slot only after a successful match.
4. In a separate private Core configuration JSON file, enter `{"bh":{"my-offer":"selected-offer"}}`. Run `python serve.py --plugin plugins/bh.json --status-config <local-config>`. Select **Bahrain** → **my-offer** → **Check status**. A connected MCP client can call `get_provider_status(country="bh", alias="my-offer")`.

Core rechecks the saved original’s digest and row on every read. To check for a later publication, run the capture command again. A missing tender, duplicate matching row, unrecognized status or changed layout prevents a replacement. The public opening report uses a browser session. A copied report URL did not reproduce the report in a fresh HTTP session during verification. The helper follows the Board’s public interface without a bidder account.

## Observe from one organization

From the Bell checkout, with Core running, use a private database for this offer and a local organization alias.

```text
python bell.py --public-case bh --environment prod --organization my-office --reference my-offer --core-port <port> --db <private-db> --output <private-feed.json>
```

To connect the export, restart Core with the same selector and add `--bell-feed <private-feed.json>`. Call `list_notifications(country="bh", reference="my-offer")`. Bell’s `observed_at` records when Bell first read this outcome. The report row supplies no opening timestamp. A repeated import preserves the first observation. The export and database are bound to one tender, supplier and offer. Use a separate database and export for another offer. Keep tender references, supplier names, prices, original HTML and archives outside Git.

## Submission, access and alternatives

The public opening report is available without registration or payment. A participant submits its bid separately in the Board’s eTendering system. The Board describes supplier registration and purchase of the applicable tender documents. Its FAQ documents email updates for amendments and pre-bid clarifications after purchase. The public opening outcome establishes neither delivery of such an email nor award to the bidder. [Public eTendering dashboard](https://etendering.tenderboard.gov.bh/Tenders/publicDash) · [Board process](https://www.tenderboard.gov.bh/Services/Process/) · [Supplier FAQ](https://tenderboard.gov.bh/FAQ/SupplierFAQ/)

The official browser report is a free alternative for people. AnySite also documents an API for Bahrain tender search by stage. We found no public license or source repository for the Board’s deployed platform or for that third-party connector, and did not verify support for a particular supplier’s offer in the third-party search. [Official eService directory](https://services.bahrain.bh/wps/portal/tenders_en) · [AnySite connector documentation](https://app.anysite.io/docs/api/post-api-bhtender-tenders-search)

Two separate reports were captured from the live Board interface. Core’s browser UI and the installed MCP read `Financial Bid Opened` for a main offer and an alternative offer. Each Bell database added one observation on the first import and zero on the repeat. Restarting Core rejected the old export after independently changing the selected supplier, tender or offer.

For deferred participant verification, an authorized representative of a bidding supplier should use its own submission receipt and selected offer, compare the tender and supplier identifiers, and check the precise opening row. Keep the receipt, bid and any separate award correspondence locally.
