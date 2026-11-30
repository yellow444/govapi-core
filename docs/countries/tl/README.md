# Timor-Leste · BCTL bank licence decisions

Core reads a published Governing Board decision that grants a definitive Level C bank licence to one named bank. The 9 September 2026 BCTL release names the bank in its heading, describes the grant in its opening paragraph, and says the bank submitted its application in February 2025. Core reports the printed publication date. The date the licence took effect and its current standing require separate evidence. [BCTL press releases](https://www.bancocentral.tl/news/bctl/)

1. Open the English BCTL press release for the definitive bank licence. Copy the 32-character article key after `/news/public/detail/`, the complete legal name from the heading and the calendar date printed next to it. Save the mapping outside the repository. Replace the three placeholders below with the values for your selected bank.

   ```json
   {"tl":{"my-bank":"<article key>|<exact legal name>|<YYYY-MM-DD>"}}
   ```

2. Install `beautifulsoup4` in the Core Python environment. Start Core with the local mapping. Select **Timor-Leste**, choose **my-bank** and click **Check status**. Core reads the official article over HTTPS. Both the heading and the grant in the body must identify the same bank. The record returns the publication date and the type of licence granted.

   ```sh
   python serve.py --plugin plugins/tl.json --status-config ../local/tl.json --port 8765
   ```

3. Run Bell against the running Core in a separate terminal. Each archive tracks one bank and announcement. The first matching read adds an observation with a local UTC timestamp. Reading it again preserves that time.

   ```sh
   python bell.py --public-case tl --reference my-bank --organization my-office --environment prod --db ../local/tl.db --output ../local/tl-feed.json
   ```

4. Restart Core with the same options and `--bell-feed ../local/tl-feed.json`. A connected read-only MCP client can call `get_provider_status(country="tl", alias="my-bank")` for the published grant and `list_notifications(country="tl", reference="my-bank")` for its observation. The latter returns the publication date and Bell’s separate `observed_at`. Updating the alias to point to a different announcement makes the previous feed incompatible.

**Filing and access.** BCTL accepts a written application through the applicant’s designated spokesperson with a non-refundable processing fee. Its instructions cover the proposed business, capital, charter, shareholders, administrators and financial plan. The public release index and full article can be read free of charge without an account. No public submission API, TEST interface or private delivery receipt was established for this procedure. [BCTL licence applications](https://www.bancocentral.tl/stats/lic_app/) · [BCTL press releases](https://www.bancocentral.tl/news/bctl/)

**Free alternative and code.** A person can read the original decision on the BCTL website. GovAPI’s reader is Apache-2.0. No open licence for the BCTL website code or its content, or independent open-source client for this grant, was identified. The financial institution overview also describes the regulated sectors. [BCTL financial institutions](https://www.bancocentral.tl/stats/fin_inst/)

**Public pilot.** Core retrieved the Board’s announcement from the official website. The browser displayed the grant and its publication date. Bell added one local observation on the first read and preserved it on the next. After restarting Core, an installed MCP server read the same grant and archived observation. The pilot covered one published decision.

**Deferred applicant check.** The licensed bank’s designated spokesperson can compare the Board’s notice with its own signed decision, licence class, effective date and any private notification. Keep the decision, applicant details, licence identifiers and any delivery receipt locally.

## Procurement and customs

The official procurement guide says a finalized evaluation moves a procurement into **Awarded**. Its instructions link a procurement document ID to an **Awarded Vendors** section and distinguish the document publishing date from the award date. The live award list timed out or disconnected during this review. A supplier can compare the entry with its own award notice when the list is available. The portal’s vendor alerts concern matching opportunities. Its terms require attribution and restrict use of its contents. [Award guide](https://www.eprocurement.gov.tl/publicPage/showPage/24) · [Award listing](https://www.eprocurement.gov.tl/awards/listAwarded) · [Portal help](https://www.eprocurement.gov.tl/publicPage/showPage/7) · [Terms of use](https://www.eprocurement.gov.tl/publicPage/showPage/4)

The existing customs route concerns filing through the National Single Window. A licensed customs broker can compare an authorized filing and the reply for the same declaration. The external message format, case status and delivery channel remain open research. [Timor-Leste Customs](https://customs.gov.tl/doing-business/national-single-windows/)
