# Finland · PRH company status

## Public YTJ Open Data read

PRH publishes basic Finnish Business Information System records through a free JSON API that is updated daily. The company lookup accepts an exact Business ID. PRH says the public API covers companies registered or pending at the Finnish Trade Register; it excludes private traders and company email addresses and phone numbers. Use only a Business ID you are authorized to check. [PRH open data](https://avoindata.prh.fi/en) · [YTJ OpenAPI schema](https://avoindata.prh.fi/opendata-ytj-api/v3/schema?lang=en) · [API information and reuse terms](https://avoindata.prh.fi/en/info/swagger-ui)

The API schema labels `tradeRegisterStatus` as the company's Finnish Trade Register status and `status` as the Business ID status. The official `STATUS3` code list defines `1` as Pending, `2` as Valid and `5` as Business ID invalidated. For company situations the schema lists `SANE`, `SELTILA` and `KONK` and describes these as possible restructuring, liquidation or bankruptcy situations. Core preserves the codes without translating them into a legal conclusion. `REK_KDI` combines register-entry and register codes; Core returns that composite source value without interpreting it. It also returns optional registration and end dates and the source record's `lastModified` value. That timestamp has no timezone in the published schema; Core read time is reported separately in UTC. [PRH `REK_KDI` code list](https://avoindata.prh.fi/opendata-ytj-api/v3/description?code=REK_KDI&lang=en) · [PRH `STATUS3` code list](https://avoindata.prh.fi/opendata-ytj-api/v3/description?code=STATUS3&lang=en)

## Configure one company reference

1. Outside the checkout, add a neutral alias for an existing company's Business ID to the local status configuration:

   ```json
   {"fi": {"my-company": "prh:1234567-1"}}
   ```

   `1234567-1` is the structural example published by PRH, not a live test selection. Replace it with the Business ID you are authorized to check. The `prh:` reference requires seven digits, a hyphen and one digit. [PRH Business ID format](https://www.prh.fi/en/companiesandorganisations/yhdistysrekisteri/business_id.html)

2. Start Core with `--plugin plugins/fi.json --status-config <absolute-local-file>`. Select **Finland**, choose the alias and click **Check status**. This read uses no Core credentials and makes one HTTPS request to PRH's public YTJ API.

Core verifies one exact Business ID match and returns only the Trade Register status code, Business ID status code, company-situation codes and dates, registration/end dates, source record modification time, and Core read time. Names, addresses, website, contact details, and raw provider rows are not returned. A missing record, multiple matches and service/response failures are reported separately. Core does not interpret codes as an approval, read the separate registered-notifications API, or establish that a filing was received, processed or delivered.

PRH requires source attribution and licenses the data under CC BY 4.0. Core identifies the Finnish Patent and Registration Office (PRH) and links to the source and license. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Verification

On 2026-12-01 at 20:33:34.321051 UTC, one exact corporate record match was read through Core's source MCP stdio interface. Source attribution and the CC BY 4.0 license were present. The source record's `lastModified` timezone is unspecified; this UTC timestamp is the Core observation time. No identifier, name, address or raw provider row was retained. This observation covers one public status read only; it does not verify a filing, notice, delivery, receipt, provider TEST flow or Bell behavior.
