# Russia · EPGU

Sources reviewed November 29, 2026. Core includes a local demo and an optional read-only connection to the public EPGU gateway. An operator can use it to check one existing application created by their registered information system in Gosuslugi TEST. [EPGU API specification v1.15](https://gu-st.ru/content/partners/api_for_gu/Specifikaciya_API_EPGU_v1_15.docx)

| Interface | Purpose | Access |
|---|---|---|
| EPGU / GUSMEV | Submit and track requests supported by a specific service contract | Requires a registered information system and authorization for that service. [Partner catalog](https://partners.gosuslugi.ru/catalog/api_for_gu) |
| ESIA | System identity and authorization | Use the organization and system registered for the target environment. The public EPGU connection guide describes the sequence. [Connection guide](https://github.com/yellow444/epgu/blob/main/project/epgu/PUBLIC_RELEASE_2026-11-07.md) |
| Government mailbox and portal notifications | Separate sources of communication and alerts | Verify the recipient role and permitted source separately. A notification should not be used to infer case status. [EPGU](https://github.com/yellow444/epgu) · [EPGU Bell readiness](https://github.com/yellow444/epgu-bell/blob/v0.2.0-rc.4/docs/READINESS.md) |

## 1. Run the local demo

Follow the [Core quick start](../../../README.md#quick-start). To start only this plugin, run from the Core directory:

```powershell
python .\serve.py --plugin .\plugins\ru.json
```

Select **Russia**. Enter `ORG-DEMO` as the organization and `demo-001` as the service code, then select **Get receipt**. Expect a receipt beginning with `DEMO-`. The [Bell quick start](https://github.com/yellow444/govapi-bell#quick-start) can add a two-message synthetic feed to this view. A separate [FSSP mock cycle](https://github.com/yellow444/epgu/blob/main/project/epgu/FSSP_MOCK_CYCLE.md) in the upstream EPGU project exercises more of the request lifecycle on local data.

## 2. Confirm who can use TEST

1. **Choose one service.** Record its catalog entry, service code, current version of the base API specification, and service-specific schema. The official v1.15 document is a reference for the base protocol. Recheck the catalog for superseding contracts before implementing. [Partner catalog](https://partners.gosuslugi.ru/catalog/api_for_gu) · [EPGU v1.15](https://gu-st.ru/content/partners/api_for_gu/Specifikaciya_API_EPGU_v1_15.docx)
2. **Confirm your tenant and system.** Identify the organization and its registered information system in TEST ESIA. Confirm the relevant authority and service permission with the operator. Keep TEST and PROD certificates, settings, and approval records separate. The local connection card tracks reported steps. It does not verify an account or grant access. [Public connection walkthrough](https://github.com/yellow444/epgu/blob/main/project/epgu/PUBLIC_RELEASE_2026-11-07.md)
3. **Check permissions before sending.** Obtain written confirmation of the role, allowed operation, test credentials, sample data rules, and any callback or signature requirements. If authentication works but the service returns `403` or `access_denied_system`, record the service and environment and ask the operator to confirm the grant. A successful token or read does not establish submission permission.

## 3. Read an existing FSSP TEST application

1. Choose the inquiry about the existence of enforcement proceedings, FSSP service `60010153`. Obtain an existing synthetic application number from the operator of the registered TEST information system that created it. Record its service code alongside its local receipt. The status operation identifies an application by number and does not return its service code. [Official service appendix v8](https://gu-st.ru/content/partners/api_for_gu/Specifikaciya_API_EPGU_Prilozhenie_60010153_Nalichie_IP_v8.docx)
2. Confirm the organization and system's TEST grant for the service with the operator. The base specification identifies the EPGU `http://lk.gosuslugi.ru/api-order` scope and separate organization scopes for employee access. Check the applicable access-token flow and the organization's grant before connecting. [Connection rules](https://gu-st.ru/content/partners/api_for_gu/Reglament_podklyucheniya_k_API_Gosuslug._Versiya_1.4_ot_09.11.2022_g..pdf) · [Base specification](https://gu-st.ru/content/partners/api_for_gu/Specifikaciya_API_EPGU_v1_15.docx)
3. Run the public EPGU FastAPI backend on a dedicated IPv4 loopback port for this organization in TEST. Configure its approved GOST TLS transport for the direct EPGU TEST host. The base specification calls for the `TLS_CIPHER_2012` suite (`0xff85`) and a certified cryptographic protection class appropriate to the data. Keep ESIA authentication and the active upstream token in the gateway. The gateway's authenticated `GET /version` reports its ESIA and EPGU hosts. [Public gateway](https://github.com/yellow444/epgu/tree/64b1539b86f3aec9ae7f797506e18a26d5f799cf/project/api-gosuslugi-backend) · [Base specification](https://gu-st.ru/content/partners/api_for_gu/Specifikaciya_API_EPGU_v1_15.docx)
4. Sign in to your dedicated local gateway using its supported account login. Set `GOVAPI_RU_GATEWAY_PORT` to the backend's direct port and `GOVAPI_RU_GATEWAY_SESSION` to its current local `epgu_session` value in the Core process environment. Supply a fresh local session when it expires. Store an alias-to-order-number mapping such as `{"ru":{"sample-application":"<your-existing-TEST-order-number>"}}` in a JSON file outside both repositories. Keep credentials, real reference values and raw responses off Git. [Public gateway login](https://github.com/yellow444/epgu/blob/64b1539b86f3aec9ae7f797506e18a26d5f799cf/project/api-gosuslugi-backend/auth_api.py)
5. Start Core with `python serve.py --plugin plugins/ru.json --status-config <absolute-local-file>`. Select **Russia**, select the alias and choose **Check status**. A bot can read the same alias through the local MCP. Core checks the two TEST hosts, then asks the local gateway for page zero with one number and one result. It displays the numeric `statusId` only when EPGU reports exactly one matching `FOUND` record. For example, the v1.15 example shows code `15` for an application requiring correction. The result describes the application's progress. A debt determination or issued document requires the service's separate result. [Public gateway status method](https://github.com/yellow444/epgu/blob/64b1539b86f3aec9ae7f797506e18a26d5f799cf/project/api-gosuslugi-backend/app.py) · [Status contract, tables 19–21](https://gu-st.ru/content/partners/api_for_gu/Specifikaciya_API_EPGU_v1_15.docx)

The Core route was exercised with a synthetic local HTTP gateway. The provider-side acceptance step remains one authorized TEST lookup against the originating system's synthetic receipt. A gateway login, service listing, or local fixture cannot establish that grant.

## 4. Accept one service end to end

1. Prepare the service's approved synthetic request. Validate the schema and any required package or signature locally.
2. Submit once through the authorized TEST interface. Record the returned transaction or application ID according to the service contract.
3. Query a documented structured status or receive the authorized callback. Match it to the same application ID. Record the status and the source of the response separately from any mailbox message.
4. Retain a redacted receipt, status or error code, specification version, and evidence that the environment was TEST. Stop if the service response has no documented correlation key, the role is denied, or the result is observable only in the consumer portal.

For a full pilot, confirm the FSSP grant and obtain one approved synthetic application. The optional Core connection handles the status read. Submission and result retrieval remain operator steps in the upstream system.

## Source code availability

The public [EPGU project](https://github.com/yellow444/epgu) publishes a Python SDK and interface source. [go-api-epgu](https://github.com/ofstudio/go-api-epgu) is a separate public client. [EPGU Bell Free](https://github.com/yellow444/epgu-bell) is distributed free of charge. Its application source is closed.
