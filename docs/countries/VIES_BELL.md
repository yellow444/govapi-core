# Keep a local observation of a VIES check

A supplier can keep a dated record of a manual check for an EU customer involved in its own qualifying cross-border transaction. An observation contains the issuer, a neutral alias, whether VIES returned valid or invalid, the date VIES checked the number and the first time Bell saw that result for that date. VIES uses EL for Greece and XI for Northern Ireland. The local profile codes are `gr` and `gb`. [Commission VIES](https://ec.europa.eu/taxation_customs/vies/)

## Try a public TEST example

1. Start Core with `python serve.py --plugin plugins/de.json`. Keep a private working directory outside the Core and Bell checkouts.
2. In Bell, run `python bell.py --vies de --reference test-valid --environment test --organization my-office --db ../private/vies.sqlite --output ../private/vies.json`. Each command makes one explicit check. Try `test-invalid` with its own database and export.
3. Restart Core with `python serve.py --plugin plugins/de.json --vies-feed ../private/vies.json`. Open **Germany → Cross-border VAT registration**, choose **test-valid**, then **Read local Bell observations**. MCP clients can call `list_notifications(country="de", reference="test-valid", source="vies")`. Reading the archive uses only the local file.
4. Repeat the Bell command to check again. A repeated result on the same VIES date preserves the first observation time. A new VIES date or a different validity result produces another entry. A VIES service fault leaves the archive unchanged. For the organization's independent contact with a customer or tax authority, keep the relevant correspondence separately.

## Check a production counterparty

1. Set up your own counterparty's neutral alias through Core's `--vies-config`. Ordinary VAT checks and the public TEST examples can run without an archive key. [VIES setup](VIES.md)
2. For a production archive, generate a 32-byte random key in the private working directory. Running the following command twice against the same path will preserve the existing key.

   ```sh
   python -c "import secrets; f = open('../private/vies-key.bin', 'xb'); f.write(secrets.token_bytes(32)); f.close()"
   ```

3. Start Core with the issuer plugin, `--vies-config ../private/vies-partners.json` and `--vies-binding-key ../private/vies-key.bin`. In Bell, select your local alias, issuer, organization and `--environment prod`. Give each counterparty a distinct database and export.
4. Restart Core with the same mapping and key, adding `--vies-feed` for each export belonging to the organization. Reuse the same key across these restarts. A changed VAT number, alias or key requires a new archive. Core checks the exported binding against a keyed digest of the original issuer, environment, alias and number. Keep the mapping, key, database and exports private. A local archive is an operator record, so control access to the files and backups.

Use the explicit `source="vies"` selector for these observations. The default country archive continues to serve the country's connected service, for example Germany's FIT-Connect, Poland's KSeF or UK Notify. [Bell](https://github.com/yellow444/govapi-bell)
