# Nicaragua: La Gaceta publication status

## Public lookup

Open [Consultas](https://www.lagaceta.gob.ni/Consultas) without signing in. Enter the full registration number and select **Buscar**. The site also accepts an entity name. Use the number for repeat checks and require exactly one row with the same **N° Registro**.

On 25 December 2026, an [entity search](https://www.lagaceta.gob.ni/consultas?t=1&search=Coca-Cola) supplied the public example `2026-M1661`. Two [number searches](https://www.lagaceta.gob.ni/consultas?t=1&search=2026-M1661) each returned one matching row.

| Field | Observed value |
| --- | --- |
| Fecha de Ingreso | 19/05/2026 |
| Tipo Trámite | MARCAS-MARCAS |
| Estado | Publicado |
| N° Gaceta | 96 |
| Fecha Publicación | 29/05/2026 |
| Fe de Errata | - |

The [edition link](https://www.lagaceta.gob.ni/ediciones?search=29%2F05%2F2026) confirmed issue 96 and its date. **Publicado** describes the notice. Trademark registration requires separate evidence.

## Bell comparison

Core reads `intake_date` and `procedure_type` from the exact registration row. It follows the official edition search link and requires one result. The linked issue and date appear as `edition_issue` and `edition_date`. The flags `issue_mismatch` and `date_mismatch` compare these values with the registration row independently. For 2026-M1661 both flags were false. Missing or ambiguous editions stop the read.

Bell compares these values alongside the status, issue, publication date and errata. A corrected discrepancy creates another observation. Older entries retain their original values and show null for the added fields. A dash means the row lists no correction.

For a missing or ambiguous match, failed request or changed table layout, retain the last valid snapshot and retry. Flag only confirmed field changes. Both reads agreed. Live transitions and private delivery remain unverified. Confirm automated access terms before scheduling checks.

## Local Core and Bell

Install `beautifulsoup4` in Core's Python environment. Put `{"ni":{"my-notice":"2040-M9999"}}` in a private status file outside the checkout, replacing the fictional number with your full registration number. Start Core and query the alias.

```sh
python serve.py --plugin plugins/ni.json --status-config /private/status.json
curl 'http://127.0.0.1:8765/api/provider-status?country=ni&reference=my-notice'
```

The adapter currently recognizes `Publicado` with a valid issue and publication date. Other states require a verified example. The errata field is `-`, a correction issue number, or an issue followed by `/YYYY-MM-DD` when a correction date is present.

Run Bell from its checkout. Use one database per notice and keep the alias and organization fixed.

```sh
python bell.py --db /private/notice.sqlite --public-case ni --reference my-notice --organization office --environment prod --output /private/notice.json
```

Repeat the command to compare against the latest observation. A return to a previous value creates a new entry. To read the archive in Core, add `--bell-feed /private/notice.json` after the first successful check.
