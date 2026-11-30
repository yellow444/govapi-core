# Laos · Read an imported product registration in LAOREG

The Lao Food and Drug Department (FDD) publishes a registered-products dashboard. Anyone can read a product information card without an account. Core matches the registration number, exact product name and licence owner, then returns the authorization date and expiry date printed on that card. Bell records when an organization first observed that pair of dates. [LAOREG dashboard](https://laoreg.online/dash/index.php) · [FDD platform and applicant access](https://laoreg.online/)

See how the dates on a product card appear alongside Bell’s first observation. [Watch the 20-second walkthrough](https://www.youtube.com/shorts/mop5IuPd8gE)

## Select the record

1. Open the public dashboard, choose the registration number search and select **View** for the matching product. Copy **Registration Number**, **Product Name** and **Owner name** from **Product information**. This reader supports imported registration numbers containing `-IM-`. The dashboard and the detail page may differ in how completely they display dosage form. Use the three fields from the detail page for the match.
2. Save the private reference mapping outside Git. Replace the three bracketed placeholders. Keep spaces, punctuation and letter case within each label.

   ```json
   {"la":{"my-product":"<registration number>|<product name>|<licence owner>"}}
   ```

3. In the Core environment, install `beautifulsoup4`. Run `python serve.py --plugin plugins/la.json --status-config PRIVATE_MAP --port 8765`. Select **Laos → my-product → Check status**. Core repeats the dashboard's public **View** action at the fixed HTTPS address. The website uses a form POST to display the card. The card labels its dates **Autorization date** and **Expiry date**. Core preserves the calendar dates in `authorization_date` and `expiry_date`. Its state is **Product registration listed in the FDD dashboard**. An unrelated or incomplete card makes the read unavailable. [Public product information](https://laoreg.online/dash/index.php)
4. From the Bell checkout, run `python bell.py --public-case la --reference my-product --organization local-office --environment prod --core-port 8765 --db PRIVATE_DB --output PRIVATE_FEED`. Repeating a poll preserves the first UTC `observed_at` for that pair of printed dates. If the same registration, product and holder later show a different pair, Bell can record when your organization first saw those dates. The reason for a change requires confirmation from the authority.
5. Restart Core with the original mapping and `--bell-feed PRIVATE_FEED`. The locally installed MCP can call `get_provider_status(country="la", alias="my-product")` for the currently published dates and `list_notifications(country="la", reference="my-product")` for earlier observations. The official registration number and names stay out of the archive, UI result and MCP result.

## Evidence and applicant follow-up

Two different imported product cards were retrieved from the live dashboard. Chromium displayed the dates on both originals. Bell added one observation per record on first import and zero on repeat. After a restart the installed read-only MCP returned the same two printed dates and the separate UTC observation for each card. Reusing a local alias for the other registration failed the archive check. A local fixture exercised the case of a later change in the published dates. [FDD dashboard](https://laoreg.online/dash/index.php)

For an applicant-side check, an authorized representative of the licence holder can compare the published registration, holder, product and both dates with its marketing authorization. Check an amendment, suspension, renewal or delivery of a decision against the holder’s own documents or account. The registry observation establishes what FDD published. The separate LAOREG applicant module requires institutional access. The Lao Trade Portal describes the application and the Department's registration procedure. [Applicant module](https://laoreg.online/user/) · [Lao Trade Portal procedure](https://www.laotradeportal.gov.la/en-gb/search-procedure/view/6) · [FDD legislation](https://fdd.gov.la/download/contentfiles/69afbefd80fda_Law_on_Medicines_and_Medical_Products_2025_ENG_V1_clean_reviewed_EK_final_Table_of_Contents.pdf)

**Free service and published code.** The FDD searchable dashboard itself is a free alternative. LAOREG identifies SIAMED as its software foundation. A public repository or reuse license for this deployment or its data was not established. A separate regulatory platform, OpenRIMS, publishes its source under GPL-3.0. Its project describes software for national regulatory authorities. [LAOREG](https://laoreg.online/) · [OpenRIMS source](https://github.com/MSH/OpenRIMS) · [OpenRIMS license](https://github.com/MSH/OpenRIMS/blob/master/LICENSE)
