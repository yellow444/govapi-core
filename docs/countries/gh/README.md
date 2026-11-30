# Ghana · Check a public procurement contract award on GHANEPS

A supplier can find a contract award on GHANEPS, Ghana’s public procurement portal. Core reads the approval date from the procuring entity’s English, one-page **Notification of Contract Award** for the named supplier. The guide applies to the template that names the supplier, repeats the tender title and states a price in GHS. Multiple-lot awards with a supplier table use a different template. [GHANEPS Awarded Contracts](https://www.ghaneps.gov.gh/epps/viewAllAwardedContracts.do)

## Select one award

1. Open **Awarded Contracts** in the public dashboard. Read the procuring entity, supplier, lot and award date in the chosen row. Open its **Notice PDF** directly over HTTPS. The download link on `www.ghaneps.gov.gh` contains the numeric `resourceId`, `documentId`, English language and notice type `430`. This public step is free and requires no account. Save the original bytes in a private directory outside Git.
2. Read **In reply please quote** and **RE** in the PDF. Find the head of entity's approval in paragraph 2. Copy the quoted reference, full entity, tender title and named supplier exactly, joining wrapped lines with a single space. Two sampled letters used the same reference for different procurements. The document and the named parties matter.
3. Calculate the SHA-256 of the original bytes. In a private UTF-8 `cases.json`, replace each placeholder below. The first two values are the numeric identifiers from the official download link, in resource/document order. The remaining values come from the approved notice. The bot sees `my-award` as its reference.

   ```json
   {"gh":{"my-award":"<resourceId>/<documentId>|<lowercase-sha256>|<quoted tender reference>|<full procuring entity>|<full tender title>|<full awarded supplier>"}}
   ```

4. Install `pypdf>=5` in Core's Python environment. Run Core from its checkout:

   ```sh
   python serve.py --plugin plugins/gh.json --status-config "<private-directory>/cases.json" --port 8765
   ```

   Select **Ghana**, select **my-award**, then read the status. By default Core requests only the selected official PDF over HTTPS and checks its digest before reading the operative sentence. To read the already downloaded original offline, set `GOVAPI_GH_AWARD_DIR` to its absolute private directory and store it under its lowercase digest plus `.pdf`. For example, in PowerShell:

   ```powershell
   $env:GOVAPI_GH_AWARD_DIR = (Resolve-Path '<private-directory>').Path
   $original = Join-Path $env:GOVAPI_GH_AWARD_DIR 'original.pdf'
   $digest = (Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash.ToLowerInvariant()
   Copy-Item -LiteralPath $original -Destination (Join-Path $env:GOVAPI_GH_AWARD_DIR "$digest.pdf")
   $digest
   ```

   Use that environment variable when starting Core to select offline mode. The digest pins the bytes obtained by the operator. A changed notice requires independent review and a new selection. If the provider is unavailable, the live reader reports an error.

## Observe the same award

From the Bell checkout, run:

```sh
python bell.py --public-case gh --reference my-award --organization local-office --environment prod --core-port 8765 --db "<private-directory>/watch.sqlite" --output "<private-directory>/feed.json"
```

Repeat the command, then restart Core with the same alias mapping and `--bell-feed "<private-directory>/feed.json"`. In the installed read-only MCP use `get_provider_status(country="gh", alias="my-award")` and `list_notifications(country="gh", reference="my-award")`. Core returns the approving authority's calendar day as `decision_date`. Bell preserves the first local UTC observation in `observed_at`. These fields do not establish when a supplier received an individual notice, signed the contract or got paid. Titles, suppliers, contact details, prices and source identifiers stay in the operator's files.

## Access, evidence and existing tools

GHANEPS lets a registered supplier submit tenders and receive alerts, reminders and tender notifications. Fees and bid security depend on the individual tender. A bidder or its authorized representative can compare its private submission acknowledgement and any award notification with the public letter, retaining delivery evidence on its own machine. No private bidder workflow was exercised. [GHANEPS supplier functions](https://www.ghaneps.gov.gh/epps/home.do) · [Public Procurement Authority process](https://ppa.gov.gh/implementation-of-the-ghanas-electronic-procurement-system-ghaneps/)

Three award PDFs were retrieved directly from the official site over certificate-verified HTTPS. The test workstation's resolver timed out, so a separate public DNS lookup supplied the server address. The official hostname and certificate checks were preserved. The approval dates in paragraph 2 matched the public list for all three selections. Each retained original passed the Chromium and installed MCP checks. Repeated Bell imports kept one observation per supplier and tender. Reassigning the same alias to a different award with the same quoted reference caused Core to reject the previous archive. The independent applicant comparison is deferred.

The Open Contracting Partnership offers free compiled Ghana procurement data and publishes its Ghana collector under BSD-3-Clause. Its registry links to the publisher's dataset licence. ProspectGhana provides a public contract directory and a free account with one saved monitoring item. Its Growth plan lists government contract intelligence. A public source licence for the GHANEPS application or the ProspectGhana service was not established. GovAPI's Apache-2.0 licence covers the code. Permission to redistribute complete notice PDFs was not verified. [OCP Ghana data and publisher licence](https://data.open-contracting.org/en/publication/85) · [Ghana collector](https://github.com/open-contracting/kingfisher-collect/blob/main/kingfisher_scrapy/spiders/ghana.py) · [Collector licence](https://github.com/open-contracting/kingfisher-collect/blob/main/LICENSE) · [ProspectGhana directory](https://prospectghana.com/ghana/government-contracts) · [ProspectGhana plans](https://prospectghana.com/pricing)

## Independent GRA E-VAT check

Ghana Revenue Authority offers free invoicing software for eligible VAT-registered businesses and an integration option for existing invoicing systems. During integration onboarding GRA supplies the API documentation, tests the integration and signs it off. The GRA guide describes the receipt's signature, QR, timestamp, serial number, receipt number and machine registration code. An authorized taxpayer or its integration operator can use a GRA-assigned test environment to match one approved synthetic receipt with the API result and verify its QR. Keep the issued documentation, original response and identifiers locally. A public TEST endpoint and a receipt-status API contract still need evidence. [GRA E-VAT](https://gra.gov.gh/e-services/e-vat/) · [GRA onboarding guidelines, section 10](https://gra.gov.gh/wp-content/uploads/2024/07/E-VAT-GUIDELINES_20240222.pdf)
