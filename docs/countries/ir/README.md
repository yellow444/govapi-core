# Iran · Electronic invoice processing in the Taxpayer System

To look up a reaction, cancellation or system approval by the invoice's tax ID, follow the [invoice lifecycle walkthrough](INVOICE_LIFECYCLE.md). It covers both rows in the ministry's published example and the separate Article 6 field.

An enrolled issuer with its own signing certificate can also configure a [read-only production lookup](LIVE_INQUIRY.md). The certificate challenge and invoice inquiry have passed a local contract replay. A hosted check with an authorized issuer is still pending.

An enrolled issuer or its authorized intermediary can look up an electronic invoice sent to the Iranian National Tax Administration. The authority’s technical specification **RC_TICS.IS_v1.4** describes API v2. Core reads a retained inquiry, optionally matches its original submission acknowledgement and reports the processing outcome. Bell records when one organization first saw that result. [Authority specification](https://www.intamedia.ir/Portals/0/news/Terminals/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84%20%D9%81%D9%86%DB%8C%20%D8%A7%D8%AA%D8%B5%D8%A7%D9%84%20%D8%A8%D9%87%20%D8%B3%D8%A7%D9%85%D8%A7%D9%86%D9%87%20%D9%85%D9%88%D8%AF%DB%8C%D8%A7%D9%86_2.pdf?ver=yHtC9Lnqny-NoKyYZqUd8w%3D%3D) · [Public copy and examples](https://github.com/BaseMax/moadian-api-example) · [Taxpayer service](https://tp.tax.gov.ir/)

## Follow one invoice

The production specification places these operations under `https://tp.tax.gov.ir/requestsmanager/api/v2/`. The method and endpoint depend on what the issuer needs to establish.

| Question | Operation | Evidence and caller |
|---|---|---|
| How does the issuer authenticate? | `GET /nonce`, then authenticated requests with a bearer JWT | The authorized sender obtains a nonce, signs a JWS containing the nonce and sender’s `clientId`, and presents the resulting token. The signing header describes the RS256 signature, certificate chain and signing time. Use the certificate and matching private key enrolled for that sender. [Specification, PDF pages 9–18](https://github.com/BaseMax/moadian-api-example) |
| Did the initial submission receive a reference? | `POST /invoice` | The sender transmits the signed, encrypted invoice packet. The batch reply associates each request UID with an assigned reference number. This response can precede a later processing rejection. [Pages 19–34](https://github.com/BaseMax/moadian-api-example) |
| What was the processor’s result? | `GET /inquiry-by-reference-id` or `GET /inquiry-by-uid` | The former takes `referenceIds`; the latter takes `uidList` and `fiscalId`. The specification also documents date-window parameters. Retain the exact reply array and select the row matching the fiscal memory, UID and assigned reference. A separate `GET /inquiry` supports date-range browsing. [Pages 34–42](https://github.com/BaseMax/moadian-api-example) |
| Did the buyer act on the invoice? | `GET /inquiry-invoice-status` | A separate lookup by `taxIds` describes invoice lifecycle states, including buyer approval or rejection. Core’s processing reader does not report a buyer reaction, payment, notification delivery or invoice issuance time. [Pages 44–45](https://github.com/BaseMax/moadian-api-example) |

## Read a saved inquiry

1. Choose one original response you are authorized to use. For a public walkthrough, the specification gives a batch acknowledgement on page 34 and a by-reference inquiry on pages 36–37. Save the original JSON under one file stem, for example `inquiry.json` and the optional `inquiry.ack.json`, in a private folder outside any Git checkout. Preserve the strings, nested fields and complete signature. The by-UID example on pages 38–39 is a separate response.
2. Set `GOVAPI_IR_INQUIRY_DIR` to that folder in the environment running Core. For a successful processor result install `cryptography` and set `GOVAPI_IR_SIGNING_KEY_FILE` to the trusted authority **public** RSA key in PEM form. The specification documents the server-information response and its key purposes. Use an independently established authority key for the relevant environment. The public key on PDF page 18 is the key used to check the published example signatures. This retained reader needs no taxpayer signing key. [Technical source](https://github.com/BaseMax/moadian-api-example)
3. Configure the local alias in the file supplied to `--status-config`, using the format below. Substitute the original values and the lowercase SHA-256 of each complete local file. `specimen` is for the published examples. For an authorized response use `test` or `prod` according to its origin. These environment labels are supplied by the operator. Omit the final field, including its separator, when there is no batch acknowledgement.

   ```json
   {"ir":{"my-invoice":"specimen|inquiry|<fiscal-memory-id>|<request-uuid>|<assigned-reference-uuid>|<inquiry-sha256>|<ack-sha256>"}}
   ```

4. Run `python serve.py --plugin plugins/ir.json --status-config /private/cases.json --port 8765`. Open the local interface, select **Iran** and **my-invoice**, then check the status. The failed by-reference example yields **Tax administration rejected the invoice during processing**. The optional acknowledgement, when present and matched, appears separately. The published successful row has a signed reference that differs from its outer reference. Core rejects that row even though its RS256 signature is mathematically valid. A separate synthetic invoice with consistent signed claims exercised the positive path.
5. From the Bell checkout, run the command below twice. It records the UTC time when this organization first observed the result and deduplicates repeat observations. Use a separate database and feed for another invoice. Restart Core with the same mapping and add `--bell-feed /private/ir-feed.json`. A connected read-only MCP client can then call `get_provider_status` with country `ir` and the local alias, and `list_notifications` with the same country and reference. [MCP setup](../../../MCP.md)

   ```sh
   python bell.py --provider-events ir --reference my-invoice --organization office --environment specimen --core-port 8765 --db /private/ir.sqlite --output /private/ir-feed.json
   ```

The independently matched failed records are examples printed in the authority’s document. One by-reference example could also be matched to the batch submission acknowledgement. An official signed positive outcome bound to that same invoice, access to a current government test account and a provider-delivered notice remain open. Keep original identifiers, error text, keys, signed tokens and receipts on the operator’s machine.

## Free implementations and the next live check

The public Java project implements v2 API clients and invoice-inquiry DTOs under Apache-2.0. The independent PHP client is MIT-licensed and cites an earlier technical protocol. Its sandbox option does not establish compatibility with v2. The MIT-licensed example repository links the issuer’s original specification and hosts the copy used for this walkthrough. These licences describe the respective project code. They grant no taxpayer credentials or authorization for the hosted service. [Java client and licence](https://github.com/Msameim181/iranian-taxpayer-system-java-microservice) · [PHP client and licence](https://github.com/masooumi/php-modyan-client) · [Specification and example repository](https://github.com/BaseMax/moadian-api-example)

The sandbox membership portal is a lead for an enrolled operator. This check could not reach the authority and sandbox hosts, so the exact current TEST endpoint and admission conditions still need confirmation. To exercise a live read, an enrolled issuer or authorized delegate should use one existing permitted invoice, its fiscal-memory mapping, a confirmed environment, and their operator-held certificate or already authorized short-lived bearer. Check only the selected invoice, retain the original response and verify the authority signing key independently. The operator can separately match any buyer reaction and any delivered notice to its recipient. [Sandbox access lead](https://sandboxrc.tax.gov.ir/) · [Deferred operator checks](../../project/HUMAN_TEST_QUEUE.md)
