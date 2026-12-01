# Check a counterparty's VAT registration for cross-border trade

A supplier preparing an intra-EU transaction can use the European Commission's VAT Information Exchange System (VIES) to check a customer's VAT identification number. Select the jurisdiction that issued the customer's number. Core and the read-only MCP show the issuer, validity and the Commission's check date. They omit the VAT number, trader name, address and the agency's raw response. [Commission guide](https://europa.eu/youreurope/business/finance-and-tax/vat/check-vat-number-vies/index_en.htm) · [Government service](https://ec.europa.eu/taxation_customs/vies/)

## Try the official test service

1. Run `python serve.py --all-plugins` from the Core checkout. Select **Germany**, open **Cross-border VAT registration**, choose **test-valid**, and click **Check VAT registration**. Expect **TEST · Valid for cross-border VAT** and a date. The result comes from a Commission test server. [Official test contract and scenarios](https://ec.europa.eu/taxation_customs/vies/checkVatTestService.wsdl)
2. Select **Poland**, then **test-invalid**. Expect **TEST · Invalid for cross-border VAT**. A service fault, timeout or mismatched response produces an error and supplies no validity result.
3. Connect the local MCP bridge. Call `get_vat_registration(country="de", alias="test-valid")` or `get_vat_registration(country="pl", alias="test-invalid")`. A host can discover the tool and both test aliases by reading `govapi://local/capabilities`. [MCP guide](../../MCP.md)

On 2026-12-01, the read-only `get_vat_registration` MCP route returned Germany `test-valid` with `valid=true` and Poland `test-invalid` with `valid=false`; both responses reported the check date as 2026-12-01 and the test environment. Source review at Core commit [`0aded6b`](https://github.com/yellow444/govapi-core/commit/0aded6bef90c3f8701cac4c4213bdc060bacbc8b) shows each synthetic check sends an HTTPS request to the Commission's VIES TEST endpoint. This source review does not establish which Core revision served the MCP call, and no packet trace was captured. No live registration lookup, filing, or tax-authority notice was involved. [Official VIES test contract](https://ec.europa.eu/taxation_customs/vies/checkVatTestService.wsdl)

The same Commission service supports 27 EU member states and Northern Ireland. Select **Greece** (`gr`) for **EL**. Select **United Kingdom** (`gb`) for the **XI** prefix covering Northern Ireland's trade in goods with the EU. For the other 26 profiles, the VIES issuer code is the uppercase two-letter country code. [Commission service availability by issuer](https://ec.europa.eu/taxation_customs/vies/rest-api/check-status) · [UK guidance on XI VAT numbers](https://www.gov.uk/register-for-vat/selling-or-moving-goods-between-northern-ireland-and-the-eu)

## Check your customer's registration

1. For a transaction you are entitled to verify, obtain the customer's VAT number from your business records. Use VIES for the purpose described in the Commission's service terms. The production SOAP service accepts a number without its country prefix. [Commission production contract and terms of use](https://ec.europa.eu/taxation_customs/vies/checkVatService.wsdl)
2. Create a JSON file outside both checkouts. Use the issuing country's Core profile as the outer key and a neutral local alias as the inner key. Replace the placeholder with the number from your own records.

   ```json
   {"de": {"customer": "<VAT number without DE>"}}
   ```

3. Run `python serve.py --all-plugins --vies-config /private/path/vies.json`. Choose **customer** in Germany's VAT panel, or call `get_vat_registration(country="de", alias="customer")`. The predefined test aliases always use the test endpoint. A configured counterparty uses the production endpoint. The number is sent only to the Commission for the selected check.
4. Read the result and check date together. An invalid result may mean the number has not been activated for intra-EU transactions. The relevant national administration handles registrations and corrections. This lookup supplies no filing status, consultation certificate or notification from the tax authority. [Commission explanation of valid and invalid results](https://europa.eu/youreurope/business/finance-and-tax/vat/check-vat-number-vies/index_en.htm)

## Coverage and independent alternatives

The Commission's `check-status` resource listed 28 issuer codes. A hosted TEST run through Core exercised all 28 profiles, alternating the Commission's valid and invalid examples. All 28 replies matched the requested issuer and example. The test service simulates these outcomes centrally. A live national-register result for a particular customer still requires an eligible operator with a genuine transaction.

The public VIES website offers a free manual lookup. Cone's MIT-licensed PHP SDK publishes a working client for the Commission's REST interface. VIES API is a separate commercial provider with published plans. These confirm an existing free service, reusable public client code and a commercial alternative. The Commission publishes its service contracts. Public source for the deployed VIES backend was not verified. [Free government lookup](https://ec.europa.eu/taxation_customs/vies/) · [Open-source PHP client](https://github.com/conedevelopment/vies-php) · [Commercial plans](https://viesapi.eu/offer/)

## Keep a dated local observation

Bell can record a single manual VIES check for one organization. Reopen the result offline in Core or select the VIES source in MCP. [Bell guide and private key setup](VIES_BELL.md)
