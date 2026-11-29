# Dominican Republic · Match a supplier to a published procurement award

The Dirección General de Contrataciones Públicas (DGCP) publishes OCDS releases for individual contracting processes. A release can contain several awards and each award can list several suppliers. Bell selects **one award in one process**, checks that its published status is `active` and finds the configured supplier in that award. It archives the published **award date**, which can differ from the release or contract date. [DGCP API](https://datosabiertos.dgcp.gob.do/datos-abiertos/apidgcp/docs) · [National awards dataset](https://datos.gob.do/dataset/adjudicaciones-secp) · [OCDS award status definitions](https://standard.open-contracting.org/latest/en/schema/codelists/#award-status)

## Import one supplier award

1. From the procurement records you follow, determine the process OCID, the specific award ID and the supplier's `DO-RPE-…` identifier. A supplier may share an award with other listed suppliers. This record alone gives no per-supplier amount, exclusive award, contract execution or decision on an appeal.
2. Save the **original DGCP release package** in a private directory outside both repositories. In the DGCP API documentation, use the OCDS release operation for one OCID, or run a one-off extraction using PowerShell. Supply private paths and the selected public identifier locally.

   ```powershell
   $processOcid = Read-Host "Process OCID"
   $releasePath = Read-Host "Path outside the checkouts for the DGCP release"
   $releaseUrl = 'https://datosabiertos.dgcp.gob.do/api-dgcp/v1/ocds/releases?ocid=' + [Uri]::EscapeDataString($processOcid)
   Invoke-WebRequest -Uri $releaseUrl -OutFile $releasePath
   ```

   Serve the source from your own store. The DGCP terms require commercial applications to separate data extraction from end-user reads and specify request limits. Core and MCP read only the local Bell export. The importer accepts one original 1.1 package up to 256 KiB with one release and an award or award-update tag. A download error, missing award or missing supplier yields no event. [DGCP conditions, §§2–4](https://datosabiertos.dgcp.gob.do/content/Terminos%20y%20condiciones%20API-DGCP.pdf)

3. Create a private UTF-8 mapping. Choose neutral aliases and dedicate each alias to a single process, award and supplier combination. Keep the IDs as strings.

   ```json
   {
     "country": "do",
     "environment": "prod",
     "organization": "procurement-team",
     "references": {"my-award": {
       "ocid": "<process OCID>",
       "award_id": "<award identifier within this process>",
       "supplier_id": "<full DO-RPE supplier identifier>"
     }}
   }
   ```

4. From Bell, pipe the matched event into the single-organization archive.

   ```powershell
   python receipt_snapshot.py --config "<mapping.json>" --reference my-award --input "<release.json>" | python bell.py --input - --db "<archive.sqlite>" --output "<feed.json>"
   ```

5. From Core, run `python serve.py --plugin plugins/do.json --bell-feed "<feed.json>"`. Read the event in the Dominican Republic notifications pane or through `list_notifications(country="do", reference="my-award")`. Bell exports the local alias, the event **Supplier listed on active procurement award** and `awards[].date` in UTC. Re-importing the same match deduplicates it. A later cancellation does not erase the archived historical observation. Check the latest DGCP release for the award's current standing.

The importer reads a trusted local extract. It checks the package's DGCP marker, process, award, supplier, status and date. An edited JSON file cannot provide independent proof of publication. GovAPI imports no complaint decision or action from the procurement portal.

A public DGCP release exercised the complete Bell → Core → installed MCP path. It contained three awards and the active one listed five suppliers. The selected supplier and award date matched the independently downloaded Open Contracting Partnership copy. Two imports produced one event. Selecting another supplier or a cancelled award produced none. The source records and identifiers were kept outside Git. [OCP publication](https://data.open-contracting.org/en/publication/22)

## Existing free and public tools

DGCP offers public search and downloads. The Open Contracting Partnership republishes historical DGCP releases and maintains the BSD-3-Clause OCDS Kit. A third-party DGCP MCP server also has public source for browsing releases and procurement records. We could not confirm a reuse license for that server. [DGCP public portal](https://datosabiertos.dgcp.gob.do/) · [OCP Dominican Republic archive](https://data.open-contracting.org/en/publication/22) · [OCDS Kit](https://github.com/open-contracting/ocdskit) · [Third-party DGCP MCP source](https://github.com/marcosfabiangarciadrv-rgb/dgcp-mcp-server)
