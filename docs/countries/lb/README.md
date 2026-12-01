# Lebanon · follow a public procurement lot

The Public Procurement Authority publishes awarded lots and signed contracts. A supplier can use Core to answer two questions about one lot. When did the authority publish the award, and when did the parties sign the contract? The award publication date can differ from the provisional decision date. Contract start and end dates can also differ from the signature date. [Bid evaluation results](https://www.ppa.gov.lb/en/awards) · [Contract signatures](https://www.ppa.gov.lb/en/contracts)

1. Open a row's **Details** on the English site. In **Announcement** copy the purchase code and note the numbered lot. In **Awarding** check the lot's **Result**, **Awarded supplier** and **Award publish date**. In **Contracting** check **Supplier** and **Date Signed**. The number in the tender page address is separate from the purchase code.
2. Save the details page using your browser's **Save page as → Webpage, Single File** option (`.mhtml`). Store it in a private folder outside the repositories. Compute its SHA-256 using `Get-FileHash` or `sha256sum`, then name the file `<lowercase-sha256>.mhtml`. Set `GOVAPI_LB_PPA_DIR` to that folder. Each update uses a newly saved original.
3. In a separate private file, for example `cases.json`, map your alias to the archive, page number, purchase code, lot number and exact supplier name. **All values below are placeholders.**

   ```json
   {"lb":{"my-lot":"<lowercase-sha256>|<page-number>|<purchase-code>|<lot-number>|<supplier>"}}
   ```

4. Install `beautifulsoup4` in the Python environment running Core. Start `python serve.py --plugin plugins/lb.json --status-config /private/cases.json`. Select **Lebanon → my-lot** and read the dated stages. Your local MCP client can call `get_provider_status(country="lb", alias="my-lot")`. When several lots share a supplier, Core requires a printed lot association before attributing a signature. A matching award can therefore appear on its own.
5. In Bell run `python bell.py --public-case lb --environment prod --reference my-lot --organization office --core-port 8765 --db /private/lot.sqlite --output /private/lot-feed.json`. Restart Core with the same options and `--bell-feed /private/lot-feed.json`. Read the Bell panel or call `list_notifications(country="lb", reference="my-lot")`. Bell stores the first local observation of each stage. The procurement authority's dates are preserved separately.

## Filing, delivery and free alternatives

The free PPA website already provides searchable opportunities, bid evaluation results and contract signatures to suppliers and the public. The Institute of Finance cites Article 109 on free public access. The reviewed materials identify no published source repository for the PPA portal and no documented public external bid-submission or award-status API. GovAPI's reader is open source under Apache-2.0. The portal returned HTTP 403 to a plain programmatic request during verification. The browser's single-file save makes the read reproducible offline. [PPA public search](https://www.ppa.gov.lb/en/global-search) · [Institute of Finance, Article 109](https://institutdesfinances.gov.lb/sites/default/files/2024-06/PP-Law-Session2-Competition-and-SMEs-participation-Sept21.pdf#page=34)

Use the filing instructions for the chosen tender. For example, Banque du Liban's published conditions require post or hand delivery and provide a numbered, dated receipt. A public award or signature establishes neither receipt of a supplier's bid nor delivery of a personal notice. A supplier with an authorized bid should retain its receipt and any addressed communication locally. An integration operator can ask PPA for the documented external interface, eligible caller, TEST access and correlation fields. [PPA search for Banque du Liban tender documents, Article 11 in the reviewed conditions](https://www.ppa.gov.lb/en/global-search)

Three original PPA tender pages independently matched three published awards to three signatures. Verification used the public pages without a bidder account. Names, document identifiers, prices and original files stay with the operator.
