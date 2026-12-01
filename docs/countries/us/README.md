# United States · USCIS, FDA and Chicago 311

Core can retrieve the current status of one configured staging receipt from the USCIS Case Status Sandbox. The UI and MCP tool display the English status title under the operator's local reference. The status response contains no receipt number, descriptions or message content.

1. Create a developer app and select **Case Status API - Sandbox**. The developer portal issues the OAuth client credentials. [USCIS Sandbox setup](https://developer.uscis.gov/get-started/sandbox)
2. Set `GOVAPI_US_STATUS_CLIENT_ID` and `GOVAPI_US_STATUS_CLIENT_SECRET` in the local Core environment. Choose one of the published staging receipts and map it to a local alias in the file passed to `--status-config`. [Case Status API and staging receipts](https://developer.uscis.gov/api/case-status)
3. Load `plugins/us.json` and select the configured case. [Read authorized provider status in Core](../../../README.md#read-authorized-provider-status)

The adapter uses two fixed Sandbox endpoints. `POST /oauth/accesstoken` obtains the access token. `GET /case-status/{receiptNumber}` reads the case status. The status response has an empty event list because Core uses the current status title and leaves the provider's free-text history out of the result. An authenticated Sandbox run requires a developer app with the Case Status API enabled. [USCIS OAuth contract](https://developer.uscis.gov/article/how-get-access-tokens-client-credentials) · [OpenAPI specification](https://developer.uscis.gov/sites/default/files/apidoc_specs/swagger_3.yaml)

## Other federal filing services

A federal commenter can follow the difference between GSA’s submission acknowledgement and agency publication. An FECfile+ tester can compare a processed test committee registration with the email that carries its ID. [Regulations.gov comments and FECfile+ test filing](COMMENTS_AND_FECFILE.md)

## Chicago municipal service requests

Track an existing Chicago 311 request with Core, read a saved city row, or observe published status changes for one organization in Bell. [Chicago 311 guide](CHICAGO_311.md)

## FDA public decision records

Read one published 510(k) decision from an exact K-number. The dataset is refreshed monthly; it does not expose active case progress or letter delivery. [FDA 510(k) guide](FDA_510K.md)
