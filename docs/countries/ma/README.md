# Morocco · Check a plant-food establishment’s ONSSA approval

A plant-food business can check how the Office National de Sécurité Sanitaire des Produits Alimentaires (ONSSA) lists its establishment for a specific activity. Core reads the approval’s original issue date and the register’s reporting date. Bell records when one organization first observed that entry. A buyer can also read these public records. [ONSSA’s English register directory](https://www.onssa.gov.ma/institutions-supervision/lists-of-approved-authorized-establishments/?lang=en)

## Select an establishment and activity

1. In the ONSSA directory, select **Plant and vegetable products** and **list of approved establishments**. In French this list is labelled **établissements agréés**. The separate *autorisés* list and the animal-products registers use other forms. Download the original PDF directly from the official HTTPS link. Keep the edition and the application papers outside Git. [ONSSA lists](https://www.onssa.gov.ma/agerements-et-autorisations/)
2. Find the approval number under **Numéro Agrément/Autorisation**. Copy the full establishment name and the full activity on that row, joining wrapped lines with one space. Some establishments hold several approvals for different activities. Read the **Date de délivrance** for the original issue day. The **Situation** date at the top of the first page gives the register’s reporting cutoff.
3. In a private UTF-8 file named `cases.json`, map an alias to the PDF path after the official hostname, the lowercase SHA-256 of the original bytes, the approval number, establishment and activity. Preserve accents and replace typographic apostrophes with straight apostrophes.

   ```json
   {"ma":{"my-approval":"<official /wp-content/uploads/... PDF path>|<sha256>|<approval number>|<full establishment name>|<full activity>"}}
   ```

4. Install the PDF table reader in Core’s Python environment and start Core from its checkout.

   ```sh
   python -m pip install "pdfplumber>=0.11,<0.12"
   python serve.py --plugin plugins/ma.json --status-config "<private-directory>/cases.json" --port 8765
   ```

   Choose **Morocco**, choose **my-approval** and click **Check status**. Core reads only a selected PDF on the official HTTPS host. The SHA-256 fixes the edition. It checks the printed heading, table columns, single approval number, owner and activity before returning a result. To use an already downloaded edition offline, start Core with `GOVAPI_MA_APPROVAL_DIR` set to an absolute private directory containing the original named `<sha256>.pdf`. PowerShell can prepare this copy.

   ```powershell
   $env:GOVAPI_MA_APPROVAL_DIR = (Resolve-Path '<private-directory>').Path
   $original = Join-Path $env:GOVAPI_MA_APPROVAL_DIR 'original.pdf'
   $digest = (Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash.ToLowerInvariant()
   Copy-Item -LiteralPath $original -Destination (Join-Path $env:GOVAPI_MA_APPROVAL_DIR "$digest.pdf")
   $digest
   ```

## Interpret the outcome

| Result | What the edition establishes |
|---|---|
| Approval listed | The publication includes the establishment, approval type, number and activity. For an edition with an **État** column, this result requires **Délivrée**. A newer format omits the separate state column. |
| Approval marked suspended | The selected row explicitly says **Suspendue**. **Date de délivrance** still gives the original issue date. The suspension date is absent. |

Core exposes `approval_issued_date` and `register_as_of`. Neither identifies receipt of the regulator’s notice by the business. A missing row, an unfamiliar state, a number repeated within the PDF, or an edition that has changed since selection yields an error. For a later edition, select and review the new original independently.

## Observe it with Bell or a bot

From the Bell checkout, run the command twice with private files dedicated to this organization and selection. Restart Core with the same alias configuration and add `--bell-feed "<private-directory>/feed.json"`.

```sh
python bell.py --public-case ma --reference my-approval --organization local-office --environment prod --core-port 8765 --db "<private-directory>/watch.sqlite" --output "<private-directory>/feed.json"
```

The read-only MCP offers `get_provider_status(country="ma", alias="my-approval")` and `list_notifications(country="ma", reference="my-approval")`. Bell’s `observed_at` is the first local UTC observation for that dated selection. The bot receives the alias and outcome. The permit number, applicant, activity, addresses and original PDF path stay local.

## Filing, access and independent verification

The operator applies to the provincial ONSSA inspection service where the establishment is located. The submission includes an administrative and a technical file. ONSSA separately describes issuance, suspension and withdrawal. The official public lists and application form can be read without registering or paying. The lookup does not retrieve a pending application or transmit a request. Fees for the applicant’s inspection or approval were not verified. [Official application procedure](https://www.onssa.gov.ma/sanitary-arrangements-and-authorizations/agribusiness-establishments/?lang=en) · [Plant-products application form](https://www.onssa.gov.ma/wp-content/uploads/2021/11/formulaire_demande_ag-autpov.pdf)

The free official directory is an alternative for checking a single establishment by hand. Morocco also documents its CKAN open-data API. A public dataset for this specific register, a public source licence for ONSSA’s deployed service, and an independent open client covering the same dated approvals could not be verified. GovAPI’s Apache-2.0 licence covers its code. A redistribution licence for the complete ONSSA PDFs was not established. [ONSSA directory](https://www.onssa.gov.ma/agerements-et-autorisations/) · [National open-data API](https://www.data.gov.ma/index.php/fr/guide-api)

Two original editions retrieved over HTTPS had reporting dates of 31 October 2025 and 10 September 2026. Three different approvals were checked, including an explicitly suspended approval in the older edition. For each, Chromium and the installed MCP displayed the issue and reporting dates, and a repeated Bell import retained one observation. A real permit number paired with a different activity was rejected.

A representative of the establishment can compare its private approval certificate with the number, activity and issue day in the relevant edition. To establish subsequent reinstatement, withdrawal or private service, compare the later written decision and its delivery evidence separately.
