# Cambodia · Check an issued school diploma

A graduate can use **Verify.gov.kh** to check a diploma carrying Cambodia's standard verification QR code. An organization checking a diploma can ask the holder to share it for that purpose. Cambodia's Ministry of Post and Telecommunications identifies school diplomas as an early use of the platform. Participating institutions issue the documents. The government verifier checks a document that has already been issued. [Ministry project description at UN DESA](https://publicadministration.desa.un.org/verifygovkh) · [Government developer catalogue](https://dev.gov.kh/showcase/site?slug=verify)

## Check the diploma

1. Start with the diploma supplied by the holder. Use the original PDF or the standard verification QR on the issued document. Keep the QR link private. Someone with that link may be able to open the document. [How verification works](https://verify.gov.kh/how-it-works)
2. Scan the QR with a phone camera and check the government verification page it opens. If you have the original PDF, open the official verification page and select or drop the PDF there. The public page exposes a PDF upload control. [Web verifier](https://verify.gov.kh/verify)
3. Compare the issuing institution, holder and credential details shown by the verifier with the diploma you received. Record the exact verification result and when you checked it. A failed scan or unavailable site leaves the outcome undetermined. The issuer can help resolve a mismatch. [Government description of the checks](https://dev.gov.kh/showcase/site?slug=verify)

## Access, cost and source code

To try Verify.gov.kh without a graduate’s diploma, use the [investment certificate published as a sample by CDC](CDC_QIP.md#try-the-issuers-public-sample). The national verifier displayed the issuer, a valid-document result and the sample certificate type for that specific document.

| Question | Evidence |
| --- | --- |
| Can a person try it for free? | The public QR route works in a browser. The Digital Government Committee's iOS app is listed as free. The published fee for issuing a particular diploma is a separate question. [Ministry project description](https://publicadministration.desa.un.org/verifygovkh) · [Official app listing](https://apps.apple.com/kh/app/verify-gov-kh/id6467384119) |
| Is there reusable verifier code? | Cambodia's developer catalogue names OpenCerts and OpenAttestation. The upstream OpenCerts verification library has public source under MIT and its repository is archived. Compatibility with a Cambodian issuer's current documents requires a specimen and its trust configuration. The reviewed sources did not identify a repository or licence for the deployed Cambodian service. [Developer catalogue](https://dev.gov.kh/showcase/site?slug=verify) · [Upstream verifier](https://github.com/OpenCerts/verify) · [MIT licence](https://github.com/OpenCerts/verify/blob/master/LICENSE) |
| Can a bot follow the original application? | The published workflow covers the authenticity of an issued document. Its documentation does not establish a third-party issuance or case-status API, a per-case notification channel, or a sandbox. Bakong KHQR concerns a payment and supplies different evidence. [Official verifier](https://verify.gov.kh/) · [Bakong integration guide](https://bakong.nbc.gov.kh/en/download/QR%20Payment%20Integration.pdf) |

**Evidence on 30 November 2026.** The government descriptions and the public PDF input were inspected. An individual diploma result has yet to be checked. For a reproducible GovAPI pilot, a participating issuer can supply an explicitly shareable synthetic certificate, its trust material or documented verification interface, and the expected result. A graduate or authorized verifier can separately check their own document and report the issuer type, verification channel and outcome. Keep the PDF, QR, holder details and any credential identifiers local.
