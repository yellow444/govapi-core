# Read an FA(3) from its buyer account in KSeF TEST

Core checks whether KSeF supplies the exact invoice that a test seller submitted to a test buyer. Bell timestamps the first successful check for one organization. The seller can separately check the [issuer’s UPO](KSEF_TEST.md).

This buyer lookup uses `get_provider_status(country="pl", alias="my-buyer")` with the buyer alias configured below. The separate `get_application_status(country="pl", reference=...)` tool reads the issuer’s Core KSeF TEST operation; its local operation reference does not select the buyer invoice.

## Prepare one controlled invoice

1. Use Poland’s public integration environment. Choose two fresh fictional NIPs and separate test certificates that you control. The Ministry accepts self-signed certificates in TEST and recommends randomly selected test subjects. This is a shared test system. Keep both credential sets private and use fictional invoices. The official MIT-licensed C# SDK includes a buyer metadata example. [Environment rules](https://github.com/CIRFMF/ksef-api/blob/main/srodowiska.md) · [Test certificates](https://github.com/CIRFMF/ksef-api/blob/main/auth/testowe-certyfikaty-i-podpisy-xades.md) · [Buyer example](https://github.com/CIRFMF/ksef-client-csharp/blob/dcea0984ac71f6971a6a583f39116d64c8cdff7c/KSeF.Client.Tests.Core/E2E/Invoice/InvoiceE2ETests.cs#L195-L307) · [SDK license](https://github.com/CIRFMF/ksef-client-csharp/blob/dcea0984ac71f6971a6a583f39116d64c8cdff7c/LICENCE.txt)
2. Select one ordinary FA(3) issued in TEST between those parties. For a new controlled case the seller saves the exact UTF-8 bytes before encryption, the two NIPs, the session and the individual submission reference. Record the attempt before sending once. After closing the session, locate the same invoice by its hash and processing result, then retain its KSeF number. If the send response is lost, reconcile against the existing session. The earlier issuer-only GovAPI pilot retains its UPO and requires a separately prepared buyer case for this walkthrough. [Online session procedure](https://github.com/CIRFMF/ksef-api/blob/main/sesja-interaktywna.md)
3. Authenticate in the buyer’s TEST NIP context with permission to read the invoice (`InvoiceRead`). Keep the following files in an operator-only directory outside the checkout. Keep the signing key with the authentication client. Refresh the access token using that client when necessary. [Official TEST OpenAPI](https://api-test.ksef.mf.gov.pl/docs/v2/openapi.json)

| Private file | Contents |
|---|---|
| `original.xml` | The exact submitted UTF-8 FA(3), up to 2 MiB |
| `original.sha256` | Base64-encoded SHA-256 of the bytes, recorded at submission |
| `seller-nip.txt`, `buyer-nip.txt` | The two different synthetic NIPs |
| `buyer.token` | Current KSeF TEST access token for the buyer’s NIP context |

## Check the buyer and connect Bell

1. Create a private JSON configuration outside both repositories. Replace the placeholder below with the KSeF number for the individual invoice. Choose one neutral alias. The existing issuer workflow uses the `local-` prefix.

   ```json
   {"pl":{"my-buyer":"buyer:<KSeF number>"}}
   ```

2. Set `GOVAPI_PL_BUYER_DIR` to the operator directory. Start Core, select **Poland**, choose **my-buyer** and click **Check status**. A local bot can call `get_provider_status(country="pl", alias="my-buyer")`.

   ```console
   python serve.py --plugin plugins/pl.json --status-config /private/cases.json
   ```

3. Core queries `POST /v2/invoices/query/metadata` with `Subject2`, the exact KSeF number and a short invoicing date window. This POST reads metadata. Core requires one complete result and checks the seller, buyer, invoice number, issue date, form and digest. It then downloads `GET /v2/invoices/ksef/{ksefNumber}`. The XML must match the original bytes, including whitespace and encoding. Both requests use the fixed Ministry TEST host. [Official TEST OpenAPI](https://api-test.ksef.mf.gov.pl/docs/v2/openapi.json)
4. Use a separate Bell database and export for the buyer. Repeat the command to verify deduplication. Restart Core with the same configuration and add `--bell-feed /private/buyer-feed.json`. The Notifications panel and `list_notifications(country="pl", reference="my-buyer")` show the first observation. Archive reading checks the private source and mapping offline.

   ```console
   python bell.py --provider-events pl --reference my-buyer --organization office --environment test --db /private/buyer.sqlite --output /private/buyer-feed.json
   ```

## Evidence and meaning

On November 30, 2026, the pilot sent a single synthetic FA(3) between two freshly generated TEST parties. The closed seller session listed one processed invoice with status 200. A separately authenticated buyer retrieved one matching metadata record and downloaded XML identical to the submitted bytes. The Core interface verified this same invoice. Bell added one observation on the first poll and zero on the second. After restarting Core, an installed MCP client read the buyer status and the single archived observation.

KSeF supplies its own invoicing, acquisition and permanent-storage times. Bell’s `observed_at` records when the local buyer check first succeeded. A person opening the invoice, payment and a pushed delivery notice each require separate evidence.
