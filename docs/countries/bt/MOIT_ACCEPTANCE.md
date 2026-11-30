# Bhutan · Read the Department of Surface Transport’s acceptance of a bid

Use the e-GP **Letter of Acceptance (LOA)** published by the Ministry of Infrastructure and Transport for one works contract. The Department names a supplier and states that it accepts that supplier’s bid. The same letter instructs the supplier to confirm acceptance, provide security and sign a contract. Each of those later steps needs separate evidence. [Ministry tender notices](https://moit.gov.bt/category/notice-inviting-tendersquotations/) · [Ministry award publications](https://moit.gov.bt/issuance-of-letter-of-acceptance/)

## Read one letter

1. Open the Ministry notice and its attached PDF. Check the issuer **Department of Surface Transport**, the heading **Letter of Acceptance (LOA) of Tender/Proposal ID**, **Contract No**, **Date**, and the name under **To**. Preserve the PDF locally. Its official attachment address must start with `https://www.moit.gov.bt/wp-content/uploads/`. Take the remaining `YYYY/MM/filename.pdf` from that address.
2. Calculate SHA-256 over the PDF bytes. Outside Git, create a JSON configuration with a local alias. Replace each placeholder below and keep the separators. Match the full contract number and supplier name including capitalization and punctuation.

   ```json
   {"bt":{"my-bid":"YYYY/MM/filename.pdf|sha256|tender-id|contract-number|supplier-name"}}
   ```

3. Core can download the configured attachment over HTTPS. To read a retained copy, set `GOVAPI_BT_LETTER_DIR` to an absolute directory outside Git. Store the identical PDF in that directory as `<sha256>.pdf`. Keep the original URL and private acquisition record with it. In this mode Core reads the local bytes, so the operator must establish their provenance.
4. Install `pypdf` in the Core environment and run the command below from the Core checkout. Open the localhost URL, choose **Bhutan**, select **my-bid** and check the status. Use `get_provider_status(country="bt", alias="my-bid")` through the read-only MCP for the same result.

   ```text
   python serve.py --plugin plugins/bt.json --status-config /absolute/private/cases.json
   ```

5. From the Bell checkout, poll the configured Core port. Use a separate database and export for this organization and selected letter. Restart Core with the same alias mapping and `--bell-feed /absolute/private/bt.json` to read the observation through `list_notifications(country="bt", reference="my-bid")`.

   ```text
   python bell.py --public-case bt --environment prod --organization office --reference my-bid --core-port 8765 --db /absolute/private/bt.sqlite --output /absolute/private/bt.json
   ```

Core and MCP return **Department accepted the selected supplier’s bid** and `decision_date` from the letter’s **Date** beside **Contract No**. Bell records its first local observation in UTC as `observed_at`. Names, addresses, prices, bank details, source identifiers and signatures remain outside both outputs.

## Evidence and access

Two Ministry-published letters from November 2025 matched separate tender IDs, contract numbers and suppliers. Direct requests to the Ministry from the test machine reset. Google’s public document viewer fetched the two Ministry attachment URLs and returned the complete PDFs. Their printed fields agreed with the independently indexed official pages. Chromium read both retained documents through Core. Each Bell archive gained one event on its first poll and zero on the second. After a restart the installed MCP read both pairs of status and observation. Reassigning a local alias to the other letter caused Core to reject the old archive.

The Ministry freely publishes selected letters. The public e-GP register offers a separate award search. The bidder manual covers registration and bidding. A commercial actor provides a tender and award API. The public material reviewed does not establish a source-code license for either the deployed e-GP service or that actor, or a reuse license for the Ministry letters. GovAPI stores the original locally. [Government award search](https://www.egp.gov.bt/resources/common/AdvContractListing.jsp) · [Bidder manual](https://mof.gov.bt/wp-content/uploads/2021/01/Bidder-Tendering-User-Manual-Version-2.0.pdf) · [Third-party actor](https://apify.com/a-g-d/bt-egp)

**Deferred supplier check.** An authorized representative of the named supplier can compare its bid receipt, the letter in its e-GP account and the public PDF. Check the tender, contract, addressee and letter date. Verify delivery in the supplier’s own account and contract signing from the executed agreement. The public reader performs no submission.
