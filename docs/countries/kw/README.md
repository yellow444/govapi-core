# Kuwait · Find an agency operation behind the CAIT gateway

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
