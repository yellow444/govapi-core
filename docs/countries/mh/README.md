# Marshall Islands · Check a corporate registry entry

A counterparty can start with the Entity Search offered by the Republic of the Marshall Islands Corporate Registry. International Registries, Inc. and its affiliates support the registry. Use the corporate search for a legal entity. A vessel operator with an electronic ship certificate can follow the separate maritime verification procedure. [Operator’s role](https://www.register-iri.com/about-iri/) · [Corporate entity search](https://www.register-iri.com/corporate/business-entities/entity-search/) · [Vessel certificate guide](../PACIFIC_APPLICANT_SERVICES.md#marshall-islands--verify-an-issued-vessel-certificate)

## Search for an entity

1. Open the corporate registry’s **Entity Search**. Enter at least four letters of the name and choose the corresponding **Entity Type**. If you know the complete entity number, search by that number. The form offers five entity types and opened without sign-in or payment. [Registry search form](https://resources.register-iri.com/CorpEntity/Corporate/Search)
2. Select the matching entry. Names can be similar, and the search includes active, annulled, dissolved and transferred entities as well as conversions. Compare both the entity number and the legal name. [Registry search instructions](https://www.register-iri.com/corporate/business-entities/entity-search/)
3. Choose **Report**. Save the original PDF in your own files. It is labelled **Non-Resident Entity Report** and explicitly disclaims a statement of good standing. The report’s as-of timestamp applies to the registry information. Filing acknowledgements and applicant notices require separate records. [Registry search form](https://resources.register-iri.com/CorpEntity/Corporate/Search)

## Read a saved report in Core and Bell

The reader supports one-page, text-based reports for a **Corporation** whose printed **Entity Status** is **Active**. Two different reports downloaded from the public form were checked. Each gave the entity number, legal name, existence date and a GMT timestamp for the report. Other entity types and statuses remain manual. The operator downloads the original through the registry’s form. Core reads it locally.

1. Create a private directory outside the repositories. Compute the original file’s SHA-256 with `Get-FileHash -Algorithm SHA256 ./report.pdf` or `sha256sum ./report.pdf`. Copy the original there as `<lowercase-sha256>.pdf`. Set `GOVAPI_MH_REPORT_DIR` to that directory in the shell that starts Core.
2. Create a private JSON file with a local alias. The fields are the lowercase digest, full entity number, exact printed name, **Existence Date** in ISO format, and the **as of** timestamp in UTC. Convert the printed 12-hour clock to 24-hour time. For example, `01-DEC-2099 12:30:01 PM (GMT +00:00)` becomes `2099-12-01T12:30:01Z`. Replace the illustrative values below.

   ```json
   {
     "mh": {
       "my-report": "<lowercase-sha256>|800000000|EXAMPLE PACIFIC BUSINESS CORP.|2092-06-19|2099-12-01T12:30:01Z"
     }
   }
   ```

3. Install `pypdf` in the Python environment running Core. From its checkout run `python serve.py --plugin plugins/mh.json --status-config /absolute/private/cases.json`. Select **Marshall Islands** and check the alias. An installed MCP client can call `get_provider_status(country="mh", alias="my-report")`. It returns the reported Active status, `existence_date` and `report_as_of`.
4. From the Bell checkout run the command below. Use one organization and one archive for this report. A second run keeps the original observation. A later report is a different source document and requires a new alias and archive.

   ```sh
   python bell.py --public-case mh --environment prod --organization office --reference my-report --core-port 8765 --db /absolute/private/mh.sqlite --output /absolute/private/mh-feed.json
   ```

5. Restart Core with the same configuration and `--bell-feed /absolute/private/mh-feed.json`. Read `list_notifications(country="mh", reference="my-report")`. The notification includes both printed registry fields and a separate UTC `observed_at` for when Bell first saw the report. The report and legal identifiers stay on the operator’s machine.

## Requests to incorporate and applicant checks

Legal and financial professionals can start incorporation through the registry’s secure online form. It asks for the requestor’s name, company, email and professional status, the proposed corporate name and the share structure. We checked the public search, its PDF report and the blank incorporation form. The applicable filing fee, electronic acknowledgement, case-status access and private delivery of decisions require separate evidence. [Registry eligibility instructions](https://www.register-iri.com/corporate/request-to-incorporate/) · [Online incorporation request](https://www.register-iri.com/corporate/request-to-incorporate/request-to-incorporate-form/)

**Deferred applicant check.** A legal or financial professional who filed an existing request can compare its reference with the registry’s acknowledgement, any dated decision and the channel that delivered it. Keep the request and correspondence locally. Record which field connects the documents and whether a timestamp means submission, registration or delivery. The reviewed sources did not establish an external case API, event feed or transaction sandbox.

## Existing public software

The MIT-licensed Start-up Tracker includes a Marshall Islands corporation template that links to the registry search and helps organize a company’s paperwork. The reviewed template contains reference links and checklist data. It provides a free starting point for planning. We could not verify a publicly licensed implementation of the registry or a third-party client that retrieves an individual RMI filing status. [Corporation template](https://github.com/liviux/Start-up-tracker/blob/45bdef69d89f2d76671eee65d74fa0876879a7e6/content/company-templates/mh-corporation.json) · [MIT licence](https://github.com/liviux/Start-up-tracker/blob/45bdef69d89f2d76671eee65d74fa0876879a7e6/LICENSE)
