# Poland · KSeF e-invoice TEST pilot

**Recorded November 29, 2026.** The ministry's public TEST OpenAPI confirms a route for submitting one e-invoice, reading its processing status and retrieving its XML receipt. This is a separate fiscal service from the e-Doręczenia dispatch task in the [Poland plugin](README.md).

## Access decision

For the separate buyer lookup with both controlled TEST identities, see [Read an FA(3) from its buyer account](KSEF_BUYER.md).

The ministry permits self-signed certificates and recommends random synthetic taxpayer numbers (NIPs) in its public integration environment. Other integrators can authenticate in the same taxpayer context. Use fictional data throughout. The public contract and one authenticated synthetic FA(2)/FA(3) run are recorded below; this is not production or DEMO evidence. [Ministry environment rules](https://github.com/CIRFMF/ksef-api/blob/main/srodowiska.md) · [Official certificate example](https://github.com/CIRFMF/ksef-api/blob/main/auth/testowe-certyfikaty-i-podpisy-xades.md)

## Documented operations

The TEST contract uses OpenAPI 3.0.4 at `https://api-test.ksef.mf.gov.pl/v2`. The references in the paths below are placeholders. [Official TEST contract](https://api-test.ksef.mf.gov.pl/docs/v2/openapi.json) · [Interactive session guide](https://github.com/CIRFMF/ksef-api/blob/main/sesja-interaktywna.md)

| Step | Operation relative to the TEST base | Evidence to keep locally |
|---|---|---|
| Open an online session | `POST /sessions/online` | Session reference |
| Submit one synthetic invoice | `POST /sessions/online/{referenceNumber}/invoices` | The HTTP 202 response identifies the invoice within the session |
| Read invoice status | `GET /sessions/{referenceNumber}/invoices/{invoiceReferenceNumber}` | Match the returned reference and invoice hash to the submission, then read the processing status |
| Retrieve the UPO receipt | `GET /sessions/{referenceNumber}/invoices/{invoiceReferenceNumber}/upo` | The HTTP 200 response contains the official XML receipt for the invoice |

The ministry also publishes a C# client with an interactive-session example. Its latest published release at review time was 2.10.0. [C# client release](https://github.com/CIRFMF/ksef-client-csharp/releases/tag/2.10.0)

## Recorded synthetic happy path

**Run date:** 2026-11-29. **Runner:** official CIRFMF `ksef-client-csharp` repository at commit `dcea0984ac71f6971a6a583f39116d64c8cdff7c`, `KSeF.Client.Tests.Core` on .NET 10. **Host:** TEST only, `https://api-test.ksef.mf.gov.pl/v2`.

The official `OnlineSessionE2ETests.OnlineSessionAsync_FullIntegrationFlow_AllStepsSucceed` was run with its own fresh random synthetic NIP and fictional invoice values. Both documented forms passed:

| Form | Result |
|---|---|
| FA(2) | Passed: XAdES authentication, online session, one encrypted synthetic invoice, post-send status, session close, invoice listing, post-close status and UPO XML retrieval/parsing. |
| FA(3) | Passed: the same complete sequence. |

The test read the session status before and after closing it (codes 100 and 200), checked that the session contained exactly one invoice, and matched that invoice's KSeF number to its UPO. It downloaded the receipt using the URL in the invoice metadata. The separate single-invoice status and UPO endpoints above are documented alternatives. The public evidence omits taxpayer numbers, references, signing material and raw receipts. [Exact SDK test](https://github.com/CIRFMF/ksef-client-csharp/blob/dcea0984ac71f6971a6a583f39116d64c8cdff7c/KSeF.Client.Tests.Core/E2E/OnlineSession/OnlineSessionE2ETests.cs)

## Core pilot evidence

On November 29, the released Core HTTP workflow sent a synthetic FA(3) to ministry TEST. The operation reached invoice status 200 and fetched its UPO via the SDK using the session and individual invoice references. The receipt matched the invoice hash, session and KSeF number. Replaying the same local attempt returned the original result. Two Bell imports produced one notification. A separately installed MCP package read both `acknowledged` and `upo-matched` for the same local alias over stdio.

The isolated `adapters/ksef-test` runner completed one additional deliberate FA(3) operation against the same TEST host on 2026-11-29. Its redacted local summary records authentication, submission, post-send status, session close, invoice listing, UPO retrieval, and `correlation_verified=true`: the UPO document hash matched the exact source invoice bytes, its session reference matched the opened session, and its KSeF number matched the listed invoice. The raw UPO and all provider identifiers remain in a protected operator directory outside Git; no identifier is reproduced here. The Core UI route is enabled only by an explicit external state-directory option and exposes read-only redacted status to Bell/MCP; sending is not an MCP operation.

## Operator boundary

### Run the pilot

1. Install Git, PowerShell, Python 3.11+ and the .NET 10 SDK. The first send downloads the pinned ministry SDK and restores its NuGet dependencies. From the Core checkout, choose a local state directory outside both public repositories.

   ```powershell
   $state = Join-Path $env:LOCALAPPDATA 'GovAPI/KSeF'
   python serve.py --plugin plugins/pl.json --ksef-test-state $state
   ```

2. Open <http://127.0.0.1:8765>, select **Poland** and confirm one synthetic FA(3). Wait for `acknowledged` and copy the displayed local alias. It identifies the local operation. The runner creates a fresh synthetic identity. On an uncertain outcome, consult `operator.log` and the receipt files in the external operation directory before starting a new attempt. Restarting Core preserves the existing attempt.
3. From the Bell checkout, archive the match for one organization. Enter the alias displayed in Core when prompted. Repeating the archive command with the same alias is safe.

   ```powershell
   $state = Join-Path $env:LOCALAPPDATA 'GovAPI/KSeF'
   $alias = Read-Host 'Local operation alias from Core'
   python bell.py --ksef-receipt --organization pilot --environment test --reference $alias --db "$state/pl.sqlite" --output "$state/pl-feed.json"
   ```

4. Restart Core with the original arguments and add `--bell-feed "$state/pl-feed.json"`. Select **Poland** and view **Notifications**. The timestamp for **Invoice receipt matched** is the time GovAPI finished matching the UPO. The [local MCP bridge](../../../MCP.md) exposes the same results through `get_application_status(country="pl", reference="<local-alias>")` and `list_notifications(country="pl", reference="<local-alias>")`.

Core enables the pilot only with an explicitly supplied operator state directory outside the checkout and a loaded Poland manifest. The button is human-confirmed and one-shot; read-only status is redacted. Use a fresh synthetic NIP and retain provider references and raw UPO only in protected local storage. [Integrator support](https://ksef.podatki.gov.pl/ksef-na-okres-obligatoryjny/wsparcie-dla-integratorow/)
