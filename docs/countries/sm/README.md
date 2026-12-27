# San Marino · Check a land-acquisition resolution PDF and its publication date

UPTE, the national planning and building office, publishes land-acquisition documents in its **Espropri** register. Anyone can check the list and open its PDF documents without an account. A property owner, project team or adviser with a State Congress resolution can use this reader to check when UPTE posted it. The entry establishes publication. Its legal effect, the transfer of ownership, compensation and personal service require the documents and the relevant procedure. [Official UPTE register](https://www.gov.sm/pub2/GovSM/Dipartimenti/Dipartimento-Territorio-e-Ambiente/Ufficio-Pianificazione-Territoriale-e-per-l-Edilizia/Espropri.html)

1. Find the item headed **Delibera del Congresso di Stato** or **Delibera Congresso di Stato**. Copy its number and the date immediately following **del**. This is the date of the resolution.
2. Store `{"sm":{"my-resolution":"<YYYY-MM-DD>|<number>"}}` in a UTF-8 JSON file outside the checkout. Use the resolution date and numeric resolution number. Keep parcel details, addresses and parties in your own records.
3. Install `python -m pip install -r adapters/san-marino-upte/requirements.txt` and run `python serve.py --plugin plugins/sm.json --status-config "<local mapping.json>"`. In Core select **San Marino → my-resolution → Check status**. A local MCP client can call `get_provider_status(country="sm", alias="my-resolution")`.
4. Read `publication_date`. It comes from the separate **data di pubblicazione** printed beside the matched PDF. It is a local calendar date with no time of day. If the office has more than one match, omits that date, or changes the authority on the document, the lookup returns an error.

   Core matches the resolution in the register, then downloads its PDF from the same official host. It checks the PDF structure, reports `pdf_pages` and computes `pdf_sha256` over the original bytes. It accepts unencrypted PDFs up to 8 MiB and 100 pages. The file stays in memory during the check. The register supplies the identity and publication date. To verify the wording or signature, consult the original.

5. To track the publication date and PDF, use one Bell archive per resolution.

   ```sh
   python bell.py --public-case sm --reference my-resolution --organization office --environment prod --db /private/resolution.sqlite --output /private/resolution.json
   ```

   Restart Core with the same mapping and `--bell-feed /private/resolution.json`. Call `list_notifications(country="sm", reference="my-resolution")`. Bell records the first observation and changes to either field. A change to any PDF byte, including metadata, changes the digest. Repeated reads of the same date and file add no entry.

| Resolution selector | Published | PDF pages |
|---|---|---:|
| `2025-06-10\|31` | 2025-07-09 | 2 |
| `2025-06-10\|30` | 2025-07-09 | 5 |
| `2023-12-14\|34` | 2024-02-21 | 3 |
| `2023-12-28\|95` | 2024-02-21 | 2 |
| `2022-12-12\|13` | 2023-02-21 | 7 |

UPTE already provides the free lookup. The State Secretariat for Internal Affairs also maintains an official searchable register of Congress resolutions and explains how to obtain certified copies. We did not establish a public source repository for either register or an open-data licence covering the UPTE attachments. Apache-2.0 covers the GovAPI reader code. [State Secretariat resolution search and copy guidance](https://www.interni.segreteria.sm/on-line/home/delibere-congresso-di-stato.html) · [GovAPI licence](../../../LICENSE)
