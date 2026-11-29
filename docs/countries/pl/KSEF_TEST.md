# Poland · KSeF e-invoice TEST pilot

**Recorded November 29, 2026.** The ministry's public TEST OpenAPI confirms a route for submitting one e-invoice, reading its processing status and retrieving its XML receipt. This is a separate fiscal service from the e-Doręczenia dispatch task in the [Poland plugin](README.md).

## Access decision

The ministry permits self-signed certificates and recommends random synthetic taxpayer numbers (NIPs) in its public integration environment. Other integrators can authenticate in the same taxpayer context. Use fictional data throughout. The current evidence covers the public contract. Authenticated invoice submission, status and receipt retrieval remain open. [Ministry environment rules](https://github.com/CIRFMF/ksef-api/blob/main/srodowiska.md) · [Official certificate example](https://github.com/CIRFMF/ksef-api/blob/main/auth/testowe-certyfikaty-i-podpisy-xades.md)

## Documented operations

The TEST contract uses OpenAPI 3.0.4 at `https://api-test.ksef.mf.gov.pl/v2`. The references in the paths below are placeholders. [Official TEST contract](https://api-test.ksef.mf.gov.pl/docs/v2/openapi.json) · [Interactive session guide](https://github.com/CIRFMF/ksef-api/blob/main/sesja-interaktywna.md)

| Step | Operation relative to the TEST base | Evidence to keep locally |
|---|---|---|
| Open an online session | `POST /sessions/online` | Session reference |
| Submit one synthetic invoice | `POST /sessions/online/{referenceNumber}/invoices` | The HTTP 202 response identifies the invoice within the session |
| Read invoice status | `GET /sessions/{referenceNumber}/invoices/{invoiceReferenceNumber}` | Match the returned reference and invoice hash to the submission, then read the processing status |
| Retrieve the UPO receipt | `GET /sessions/{referenceNumber}/invoices/{invoiceReferenceNumber}/upo` | The HTTP 200 response contains the official XML receipt for the invoice |

The ministry also publishes a C# client with an interactive-session example. Its latest published release at review time was 2.10.0. [C# client release](https://github.com/CIRFMF/ksef-client-csharp/releases/tag/2.10.0)

## Next step

The next pilot can use the ministry's shared TEST procedure with a fresh synthetic NIP and fictional invoice details. Query only the session and invoice references returned for that run. Keep the signing material, identifiers and receipts in local operator storage. Organizations that need a dedicated test context can ask the operator about their options. [Integrator support](https://ksef.podatki.gov.pl/ksef-na-okres-obligatoryjny/wsparcie-dla-integratorow/)
