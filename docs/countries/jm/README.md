# Jamaica · Read a public contract award date

Jamaica's electronic procurement portal, GoJEP, publishes contract award notices. Use this reader to answer “On what date was this contract awarded?” for a tender you select. Anyone can open the award notice PDF without an account. [GoJEP award notices](https://www.gojep.gov.jm/epps/viewCaNotices.do)

1. Find the tender in **Contract Award Notices**. Copy the numeric `resourceId` from its title link. Core checks the first five pages of the public list and opens the **Notice PDF** in the matching row. For older notices or a different printed reference, use the PDF link's `resourceId` and the exact **Tender Reference Number** separated by `|`.
2. Save a UTF-8 JSON file outside the checkout. The first example uses the procurement number. The second pins a specific PDF.

   ```json
   {"jm":{"my-award":"11121006","other-award":"11326270|10967618"}}
   ```

3. From the Core checkout, install the PDF reader into the Python environment that runs Core and start the local interface.

   ```console
   python -m pip install -r adapters/jamaica-gojep/requirements.txt
   python serve.py --plugin plugins/jm.json --status-config "<local mapping.json>"
   ```

4. Select **Jamaica → my-award → Check status**. The local MCP tool accepts `get_provider_status(country="jm", alias="my-award")`. A match returns **Contract award notice published** and the **Contract award date** as `decision_date` in YYYY-MM-DD format. GoJEP also prints the commencement and dispatch dates in the same PDF. Read the award date when assessing when the contract was awarded.

   Core fetches one English notice directly from GoJEP. It checks the document title and the full tender reference, then reads the award date under its own heading. A missing date, changed layout or different tender produces a lookup error. The response contains the result and date. Bidder names, identifiers, addresses, amounts and PDF contents stay out of the response. The public list matched 11121006 to PDF 11327315 (2026-12-23) and 10967618 to PDF 11326270 (2026-12-11).

5. To track the award date, run Bell with a separate archive for each configured reference.

   ```console
   python bell.py --public-case jm --reference my-award --organization office --environment prod --db /private/award.sqlite --output /private/award.json
   ```

   Restart Core with the same configuration and `--bell-feed /private/award.json`. Use `list_notifications(country="jm", reference="my-award")` to read the first observation and later date changes. Repeated dates add no entry. If you switch from a procurement number to a pinned PDF, start a new archive.

GoJEP already provides the free public lookup. The Jamaica Accountability Meter Portal also offers a public procurement tracker. JAMP says its tracker stopped receiving updates after the last quarter of 2020. An open-source release of GoJEP or JAMP's tracker, and a reuse licence for the GoJEP notice PDFs, were not established from their public pages. GovAPI's Apache-2.0 licence covers the reader code. [Government account of GoJEP](https://jis.gov.jm/procurement-portal-to-be-upgraded/) · [JAMP procurement tracker](https://www.jampja.org/what-we-do/procurement-tracker/)
