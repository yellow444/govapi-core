# Eswatini · Follow a published intention to award

A supplier can check whether the Eswatini National Provident Fund (ENPF) named it as the **best evaluated tenderer** in a one-page notice published through the Eswatini Public Procurement Regulatory Agency (ESPPRA). The notice distinguishes this decision from a contract and identifies a review period. Core reports the printed date of first publication. Bell records when one organization first observed the notice. [ESPPRA intentions catalogue](https://esppra.co.sz/award_intention.php)

## Select the notice

1. Open the catalogue and download an ENPF tender intention. Check the notice’s procuring and requesting entity, tender number and **Details of Best Evaluated Tenderer**. The supplier must be the exact **Name of Tenderer** under that heading. Other bidders have a separate table.
2. Record the printed **Date of First Publication**. Use the original date and file even if the catalogue subsequently changes. The reader supports one-page, text-based ENPF notices naming a single supplier and identifying the Controlling Officer as approval authority.
3. Compute the SHA-256 of the downloaded PDF. Run `Get-FileHash -Algorithm SHA256 ./notice.pdf` in PowerShell or `sha256sum ./notice.pdf` on Linux. Use the lowercase digest. From the PDF link on the official host, copy the encoded path after `/documents/intentions/`. A space in the filename is written as `%20`.
4. Create a private JSON file outside both repositories. The five fields below are the relative publication path, file digest, printed tender number, best evaluated supplier and printed date in ISO format. Replace the example values with your selection.

   ```json
   {
     "sz": {
       "my-notice": "historical/Example%20notice.pdf|<lowercase-sha256>|EXAMPLE-17/2099|Example Engineering Ltd|2099-05-04"
     }
   }
   ```

## Read the publication and first observation

1. Install the optional PDF reader in Core’s Python environment with `python -m pip install pypdf`. Start Core from its checkout with `python serve.py --plugin plugins/sz.json --status-config /absolute/private/cases.json`. By default Core retrieves the selected PDF from ESPPRA and checks its digest. To read the original offline, save it as `<lowercase-sha256>.pdf` in a private directory and set `GOVAPI_SZ_NOTICE_DIR` to that directory before starting Core.
2. In the local interface select **Eswatini** and check `my-notice`. A configured MCP client can call `get_provider_status(country="sz", alias="my-notice")`. The result includes `notice_published_on`.
3. From the Bell checkout run the following command. Keep a separate archive for each organization and selected notice.

   ```sh
   python bell.py --public-case sz --environment prod --organization office --reference my-notice --core-port 8765 --db /absolute/private/sz.sqlite --output /absolute/private/sz-feed.json
   ```

4. Run the import again. The existing observation retains its original timestamp. Restart Core with the same arguments plus `--bell-feed /absolute/private/sz-feed.json`. Call `list_notifications(country="sz", reference="my-notice")`. The notice carries its publication date and the separate UTC `observed_at` recorded by Bell. Give a different tender a new alias and a separate archive.

**Access and existing software.** The regulator’s catalogue and linked PDF downloads were accessible without an account or payment. The reviewed pages did not identify a publicly licensed implementation of the regulator’s website or a separate machine client for the selected tenderer. GovAPI Core and Bell are available under Apache-2.0. [ESPPRA catalogue](https://esppra.co.sz/award_intention.php)

**Deferred supplier check.** A tender representative can compare the printed designation against their own bid and any later correspondence. To establish a contract signature, actual delivery to the supplier or a subsequent review decision, retain the corresponding separate record locally. Keep the selected identifiers, PDF, correspondence and credentials out of Git.
