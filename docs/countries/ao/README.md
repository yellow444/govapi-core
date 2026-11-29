# Angola · AGT filing-batch validation in homologation

AGT's `obterEstado` operation reads the processing result for a batch previously sent by an issuer's invoicing software. It takes the original `requestID` from `registarFactura`. The HTTP POST performs a lookup. AGT authenticates the software producer and checks both the software signature and the issuer's signature for this particular lookup. [Official operation and response fields](https://quiosqueagt.minfin.gov.ao/doc-agt/doc-agt/2/servicos/servicos_obter_estado.html) · [AGT producer authentication](https://portaldoparceiro.minfin.gov.ao/doc-agt/doc-agt/2/api.html)

1. Ask the operator for an existing synthetic homologation batch, the producer's homologation Basic Auth credentials, the certified producer's software JWS and the issuer's signed lookup JWS. Set `GOVAPI_AO_STATUS_USERNAME` and `GOVAPI_AO_STATUS_PASSWORD` in Core's process environment. Both signatures use compact RS256 JWS. The software signs `productId`, `productVersion` and `softwareValidationNumber`. The issuer signs `taxRegistrationNumber` and the original `requestID`. The private keys stay with their respective signers. [Lookup signature](https://quiosqueagt.minfin.gov.ao/doc-agt/doc-agt/2/servicos/servicos_obter_estado.html) · [Software signature and fields](https://quiosqueagt.minfin.gov.ao/doc-agt/doc-agt/2/servicos/servicos_solicitar_registo.html)
2. Set `GOVAPI_AO_STATUS_PROFILE` to a local JSON file outside Git with the following structure. Replace placeholders locally. Add one issuer signature for each batch you want to read for the same taxpayer.

   ```json
   {
     "taxRegistrationNumber": "<homologation taxpayer>",
     "softwareSignature": "<producer's software JWS>",
     "lookupSignatures": ["<issuer's signed lookup JWS>"]
   }
   ```

3. In the separate local status configuration, add `{"ao":{"pilot-batch":"<original requestID>"}}`. Start `python serve.py --plugin plugins/ao.json --status-config <private-file>`. Select **Angola**, choose the alias and click **Check status**. A bot can call `get_provider_status` with country `ao` and alias `pilot-batch`.
4. Core sends the signed lookup to `https://sifphml.minfin.gov.ao/sigt/fe/v1/obterEstado`. A fresh query UUID and timestamp identify the lookup. The returned `requestID` must match the original batch, and a returned `taxRegistrationNumber` must match the issuer. Core reads the top-level `resultCode`, then discards all invoice identifiers, per-invoice results and error descriptions.

| AGT result | What Core reports |
| --- | --- |
| 0 | Completed with no invalid invoices |
| 1 | Completed with valid and invalid invoices |
| 2 | Completed with no valid invoices |
| 8 | Processing |
| 9 | Processing canceled |
| 7 | AGT deferred the lookup as premature or repetitive. Core reports the status as unavailable. Retry later. |

AGT's field table requires the issuer signature and describes `resultCode` as an integer. Its example omits that signature and quotes the result code. Core supplies both signatures and recognizes integer and string representations. An HTTP error gives no correlated batch result. [AGT field table and examples](https://quiosqueagt.minfin.gov.ao/doc-agt/doc-agt/2/servicos/servicos_obter_estado.html)

AFE-Core publishes MIT-licensed AGT middleware. A separate public Node.js SDK also implements status queries. These projects give integrators existing code to compare. Homologation access still requires AGT-issued credentials and the appropriate signed material. [AFE-Core](https://github.com/aguinaldomavenda0/AFE-core) · [AGT FE SDK](https://github.com/anvimaa/agt-fe-sdk)

Verification used synthetic, locally signed JWS and HTTP response fixtures. An AGT-issued homologation credential set and an existing issuer-authorized batch are needed for provider verification.
