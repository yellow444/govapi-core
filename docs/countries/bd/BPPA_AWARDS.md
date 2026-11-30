# Bangladesh · Public supplier contract awards

The Bangladesh Public Procurement Authority (BPPA) publishes contract-award detail cards. Core checks one card for an exact invitation reference, package number and supplier. It reports **Contract award published for the selected supplier** only when the card explicitly confirms that the signer is the party named in the Notification of Award (NOA). [BPPA contract awards](https://www.bppa.gov.bd/contract-award/contract-award-list.html)

## Read an award

1. Open **Contract Awards**, then open the procurement’s detail card. Compare **Invitation/Proposal Reference No**, **Tender/Proposal Package No** and **Name of Supplier/Contractor/Consultant** with the supplier’s records. Copy each field in full, preserving case and punctuation. The card ID is the numeric part of its `contract-awards-<id>.html` URL.
2. In a private status configuration outside Git, set `{"bd":{"my-award":"bppa:<card-id>|<invitation-reference>|<package-number>|<supplier>"}}`. Start `python serve.py --plugin plugins/bd.json --status-config <local-config>` using a Python environment with `beautifulsoup4`. This public lookup needs no account, API key or D-Nothi access. Existing numeric D-Nothi aliases can share the map when the office’s training token is configured. [D-Nothi office route](README.md)
3. Select **Bangladesh → my-award → Check status**. The adapter makes a direct HTTPS GET to the selected English BPPA card. The card’s language switch must point to the same record ID. A different reference, package or supplier, repeated required field, missing date or a negative answer to the NOA identity question prevents a result.
4. Read **Award notification date** and **Contract signing date** as separate published calendar days. A connected MCP client can call `get_provider_status(country="bd", alias="my-award")`. It returns `notification_date`, `contract_signing_date` and `retrieval`. Delivery to the bidder’s inbox requires separate evidence.
5. To work with a saved original when the publisher is slow, download the exact English HTML response from the official detail URL into a private directory outside Git. Calculate the SHA-256 of the untouched bytes, name the file `<lowercase-sha256>.html`, set `GOVAPI_BD_AWARD_DIR` to that directory, and append `|<lowercase-sha256>` to the private reference in step 2. Restart Core. The reader verifies the digest and applies the same identity and date checks. MCP labels the source mode `retained`. The four-part reference in step 2 checks the live publication.

## Observe one supplier award

With Core running, import the award from the Bell checkout. Choose a private database and export for this contract.

```text
python bell.py --public-case bd --environment prod --organization my-office --reference my-award --core-port <port> --db <private-db> --output <private-feed.json>
```

Restart Core with the same configuration and add `--bell-feed <private-feed.json>`. Read `list_notifications(country="bd", reference="my-award")`. Bell preserves the two BPPA dates and adds `observed_at`, the time this organization first observed the matching card. A repeat import retains that timestamp. A change to the selected tender or supplier cannot reuse the archive. If BPPA changes one of the published dates, Bell asks the operator to review it.

## Submission and alternatives

Any reader can use the BPPA website free of charge. The national e-GP portal also offers a public contract search. Its separate registered tenderer workflow covers tender documents and electronic submission under the applicable procurement rules. Portal registration, tender document fees and evidence of delivery belong to that operation. [BPPA e-GP overview](https://www.bppa.gov.bd/e-gp.html) · [Public eContracts search](https://www.eprocure.gov.bd/resources/common/AdvSearchNOA.jsp) · [Tenderer registration](https://www.eprocure.gov.bd/RegistrationSteps.jsp?lang=en_US)

Two independent Apify actors also publish e-GP award-search APIs and advertise per-result pricing. We did not establish that they implement this BPPA check for the selected contracting party or offer public source code. BPPA publishes its web records and service guidance. We found no published backend source license for this official service. [Bangladesh e-GP Tenders & Contract Awards](https://apify.com/a-g-d/bd-egp) · [Bangladesh Tender Radar](https://apify.com/dottti/bangladesh-tender-radar)

Two official detail cards were read with distinct notification days and a separate signing day. A third genuine card explicitly recorded that the signing party differed from the party in the NOA, so Core rejected it. Browser and read-only MCP checks returned both labeled dates. Bell added one observation per separate archive and none on the repeat.

**Deferred participant check.** An authorized tendering representative of the named supplier should open their own procurement record, match the exact package and supplier, and compare the original NOA and executed agreement with the two dates. If the bidder wants to establish delivery, use the actual e-GP inbox or receipt for that package. Keep supplier names, references, original records, signatures, account details and receipts outside Git.
