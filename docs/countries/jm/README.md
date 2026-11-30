# Jamaica · Read a public contract award date

Jamaica's electronic procurement portal, GoJEP, publishes contract award notices. Use this reader to answer “On what date was this contract awarded?” for a tender you select. Anyone can open the award notice PDF without an account. [GoJEP award notices](https://www.gojep.gov.jm/epps/viewCaNotices.do)

1. Find the tender in **Contract Award Notices**. Open **Notice PDF**. Copy the numeric `resourceId` from the PDF link and the **Tender Reference Number** printed inside the notice. The title link opens a different workspace and may prompt for a login.
2. Save a UTF-8 JSON file outside the checkout. Use the exact reference, including punctuation and spaces. The two values belong to the same award.

   ```json
   {"jm":{"my-award":"<PDF resourceId>|<Tender Reference Number>"}}
   ```

3. From the Core checkout, install the PDF reader into the Python environment that runs Core and start the local interface.

   ```console
   python -m pip install -r adapters/jamaica-gojep/requirements.txt
   python serve.py --plugin plugins/jm.json --status-config "<local mapping.json>"
   ```

4. Select **Jamaica → my-award → Check status**. The local MCP tool accepts `get_provider_status(country="jm", alias="my-award")`. A match returns **Contract award notice published** and the **Contract award date** as `decision_date` in YYYY-MM-DD format. GoJEP also prints the commencement and dispatch dates in the same PDF. Read the award date when assessing when the contract was awarded.

Core fetches one English notice directly from GoJEP. It checks the document title and the full tender reference, then reads the award date under its own heading. A missing date, changed layout or different tender produces a lookup error. The response contains the result and date. Bidder names, identifiers, addresses, amounts and PDF contents stay out of the response. On 30 November 2026 the same published notice returned a matching result in Core and through a local MCP stdio client. This profile supports public award reading. Bell events, bid submission and access to supplier correspondence are outside its scope.

GoJEP already provides the free public lookup. The Jamaica Accountability Meter Portal also offers a public procurement tracker. JAMP says its tracker stopped receiving updates after the last quarter of 2020. An open-source release of GoJEP or JAMP's tracker, and a reuse licence for the GoJEP notice PDFs, were not established from their public pages. GovAPI's Apache-2.0 licence covers the reader code. [Government account of GoJEP](https://jis.gov.jm/procurement-portal-to-be-upgraded/) · [JAMP procurement tracker](https://www.jampja.org/what-we-do/procurement-tracker/)
