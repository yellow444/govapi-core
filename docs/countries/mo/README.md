# Macao · Read a Labour Affairs Bureau procurement award

Core reads the award date for one company from an original bilingual decision published by the Labour Affairs Bureau (DSAL). The supported document is a numbered, single-page **Consulta escrita – Resultado da adjudicação** with one corporate awardee. The public can read the decision without a supplier account. [DSAL procurement register](https://www.dsal.gov.mo/pt/standard/concurso_publico_c.html)

## Select and read the award

1. Select a project in the DSAL procurement register. Open its **Resultado da adjudicação** PDF. Choose a document hosted under `www.dsal.gov.mo/download/pdf/written_consultation/` whose filename is formatted as `YYYYMMDD_ADNNN.pdf`. This reader supports written consultations with a numbered `A.D.` procedure, one company, an award value in MOP and a delivery term in days, weeks or months. Other procedures or newer links to the central portal have different documents.
2. Save the unmodified PDF outside Git and calculate its lowercase SHA-256. In PowerShell use `(Get-FileHash "<private decision.pdf>" -Algorithm SHA256).Hash.ToLowerInvariant()`. Copy the entire Portuguese project title under **Denominação do projecto** and the company under **Nome do adjudicatário**. Join wrapped lines with a space and retain case and punctuation.
3. Save the following mapping as a local UTF-8 JSON file outside the checkout. Replace all four placeholders with the original values. Keep the original PDF, filename, hash, company and procedure details private.

   ```json
   {"mo":{"my-award":"<PDF filename>|<lowercase SHA-256>|<Portuguese project title>|<Portuguese corporate awardee>"}}
   ```

4. Install `pypdf` in the Python environment running Core, then start `python serve.py --plugin plugins/mo.json --status-config "<private cases.json>"`. Select **Macao SAR, China → my-award → Check status**. Core fetches only the selected document, checks its digest, and compares the issuing authority, decision type, procedure number, project, date and supplier table. It displays the date printed as **Data de adjudicação**. If the publisher replaces the PDF, review the new original before choosing a new archive.
5. In Bell run `python bell.py --public-case mo --reference my-award --organization local-office --environment prod --db "<private archive.sqlite>" --output "<private feed.json>"`. A second poll preserves the first UTC observation. Restart Core with the same mapping and `--bell-feed "<private feed.json>"` to show the archive.
6. In an installed read-only MCP client use `get_provider_status(country="mo", alias="my-award")` and `list_notifications(country="mo", reference="my-award")`. Core returns the decision date and source. Bell reports when the organization first observed the award. Personal delivery, contract signature and payment require separate evidence.

## Filing and the supplier account

The Financial Services Bureau's central Public Procurement Website publishes procurement notices and award information. Registered suppliers can view their own projects through the Single Account or the Business and Associations Platform. A bidder should follow the procedure and submission instructions for the specific procurement. An official third-party API for submitting a bid, a public TEST contract and a supplier-specific delivery callback were not established. [Central procurement website](https://www.pcp.gov.mo) · [Financial Services Bureau notice on supplier access](https://www.gov.mo/pt/noticias/837480/)

**Deferred human acceptance.** A representative of the awarded company can select its own DSAL project, compare the procedure, awarded entity and decision date in Core with its original decision, and repeat the Bell poll. Check any private notice and its delivery time in the registered supplier's own channel. Record the step, source, comparison result and discrepancy locally. Keep credentials, selection details and original notices outside Git.

## Free alternatives and public code

DSAL publishes the original decisions free of charge. An independent reader can also subscribe to the public Macau PCP RSS feed without an account. Its generator code is public. The separately maintained Macao Zhaobiao V2 project publishes a procurement search and collection application. For the RSS generator no licence was located. For Zhaobiao V2, GitHub identifies an Apache licence in `OPENCC-LICENSE.txt`; coverage of the application's own code was not established. GovAPI's Apache-2.0 licence covers its implementation. [RSS feed](https://alexsiu.github.io/macau-pcp-rss/feed.xml) · [RSS generator](https://github.com/alexsiu/macau-pcp-rss) · [Macao Zhaobiao V2](https://github.com/musthesijie/macao-zhaobiaoV2) · [OpenCC licence file](https://github.com/musthesijie/macao-zhaobiaoV2/blob/main/OPENCC-LICENSE.txt)

**Automated evidence.** Two different DSAL decisions fetched over HTTPS returned their printed award dates in Chromium. Each archive added one observation and zero on repeat. After restart, the installed MCP read each matched decision and one Bell observation. Reassigning an alias to the other procurement prevented the old archive from loading.
