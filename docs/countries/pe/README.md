# Peru · SUNAT BETA batch processing

SUNAT's electronic billing service returns a ticket for asynchronous operations such as a daily summary. Its SOAP `getStatus` operation reads the processing outcome of that ticket. Core uses the published BETA host. It reports the result for the batch as a whole. [SUNAT environments](https://orientacion.sunat.gob.pe/guias-manuales-y-servicios-web) · [Programmer's manual, getStatus](https://cpe.sunat.gob.pe/sites/default/files/inline-files/manual_programador%20%281%29.pdf)

1. Obtain the original ticket from a synthetic summary or batch that your taxpayer software previously sent to BETA. Keep the ticket and any receipt ZIP in your local operator workspace. SUNAT documents separate environments and BETA credentials. [Testing instructions](https://orientacion.sunat.gob.pe/12-pautas-servicio-beta)
2. Set `GOVAPI_PE_BETA_USERNAME` (the complete WS-Security username) and `GOVAPI_PE_BETA_PASSWORD` in Core's process environment. In a local JSON file outside the checkout set `{"pe":{"pilot-summary":"<original BETA ticket>"}}`.
3. From Core run `python serve.py --plugin plugins/pe.json --status-config "<private-file>"`. Choose **Peru**, select the alias and click **Check status**. A bot can request `get_provider_status(country="pe", alias="pilot-summary")`.
4. SUNAT code 98 means processing, 0 means processing completed successfully, and 99 means processing completed with errors. With a ticket alone, Core shows that batch result. A completed batch can include a separate receipt (CDR) with the authority's decision.

## Follow one daily summary in Bell

1. An issuer who already holds an authorized BETA daily summary ticket can take the original `RC-YYYYMMDD-serial` from its taxpayer software. Add an alias such as `"daily-summary": "cdr:<original-RC-summary>|<original-ticket>"` under `pe` in the same private configuration. The first eleven characters of the local BETA username must identify the issuer. Keep the raw SOAP, RUC, ticket and signed source files locally.
2. Select that alias in Core and choose **Check status**. Core opens the ZIP returned by the ticket query. It checks the receipt filename, the issuer in the UBL receiver party, and both document references. The CDR response code gives **Accepted** or **Rejected**. The displayed date is the date SUNAT generated the CDR. **Unconfirmed** means the batch returned a processing status but its daily summary receipt could not be matched. The XML signature is outside this check. [Programmer's manual, sections 2.5–2.6 and Annex 1](https://cpe.sunat.gob.pe/sites/default/files/inline-files/manual_programador%20%281%29.pdf)
3. From Bell, with Core running, execute the following command. Choose a database and export path outside both repositories.

   ```text
   python bell.py --provider-events pe --reference daily-summary --environment test --organization my-office --db <private-db-path> --output <private-export-path>
   ```

4. Repeat the command. A pending batch adds zero entries. The first matched receipt adds one. Subsequent reads preserve the original UTC observation. Restart Core with the same settings and `--bell-feed <private-export-path>`. A bot can call `get_provider_status(country="pe", alias="daily-summary")` and `list_notifications(country="pe", reference="daily-summary")`.

**Access and evidence.** SUNAT's current public BETA instructions list XML structure tests for invoices, sales receipts, and credit and debit notes. They require the issuer's RUC. The general SOAP contract describes daily summaries, but admission for a new summary on the public BETA host is unconfirmed. An authorized issuer can later compare a previously issued BETA ticket and its original CDR against their own software. If no such ticket exists, ask SUNAT which environment accepts the summary. Public verification used local SOAP exchanges for pending, accepted, rejected and mismatched receipts. [BETA scope](https://orientacion.sunat.gob.pe/12-pautas-servicio-beta) · [SUNAT developer resources](https://cpe.sunat.gob.pe/guias-y-manuales)

The public BETA WSDL and imported schema expose the operation and binding. Greenter already publishes an MIT-licensed PHP client for submission, status and CDR processing. [BETA WSDL](https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService?wsdl) · [Response schema](https://e-beta.sunat.gob.pe/ol-ti-itcpfegem-beta/billService.xsd2.xsd) · [Greenter client](https://github.com/thegreenter/greenter) · [Greenter status example](https://greenter.dev/packages/ws/)
