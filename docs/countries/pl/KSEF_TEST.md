# Poland · KSeF e-invoice TEST pilot

**Recorded November 29, 2026.** The ministry's public TEST OpenAPI confirms a route for submitting one e-invoice, reading its processing status and retrieving its XML receipt. This is a separate fiscal service from the e-Doręczenia dispatch task in the [Poland plugin](README.md).

## Access decision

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

## Next step

The next integration step is a human-initiated FA(3) TEST submission from Core and a read-only view of that invoice's processing result and receipt. Use a fresh synthetic NIP and retain only the references returned for that run in local operator storage. [Integrator support](https://ksef.podatki.gov.pl/ksef-na-okres-obligatoryjny/wsparcie-dla-integratorow/)
