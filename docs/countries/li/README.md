# Liechtenstein · Trustee-company licences and VAT returns

## Read a trustee company's FMA licence change

The Financial Market Authority (FMA) publishes quarterly changes to the authorisations of financial intermediaries. The **Treuhandgesellschaften** category covers trust companies. Its rows identify the company, the date and the nature of the change under the Trustees Act (`TrHG`). Core reads the dated result in one retained report. For a current entry, consult the FMA register separately. [FMA quarterly publications](https://fma-li.li/de/standort/finanzmarktteilnehmer) · [FMA register](https://register.fma-li.li/search)

| Section and remarks in the report | Core outcome |
| --- | --- |
| Erteilte Bewilligungen · Eingeschränkt erteilt · nach TrHG | Trust company licence granted with restrictions |
| Erteilte Bewilligungen · Vollumfänglich erteilt · nach TrHG | Trust company licence granted in full |
| Erloschene Bewilligungen · Zurückgegeben · nach TrHG | Trust company licence returned |

A return, revocation, expiry and suspension have different meanings in the report. Only the three combinations above are supported. The profile covers corporate trustees with a name on one printed line. It excludes individual trustees, funds, other categories and changes under other laws.

1. Download a German quarterly PDF from the FMA publications page. Find the heading, exact corporate name, date and remarks in the trustee-company row. `Stand` is the date of the report. The column `Datum` belongs to the licence change.
2. Compute SHA-256 of the unmodified PDF. Save it under `<lowercase SHA-256>.pdf` in a private directory outside Core. Set `GOVAPI_LI_FMA_DIR` to its absolute path. Keep the source URL and download details alongside the original. Core supports text-readable reports up to 2 MiB and 24 pages.
3. Save your local selection outside Git. Use ISO dates and the complete legal name as printed.

   ```json
   {"li":{"my-licence":"<PDF SHA-256>|<quarter-end date>|<exact trust company name>|<change date>"}}
   ```

4. Install `pypdf` in the Python environment used to run Core. Start the local interface, select **Liechtenstein**, choose **my-licence** and check the result.

   ```sh
   python serve.py --plugin plugins/li.json --status-config ../local/li.json --port 8765
   ```

5. From the Bell checkout, use one database per organization and selected change. Run the command again to verify that the unchanged report produces zero additional observations.

   ```sh
   python bell.py --public-case li --reference my-licence --organization my-office --environment prod --core-port 8765 --db ../local/li.sqlite --output ../local/li-feed.json
   ```

6. Restart Core with the same options and `--bell-feed ../local/li-feed.json`. The installed MCP can call `get_provider_status(country="li", alias="my-licence")` and `list_notifications(country="li", reference="my-licence")`. Both expose `licence_change_date` and `report_as_of`. Bell supplies its local first observation time in `observed_at`. Reopening the archive requires the original PDF and selection. Keep a new alias for another change or edition.

**Verification.** The 30 June 2026 quarterly PDF contained three matching corporate entries. Two grants dated 9 and 14 April had different scopes. A return dated 5 May appeared in the separate section for ceased licences. The running Core interface and installed stdio MCP returned the outcome, change date and report edition for all three. Each Bell archive gained one observation on first read and zero on repeat. All three reopened after a restart. Reassigning a local alias to another company caused Core to reject the original feed. A later change to a company's authorisation requires new evidence. A private date of service and the conditions attached to a restricted grant require the authority's actual notice.

**Free alternatives and code.** The FMA register and the quarterly PDFs were accessible without a login. A licence for the deployed register's implementation or for redistributing its reports was not established. GovAPI reads an operator-supplied original without redistributing it. [FMA register](https://register.fma-li.li/search) · [Quarterly reports](https://fma-li.li/de/standort/finanzmarktteilnehmer)

**Deferred operator check.** An authorized officer of the named trust company can compare the exact firm, licence-change date, applicable law and full or restricted scope with their own FMA decision. For a return, compare the notice to the return recorded in the report. Check private service and any later change separately. Keep the original, identification details and correspondence outside Git.

## File and reopen a VAT return in e-MWST

The Tax Administration provides the e-MWST portal free of charge. From January 2025 the electronic service covers VAT registration and deregistration, returns and corrections, applications, messages and account information. People with signatory authority recorded in the commercial register can designate a trusted representative in **eVertretung**. The representative signs in with their own **eID.li**. [Tax Administration e-MWST](https://www.llv.li/de/landesverwaltung/steuerverwaltung/mehrwertsteuer/e-mwst) · [Government announcement of 30 October 2024](https://www.llv.li/de/medienmitteilungen/e-government-neue-basisdienste-sowie-emwst-portal-praesentiert)

An authorized user can reopen the list of electronically submitted returns and view the details of one submission. The announcement establishes this post-filing lookup. The reviewed material does not specify a numbered submission receipt, a machine-readable response, an external filing API, a provider timestamp or delivery of a separate message. A reusable source licence for the deployed tax portal and a public TEST environment were not established. [Government description of filing and readback](https://www.llv.li/de/medienmitteilungen/e-government-neue-basisdienste-sowie-emwst-portal-praesentiert)

**Deferred filer check.** A commercial-register signatory or a representative already appointed in eVertretung can use the firm's existing submission. Open the submitted-return overview, select the original or correction for the relevant VAT period and compare its details with the firm's local return. Record privately whether the portal displays a submission reference, a filing time or a downloadable receipt, and exactly what each label means. Use the actual correspondence to establish separate delivery. The FMA profile has no tax account access.
