# Kyrgyzstan · Read a supplier's historical procurement award

Kyrgyzstan’s Ministry of Finance Public Procurement Department published procurement releases that the Open Contracting Partnership (OCP) preserved. The catalogue covers January–September 2022, records its last retrieval on 22 October 2022 and marks the collection discontinued. An award in the files can predate 2022. Core reads the award’s own date and the compiled release’s separate date. [OCP publication, access and licence](https://data.open-contracting.org/en/publication/29)

## Find and retain one original

1. Download the archived annual JSONL gzip from the catalogue. The compressed 2022 file is approximately 1.05 GB. Work outside Git. The original contains bidder and contact information. [Official archive download](https://data.open-contracting.org/en/publication/29/download?name=2022.jsonl.gz)
2. Locate the compiled release with the exact procurement OCID from your local record. Each decompressed line is a complete JSON object. Save one original line to a private directory as `<its-sha256>.json`. Hash the bytes you actually save, including any final newline. Core reads up to 8 MiB for that single object. Keep the annual source, edition and your local extraction record for provenance. The bundled utility prompts for an OCID and stops at the first matching compiled release within the size limit. It prints no identifiers. Check the compiled date and the selected award before using the file.

   ```sh
   python docs/countries/kg/extract_release.py /private/kyrgyzstan_2022.jsonl.gz /private/kg-records
   ```
3. Within that release, match the integer `tender.id` and the selected integer `awards[].id`. The selected award must have `status=active` and a dated decision. Follow `award.relatedBid` to the one bid with the matching string `id`, `status=valid` and a single `tenderers[].id`. Match that party in `parties`. Require both supplier and tenderer roles, the exact registered legal name and the identifier scheme `KG-INN`. The party ID must consist of the scheme and the same tax identifier.
4. Put the following mapping in a local UTF-8 JSON file. The digest is over the selected line, not the full archive.

   ```json
   {"kg":{"my-award":"<release SHA-256>|<OCID>|<tender ID>|<award ID>|<related bid ID>|<party ID>|<exact legal name>"}}
   ```

5. Set `GOVAPI_KG_AWARD_DIR` to the absolute private directory containing the release. Start Core from its checkout. Choose **Kyrgyzstan**, select **my-award** and check its status.

   ```sh
   python serve.py --plugin plugins/kg.json --status-config ../local/kg.json --port 8765
   ```

6. Start Bell from its checkout with a separate database and export for the one organization. Run it a second time with the same arguments to confirm that the first observation is preserved.

   ```sh
   python bell.py --public-case kg --reference my-award --organization my-office --environment prod --core-port 8765 --db ../local/kg.sqlite --output ../local/kg-feed.json
   ```

7. Restart Core with the same selection and append `--bell-feed ../local/kg-feed.json`. An installed MCP client can now call `get_provider_status(country="kg", alias="my-award")` and `list_notifications(country="kg", reference="my-award")`. The dates `award_date` and `compiled_release_date` come from the historical release, and `observed_at` is Bell’s local first observation in UTC. Procurement IDs, supplier names and original JSON stay in local files.

**What this establishes.** The selected supplier submitted the valid bid linked by the active award in that edition. The catalogue notes inconsistent lot references and missing links from contracts to awards. Core uses neither kind of link. Contract signing, performance, payment, delivery of a bidder notice and current status each need other evidence. For this profile, the catalogue’s 2022 coverage applies to the compiled release date.

**Machine evidence.** Two distinct corporate suppliers matched two original compiled releases. Both award dates were in April 2016. Their compiled releases were dated January 2022. The archived objects carried no award supplier array. The explicit award-to-bid reference and the matching bidder’s legal identity established the link. Both originals passed through the running Core UI and installed stdio MCP. Each Bell archive gained one observation on first read and zero on repeat. Both survived a restart. An archive whose alias was reassigned to the other procurement was rejected.

**Existing access and software.** The OCP archive is publicly downloadable without an account. OCP records that the publisher did not declare a data licence. The Ministry’s historical procurement listing and weekly OCDS dashboard are credited as the underlying government services. Current access, code licences for their deployed software and a bidder submission TEST were not established. [OCP metadata and quality notes](https://data.open-contracting.org/en/publication/29) · [Government procurement portal](http://zakupki.gov.kg/popp/view/order/list.xhtml) · [Historical OCDS dashboard](http://ocds.zakupki.gov.kg/dashboard/weekly)

**Deferred participant check.** An authorized bid manager for the named supplier or a procurement officer of the buying authority can compare the tender, award, bid, registered supplier and award date in the saved release with their own procurement decision. Compare the two published dates with Core and the UTC first observation with Bell. Use the bidder’s own mailbox or procurement account to establish any date of delivery. Keep procurement and tax identifiers, notices and raw originals outside Git.
