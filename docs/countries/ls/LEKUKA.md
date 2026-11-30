# Lesotho · Connect a billing system to Lekuka TEST

Revenue Services Lesotho (RSL) publishes a device API, a separate buyer verification portal and a testing procedure for billing-system suppliers. The TEST gateway answered an anonymous public certificate request with HTTP 200. Its response contained an operation ID, a signing certificate and an expiry. The certificate parsed as X.509 with an RSA public key. An enrolled offline device is still needed to verify a private upload at the hosted gateway. [RSL documents](https://www.rsl.org.ls/lekuka/documents) · [TEST Swagger](https://lekukaapi.rsl.org.ls:8443/swagger/)

## Get TEST access

1. A billing-system developer, manufacturer or supplier requests access from RSL. Page 3 of the onboarding guide asks for the supplier's TIN, legal name and email, plus the device model, version and serial number. The guide provides the Lekuka support contact. RSL reviews the request and issues the device ID and activation code. Keep supplier details, activation codes and device keys outside Git. [RSL onboarding, pages 3–4](https://www.rsl.org.ls/lekuka/documents/975/download)
2. Select the testing host on port **8443**. The production gateway uses the same hostname on the default HTTPS port. The public operation below retrieves the authority's certificate chain. A response here confirms access to this public operation. Device enrollment and permission to file require the supplier's own credentials.

   ```sh
   curl --fail --silent --show-error https://lekukaapi.rsl.org.ls:8443/Public/v1/GetServerCertificate --output lekuka-test-certificates.json
   ```

   Use a private working directory. Before relying on a signature, select the appropriate certificate for the environment and signing time. [API specification §4.12 and §7](https://www.rsl.org.ls/lekuka/documents/970/download) · [Public TEST contract](https://lekukaapi.rsl.org.ls:8443/swagger/Public-v1/swagger.json)
3. Use your issued test identity to register the device and obtain its certificate. Further device calls use mutual TLS. RSL directs supplier acceptance testing with a newly provisioned device. Its published test plan allocates up to two hours for the UAT session. [Acceptance test plan, page 4](https://www.rsl.org.ls/lekuka/documents/974/preview)

## Follow an invoice or an offline upload

| What the operator wants to know | Operation | Evidence |
|---|---|---|
| Has Lekuka received an online invoice? | With an eligible fiscal period open, use `POST /Device/v2/{deviceID}/SubmitReceipt`. | The reply has the assigned receipt ID, server time, server signature and any validation errors. The authority can sign a receipt it has flagged. A retry of the same device, global receipt number and hash retains the receipt ID and signature, although the individual request operation ID changes. [Specification §4.8 and §13.2](https://www.rsl.org.ls/lekuka/documents/970/download) |
| Has an uploaded offline file finished processing? | After `POST /Device/v2/{deviceID}/SubmitFile`, retain its original operation ID. Use `GET /Device/v1/{deviceID}/SubmittedFileList` with that ID and its upload window. | A matched row returns the file processing state. A file can be waiting for a previous file, in progress, complete or failed. The response may also contain invoice-level validation information. File completion alone cannot establish the outcome of an individual invoice. [TEST v1 contract](https://lekukaapi.rsl.org.ls:8443/swagger/Device-v1/swagger.json) · [TEST v2 contract](https://lekukaapi.rsl.org.ls:8443/swagger/Device-v2/swagger.json) |
| Can the buyer verify a receipt? | Scan the original QR, or enter the invoice number, invoice date, device ID and verification code on the verification portal for the receipt's environment. | The buyer can compare the returned receipt with their copy. No verified receipt or individual notice was available for a hosted case check. [RSL buyer portal](https://invoice.rsl.org.ls/) |

### Verify an online receipt in Core

1. Retain the exact request sent for the invoice and the original JSON response from `SubmitReceipt`. Store them outside Git as `<stem>.request.json` and `<stem>.response.json` in the directory named by `GOVAPI_LS_RECEIPT_DIR`. Calculate a SHA-256 digest of each original file. Choose a stem containing letters, digits, hyphens or underscores.
2. Obtain the signer certificate response independently from RSL’s `GetServerCertificate` in the matching environment. For an older receipt, request the signer identified by the certificate thumbprint in its acknowledgement. Set `GOVAPI_LS_TEST_SIGNER_FILE` or `GOVAPI_LS_PROD_SIGNER_FILE` to that response file. Install `cryptography` in the Python environment running Core. [RSL document library](https://www.rsl.org.ls/lekuka/documents)
3. Configure the local alias in a JSON file outside both repositories. Copy the assigned numeric receipt ID from the retained response.

   ```json
   {"ls":{"my-receipt":"receipt|test|<stem>|<assigned-receipt-id>|<request-sha256>|<response-sha256>"}}
   ```

4. Run `python serve.py --plugin plugins/ls.json --status-config "<private-path>/cases.json" --port 8765`. Select **Lesotho**, **my-receipt** and **Check status**. The MCP tool is `get_provider_status(country="ls", alias="my-receipt")`. Core verifies the authority's signature over the submitted device signature, assigned receipt ID and RSL signing time. It checks the SHA-256 hash, signing certificate thumbprint, local trust source and certificate validity at signing time. `server_signed_local` is the Lesotho civil time printed in the signed data. The reader supports the specification's whole-second local representation. Validation warnings and buyer delivery are separate from the signed acknowledgement. [Specification §§4.8, 5.3 and 13.2](https://www.rsl.org.ls/lekuka/documents/970/download)
5. To observe one receipt for one organization, run the following in Bell. Set the environment to the same value as in the local alias.

   ```sh
   python bell.py --provider-events ls --reference my-receipt --organization my-office --environment test --core-port 8765 --db "<private-path>/receipt.sqlite" --output "<private-path>/receipt-feed.json"
   ```

   A repeated read keeps the first observation. Restart Core with the same configuration and `--bell-feed "<private-path>/receipt-feed.json"` to read it through `list_notifications(country="ls", reference="my-receipt")`. Bell timestamps the local observation in UTC. Core rechecks the signed original when loading the archive.

### Reproduce the authority's published hash calculation

The example on page 85 gives the Base64 device signature, assigned receipt ID, local signing time and expected SHA-256 hash. Copy these four values into `<stem>.example.json` using keys `receiptDeviceSignature`, `receiptID` (an integer), `serverDate` and `hash`. Remove typesetting line breaks inside the Base64 string. Calculate the SHA-256 digest of the saved file and configure `hash-example|<stem>|<file-sha256>` under a separate local alias. Core reproduces the printed hash and reports a calculation. The published example omits the authority signature needed for a receipt observation. [RSL specification, pp. 84–85](https://www.rsl.org.ls/lekuka/documents/970/download)

The original published hash matched in the local reader. A separate generated signer and response exercised signature validation, including failures for a changed device signature, wrong certificate or altered response. Use `specimen` and `GOVAPI_LS_SPECIMEN_SIGNER_FILE` for generated material. The next operator check requires an enrolled business and its own signed TEST receipt.

### Configure the read-only offline file inquiry

1. Use an existing upload from an RSL **TEST** device registered for offline operation. In the environment running Core set `GOVAPI_LS_DEVICE_CERT_FILE` and `GOVAPI_LS_DEVICE_KEY_FILE` to the device certificate chain and matching PEM key outside Git. Set `GOVAPI_LS_DEVICE_KEY_PASSWORD` locally for encrypted keys. Supply the device's registered model and version through `GOVAPI_LS_DEVICE_MODEL` and `GOVAPI_LS_DEVICE_VERSION`.
2. Take the operation ID from the original upload acknowledgement. Take the device ID, fiscal day and sequence from the outgoing file. Choose up to 100 calendar days covering that upload. In the JSON file passed to Core's `--status-config`, use the following local alias.

   ```json
   {"ls":{"my-upload":"file|test|<device-id>|<upload-operation-id>|<fiscal-day-no>|<file-sequence>|<from-yyyy-mm-dd>|<to-yyyy-mm-dd>"}}
   ```

3. Select **Lesotho → my-upload → Check status** or call the read-only MCP tool `get_provider_status(country="ls", alias="my-upload")`. Core requires exactly one row that matches the original upload operation, device, fiscal day and sequence. Its dates cover the selected local calendar days. It uses the model header and enum names from the deployed Swagger contract. The PDF uses different names for some fields and statuses. The signed client certificate, operator identifiers and invoice-level data stay out of the result. [Deployed file-status operation](https://lekukaapi.rsl.org.ls:8443/swagger/Device-v1/swagger.json)

A local HTTPS replay required and verified a client certificate. It exercised the four published file states, missing and duplicate rows, and mismatched file identifiers. The hosted check for an existing upload belongs to a registered supplier with its own test device. RSL's sample hash on page 85 can check canonicalization. Proof of a signed receipt requires the actual matching authority signature. [RSL specification](https://www.rsl.org.ls/lekuka/documents/970/download)

## Free resources and other implementations

RSL makes the specification, test cases, onboarding materials and TEST OpenAPI freely readable. Its documents describe enrollment. They do not establish free hardware, accreditation or production service for all users. Two independent public repositories contain Lekuka application source. Neither root contained a licence file, and neither repository reported an SPDX licence during the review. Their availability alone establishes no RSL accreditation or hosted access. [RSL resource directory](https://www.rsl.org.ls/lekuka/documents) · [teke85/Lekuka](https://github.com/teke85/Lekuka) · [IBD Lekuka e-invoicing](https://github.com/sydmosh/IBD-LEKUKA-e-Invoicing)

Marshal publishes its own fiscal API, invoice lookup and signed webhook contract. Its documentation says test keys use a practice gateway run by Marshal and those test documents are unbilled. A practice receipt or webhook is evidence from Marshal. Government TEST access follows the RSL procedure above. [Marshal developer guide](https://business.marshal.co.ls/developers/)
