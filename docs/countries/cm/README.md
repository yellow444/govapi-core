# Cameroon · public procurement results

## Find the tender and award

The ARMP advanced search works without an account. For a Core lookup, enter the full tender number in the keyword field (`mots_cles`). Preserve the slashes and encode the query value. [Search for 010/MO/AONO/CIPM/2026](https://www.armp.cm/recherche_avancee?mots_cles=010%2FMO%2FAONO%2FCIPM%2F2026).

Two keyword searches returned both publications below. Two searches using the tender reference field (`reference_avis`) returned only the invitation. Use the keyword search to discover decisions that mention the number in their text.

- [Invitation 63946](https://armp.cm/details?id_publication=63946&type_publication=AO) identifies the CNDDR procurement of computer equipment dated 3 July 2026.
- [Award notice 37244](https://www.armp.cm/details?id_publication=37244&type_publication=COMM) cites the same number, buyer and subject. It names LE TRANSPORTEUR SARL ET NYS SARL for the single lot and lists a corrected total of 44,921,475 FCFA including tax. The [signed scan](https://pridesoft.armp.cm/_lib/file/doc/0903/2026/10/01/CNDDR/CNDDR%20COM%20026.pdf) confirms the result.

The latest verified stage is award publication. The notice invites the recipient to sign within 72 hours of publication. A signed contract or a later cancellation requires separate evidence.

## Bell change tracking

Repeat the keyword search and follow the result pages. Check the full reference, buyer and subject before accepting a match. Keep the publication type and ID together as the key. For this example the keys are `AO/63946` and `COMM/37244`. Read the document to determine the event since a communiqué can cover different decisions.

Use the first complete result set as the baseline. Compare later reads for new publications and changes to the decision, supplier or amount in existing records. Ignore result order and repeated links. Keep the previous snapshot on a failed or incomplete read. A missing result alone cannot establish cancellation.

The repeated searches and award reads agreed. This check confirms public retrieval. A live change and delivery to a bidder remain unverified.

## Local check

Configure an alias in the private Core status file. The reference contains the full tender number, the buyer acronym and a distinctive subject phrase.

```json
{"cm":{"my-tender":"010/MO/AONO/CIPM/2026|CNDDR|acquisition du materiel informatique"}}
```

Start Core with `python serve.py --plugin plugins/cm.json --status-config /private/status.json`. Read `/api/provider-status?country=cm&reference=my-tender` or call MCP `get_provider_status` with country `cm` and alias `my-tender`. The result includes the invitation ID and each confirmed award with its publication date, supplier and corrected total including tax in FCFA. The example returned `Award published` with publication date 1 October 2026.

The reader accepts a single page with one matching invitation and up to nine explicit single-lot awards. Multiple awards are shown separately. An unsupported decision, incomplete page or ambiguous table stops the check. Bell keeps the last valid snapshot.

```sh
python bell.py --db /private/tender.sqlite --public-case cm --reference my-tender --organization office --environment prod --output /private/tender.json
```

Start Core with `--bell-feed /private/tender.json` after the first export. Repeat the Bell command and call MCP `list_notifications` with country `cm` and reference `my-tender` to see new decisions and field changes keyed by publication ID.
