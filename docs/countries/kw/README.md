# Kuwait · Regulated e-money providers and agency API access

## Read a company’s e-money classification

The Central Bank of Kuwait (CBK) publishes one **Service Type** under each corporate heading in its English e-Money Services Providers register. Core matches the complete heading in one card and returns the published **Large e-Money Service Provider** or **Small e-Money Service Provider** classification. The cards supply no date of approval or private delivery. [CBK register](https://www.cbk.gov.kw/en/supervision/regulated-entities/e-payment-of-funds-companies/emoney-services-providers)

1. Copy the company name from its heading, including any printed abbreviation and any digits in the legal name. Omit the separate list position that precedes the name. Reordering the cards preserves the match. Save the name under a neutral alias in a local JSON file outside Git.

   ```json
   {"kw":{"my-provider":"<exact company name and printed abbreviation>"}}
   ```

2. Install `beautifulsoup4` in the Core Python environment. Start Core, select **Kuwait**, choose **my-provider** and click **Check status**. Core retrieves the official page over HTTPS. If the company is missing or its name or classification is ambiguous, the lookup fails.

   ```sh
   python serve.py --plugin plugins/kw.json --status-config ../local/kw.json --port 8765
   ```

3. In Bell, record the first time your organization sees the classification. Repeating the same poll adds zero entries. Each classification gets its own first observation time. A return to a previously observed class reuses its original observation.

   ```sh
   python bell.py --public-case kw --reference my-provider --organization my-office --environment prod --core-port 8765 --db ../local/kw.sqlite --output ../local/kw-feed.json
   ```

4. Restart Core with the same options and `--bell-feed ../local/kw-feed.json`. The installed read-only MCP can call `get_provider_status(country="kw", alias="my-provider")` for the live register and `list_notifications(country="kw", reference="my-provider")` for the local archive. The archive requires the original alias-to-company mapping. Its `observed_at` records Bell’s first local observation in UTC.

**Evidence and access.** On 30 November 2026 the CBK register showed four Large and four Small provider cards. One of the eight company names also appears verbatim in a CBK announcement among the companies approved for registration as Small e-Money Service providers. The announcement is dated 24 November 2024. The current register gives no effective date for the classification. Core reads the current card alone. [CBK register](https://www.cbk.gov.kw/en/supervision/regulated-entities/e-payment-of-funds-companies/emoney-services-providers) · [Earlier announcement](https://www.cbk.gov.kw/en/cbk-news/announcements-and-press-releases/press-releases/2024/11/202411240700-cbk-adds-7-new-companies-to-the-register-of-e-payment-services-providers-e-money)

One company in each class was read through the running Core interface and the installed MCP. Each Bell archive recorded one initial observation and zero on a repeat poll. Both reopened after a restart. Reassigning an alias to a different company caused Core to reject the previous archive.

The CBK register is free to read without an account. GovAPI publishes its reader under Apache-2.0. Public source for the deployed register, a licence for redistributing its contents, and an independent open client for the same register remain unverified. The separate CBK e-payment services portal requires a login and image verification. [CBK e-payment services](https://www.cbk.gov.kw/en/supervision/e-payment-services) · [Participant portal](https://epayservices.cbk.gov.kw/)

**Deferred operator check.** An authorized officer of the published company can compare its legal name and class with the firm’s own CBK registration decision. An effective date or private delivery needs the decision or a corresponding receipt. Keep the originals outside Git.

## Find an agency operation behind the CAIT gateway

CAIT’s non-production developer portal publishes application onboarding instructions and a public API catalogue. An agency tester can use it to find the owner of a service and ask for its UAT contract. The two descriptions inspected on 30 November 2026 demonstrate HTTP requests. Neither supplied a Kuwaiti case reference, filing result or delivery receipt. [API catalogue](https://developer.api-non-prod.cait.gov.kw/apis) · [Getting started](https://developer.api-non-prod.cait.gov.kw/index.php/get-started)

## What the public entries contain

| Catalogue card | Evidence from its API description |
| --- | --- |
| Proof of Delivery | The card is labelled **Abacus** and uses placeholder copy. Its Swagger page identifies **httpbin.org 0.9.2**, using OpenAPI 3.0, with generic operations including `GET /get` and `POST /post`. The page supplies no recipient, originating authority or receipt format for a public service. [Proof of Delivery](https://developer.api-non-prod.cait.gov.kw/api/50) |
| Invoice | This Abacus card opens the same httpbin description. It does not document a Kuwaiti invoice submission, a government-issued invoice identifier or a way to retrieve a processing outcome. [Invoice](https://developer.api-non-prod.cait.gov.kw/api/48) |

The catalogue and descriptions were readable without an account. The onboarding guide describes application credentials and a token for UAT, with separate email approvals for production. The review established neither the eligibility or price for a specific agency API nor a public source repository or reuse licence for the deployed gateway or a government case client. Publishing an OpenAPI description makes the interface visible. The licence and implementation of any future agency service need their own evidence. [Getting started](https://developer.api-non-prod.cait.gov.kw/index.php/get-started) · [API catalogue](https://developer.api-non-prod.cait.gov.kw/apis)

## What an agency tester can verify

1. Choose one actual service and the responsible agency. Ask its service owner or CAIT onboarding contact which application role can file or retrieve a case, whether a supplier may act for the agency, and which UAT product, scopes, costs and terms apply. Request the agency-owned specification with the base URL, operation, version and response for that service. [CAIT onboarding](https://developer.api-non-prod.cait.gov.kw/index.php/get-started)
2. For an approved application, follow the UAT credential and token instructions. Keep the credentials outside Git. Before a transaction, have the service owner identify the issuer of the reference, what each result code means, and whether a response time belongs to submission, decision or delivery.
3. Use an existing authorized UAT case for a read when available. If the agency permits a new synthetic filing, agree on the test organization and destination, submit once and save its acknowledgement locally. For an uncertain outcome, use the documented lookup or contact the agency before resubmitting.
4. Read the same case using the assigned reference and compare its status with the service owner’s result. If the service claims delivery, identify the recipient, delivery stage and provider timestamp on a separate receipt or event. A gateway token or echoed HTTP payload cannot establish those facts.

An operator can share the service name, documented caller role, environment, operation and evidence type. Keep case references, keys, tokens and original responses locally. The public GovAPI catalogue records this gateway as an access lead. A case reader or Bell event requires a service-specific result.
