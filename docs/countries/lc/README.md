# Saint Lucia · Read a dated insurer register entry

The Financial Services Regulatory Authority (FSRA) publishes a register of insurance companies **as at 31 July 2025**. Some rows explicitly state **Under Judicial Management** in the representative column. A policyholder or business can check whether the regulator included that annotation for a particular insurer and class in that edition. The page provides no appointment date, end date or delivery receipt. [FSRA register](https://fsrastlucia.org/index.php/insurance-pensions/insurance-companies/regulated-entities)

## Check one insurer

1. Open the register. Find the printed row number, full company name, class of business and judicial-management annotation **in the same row**. The supported class keys are `general` (General), `life-accident` (Long-term & Personal Accident) and `life-industrial-accident` (Long-term, Industrial Life & Personal Accident).
2. Save an alias in a local JSON file outside Git. Use a name that does not identify the firm in your UI or bot conversation.

   ```json
   {"lc":{"my-insurer":"<printed row>|<exact company name>|<class key>"}}
   ```

3. Install Pillow and beautifulsoup4 in the Python environment used for Core. Install Tesseract with its English language data and make `tesseract` available on PATH. Start the interface, select **Saint Lucia**, choose your alias and click **Check status**.

   ```sh
   python serve.py --plugin plugins/lc.json --status-config ../local/lc.json --port 8765
   ```

   Core retrieves the official article over HTTPS and verifies the heading, edition date and original sheet. It checks the sheet’s SHA-256 before using local OCR on the row number, company name, class and representative annotation. The result includes the annotation, class and register date. The applicant’s private records and the address column are outside this check. A missing annotation or mismatch produces an unavailable result.

4. In Bell, bind one organization’s archive to the same selection. A repeat poll of the same entry preserves the first local UTC observation.

   ```sh
   python bell.py --public-case lc --reference my-insurer --organization my-office --environment prod --core-port 8765 --db ../local/lc.sqlite --output ../local/lc-feed.json
   ```

5. Restart Core with the same options and `--bell-feed ../local/lc-feed.json`. An installed local MCP server can read `get_provider_status(country="lc", alias="my-insurer")` and `list_notifications(country="lc", reference="my-insurer")`. The published `register_as_of` is a date. Bell’s `observed_at` records the first local import. Reopening the archive requires the original mapping.

**Machine evidence.** Three original rows matched the printed judicial-management annotation, one in each supported class. The General and Long-term & Personal Accident entries came from separate sheets. Both were read in Chromium and through the installed MCP after restarting Core. Bell imported one item per insurer and zero on repeat. An ordinary general insurer, a mismatched row and a reassigned archive alias were rejected. Names, addresses and representatives’ details stay out of the public examples.

**Free access and code.** The FSRA article and all three register sheets were available without an account. The GovAPI reader is Apache-2.0. A reusable content licence for the original sheets, the source for the deployed register and an independent open client for this exact annotation remain unverified. [Official insurance register](https://fsrastlucia.org/index.php/insurance-pensions/insurance-companies/regulated-entities)

**Deferred operator check.** An authorized officer or judicial manager of the named insurer can compare the annotation and class with the firm’s appointment order or regulatory correspondence. Use that source to establish the effective date, current powers and any subsequent change. Private delivery requires the original service record.

Saint Lucia Customs separately announced its ASYCUDAWorld system. Its carrier or broker submission, acknowledgement and cargo-release checks use different evidence. [Government announcement](https://www.govt.lc/news/customs-upgrades-asycuda-world-system)

A registered voyage operator can prepare one synthetic MDEX maritime arrival and read its retained TEST receipt in Core, Bell and MCP. [Step-by-step TEST pilot](../dm/MDEX_VOYAGE_TEST.md)
