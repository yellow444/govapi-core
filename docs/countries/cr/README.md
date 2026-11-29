# Costa Rica · Comprobantes Electrónicos

The Ministry of Finance receives electronic fiscal documents and provides validation results by document key (`clave`). The API also supports a callback supplied by the sender. The Core adapter reads the validation state of an existing sandbox document issued by the configured taxpayer. [Hacienda API](https://www.hacienda.go.cr/docs/ComprobantesElectronicosAPI.html)

## Read one sandbox document

1. Use the authorized taxpayer's sandbox credentials to obtain a test access token from the Hacienda identity provider. Set `GOVAPI_CR_STATUS_TOKEN` in the Core process environment. Restart Core with a fresh token after it expires. [Integration and access, annex 3](https://www.hacienda.go.cr/docs/ANEXOS_Y_ESTRUCTURAS_V4.4.pdf)
2. Find the 50-digit `clave` on a synthetic fiscal document already sent in the sandbox. Map a neutral alias to the clave as a JSON string under `cr` in a status configuration outside the checkout. [Core setup](../../../README.md#read-authorized-provider-status)
3. Start Core with `--plugin plugins/cr.json --status-config <absolute-local-file>`. Choose **Costa Rica**, select the alias and click **Check status**. The adapter matches the response to the clave and returns the provider state: `recibido`, `procesando`, `aceptado`, `rechazado` or `error`. The signed XML response stays outside the result. [Response contract](https://www.hacienda.go.cr/docs/ComprobantesElectronicosAPI.html)

## Sandbox address and evidence

The v4.4 annex lists the older `recepcion-sandbox` URL on the shared API host. The public Hacienda CR client documents the dedicated sandbox host. On November 29, 2026, an unauthenticated read using an invalid placeholder on the dedicated host returned HTTP 401. The older sandbox address returned a gateway HTTP 403 for the same operation. Core pins the dedicated host and uses `GET /recepcion/v1/recepcion/{clave}`. [Official annex](https://www.hacienda.go.cr/docs/ANEXOS_Y_ESTRUCTURAS_V4.4.pdf) · [SDK environment notes](https://github.com/DojoCodingLabs/hacienda-cr/blob/main/docs/specs/v4.4-compliance.md)

Local synthetic responses exercised the Core status route. Confirmation of an authorized lookup requires a sandbox token and a corresponding issued document.

## Free software and public code

DojoCodingLabs publishes an MIT-licensed TypeScript SDK, CLI and MCP server for Costa Rican electronic invoicing. This is an existing open-source option for developers and bots integrating with Hacienda. [Hacienda CR project](https://github.com/DojoCodingLabs/hacienda-cr)
