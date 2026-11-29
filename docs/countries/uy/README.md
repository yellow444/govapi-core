# Uruguay · Match a supplier to an ARCE procurement award

The Agencia Reguladora de Compras Estatales (ARCE) publishes historical state purchases as OCDS releases. Bell reads an original monthly award package and matches a local alias to the process, award and listed supplier. The resulting event records that **the supplier was listed on an active award in that publication**. The date comes from the award itself. Several suppliers or awards may belong to the same procurement. [ARCE's dataset and downloads](https://catalogodatos.gub.uy/dataset/arce-datos-historicos-de-compras) · [ARCE's field mapping and contract](https://www.gub.uy/agencia-reguladora-compras-estatales/datos-y-estadisticas/datos/open-contracting)

## Import one award

1. From the procurement records you follow, identify the case-sensitive `ocid`, the award's `id` and the supplier's published `id`. Use the complete agency identifier as printed, including its prefix and leading zeros. A name is insufficient to identify a supplier.
2. Download the relevant annual archive from the national catalogue. Extract the original monthly file named `a-MM-YYYY.json` for the publication month. The `l-` files contain calls for tenders. Keep the unmodified JSON outside both repositories. Bell accepts ARCE's 1.1 package with its own publisher, catalogue URI, data license and process prefix. The importer accepts files up to 64 MiB. [Dataset](https://catalogodatos.gub.uy/dataset/arce-datos-historicos-de-compras) · [ARCE open data license](https://www.gub.uy/agencia-reguladora-compras-estatales/datos-y-estadisticas/datos/licencia-datos-abiertos)
3. Create this UTF-8 mapping in a private directory. Use neutral aliases and reserve each one for its original combination.

   ```json
   {
     "country": "uy",
     "environment": "prod",
     "organization": "procurement-team",
     "references": {"my-award": {
       "ocid": "<ARCE process identifier>",
       "award_id": "<award identifier in that process>",
       "supplier_id": "<supplier identifier exactly as published>"
     }}
   }
   ```

4. From Bell, import the monthly file into your organization's local archive.

   ```powershell
   python receipt_snapshot.py --config "<mapping.json>" --reference my-award --input "<monthly-awards.json>" | python bell.py --input - --db "<archive.sqlite>" --output "<feed.json>"
   ```

5. From Core, run `python serve.py --plugin plugins/uy.json --bell-feed "<feed.json>"`. Open Uruguay's notifications or call `list_notifications(country="uy", reference="my-award")` through local MCP. The selection requires one matching process release, one active award with the configured ID, and exactly one occurrence of the supplier within the award. Ambiguous matches and cancellation releases produce no event. Repeat imports of the same match preserve one archive row.

The event uses `awards[].date` in UTC. The inspected January 2024 records encode the date at midnight UTC. This conveys the award date, without establishing the time of day at which a legal decision took effect. A prior monthly publication records a historical result. Check subsequent releases for cancellation or amendment. The import does not establish that a contract was signed or paid, or that the supplier received an official notification. Uruguay's administrative notification service (SON) is a separate channel. [ARCE publication policy](https://www.gub.uy/agencia-reguladora-compras-estatales/sites/agencia-reguladora-compras-estatales/files/2025-03/politica-de-publicacion-ocds.pdf) · [AGESIC SON](https://www.gub.uy/agencia-gobierno-electronico-sociedad-informacion-conocimiento/politicas-y-gestion/programas/son-notificaciones-comunicaciones-digitales)

The January 2024 package contained 8,910 releases. In the recorded check, one matched award carried a December 29, 2023 award date. Two Bell imports yielded one event, and a cleanly installed MCP bridge read the same date from Core. The names and identifiers stayed in the local source files. [Original 2024 archive](https://catalogodatos.gub.uy/dataset/5203d170-e9ec-44d3-b09c-c0ef02270cc9/resource/12508c0e-6857-406b-8aca-a63e66920e9f/download/ocds-2024.zip)

## Free data and tools

The government catalogue provides the datasets without credentials. ARCE also documents its release and record lookups. For working with OCDS data in bulk, Open Contracting Partnership publishes OCDS Kit under BSD-3-Clause. GovAPI's local import makes one matched decision available through Bell and MCP. Credit **Agencia Reguladora de Compras Estatales, Datos Históricos de Compras** and retain the dataset and license links when reusing the data. [ARCE catalogue](https://catalogodatos.gub.uy/dataset/arce-datos-historicos-de-compras) · [ARCE license](https://www.gub.uy/agencia-reguladora-compras-estatales/datos-y-estadisticas/datos/licencia-datos-abiertos) · [OCDS Kit](https://github.com/open-contracting/ocdskit)
