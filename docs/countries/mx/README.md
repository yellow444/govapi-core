# Mexico · SAT electronic invoice verification

The holder of a CFDI 3.3 or 4.0 invoice can check its fiscal status with SAT's regular verification service. It accepts the QR expression from the printed invoice. Core performs one read for an existing invoice. [SAT contract](https://www.sat.gob.mx/minisitio/Factura/documentos/cancelacion/consulta_cfdi.pdf) · [Verification portal](https://verificacfdi.facturaelectronica.sat.gob.mx/)

1. Obtain an invoice you are authorized to check. Copy its complete SAT verification URL, including the issuer, recipient, total and seal suffix. Keep it in protected local storage.
2. Map a neutral alias in the external Core configuration, for example `{"mx":{"pilot-invoice":"<complete verification URL from the invoice>"}}`. Start Core with `python serve.py --plugin plugins/mx.json --status-config "<external file>"`.
3. Select **Mexico**, choose the alias and click **Check status**. A bot can use `get_provider_status(country="mx", alias="pilot-invoice")`. Only the normalized fiscal state is returned. “Not found” means SAT could not find a record for the expression supplied.

The SOAP operation is read-only and accepts one QR expression per call. Core accepts either the complete CFDI 3.3/4.0 QR URL or its query-only form and normalizes the latter to SAT's verification URL; it does not accept arbitrary invoice XML or credentials. A real invoice held by a participating operator is required to confirm a positive provider result. The local [Vigente response fixture](fixtures/consulta-vigente.xml) is synthetic and is not a production result.

SAT also provides a free browser verifier. The independent PhpCfdi implementation supports QR expressions and is available under MIT. [PhpCfdi](https://github.com/phpcfdi/sat-estado-cfdi) · [MIT license](https://github.com/phpcfdi/sat-estado-cfdi/blob/main/LICENSE) · [SAT validation services](https://www.sat.gob.mx/consultas/20585/conoce-los-servicios-especializados-de-validacion)

| Service metadata | Value | Evidence |
|---|---|---|
| Regular SOAP endpoint | `https://consultaqr.facturaelectronica.sat.gob.mx/ConsultaCFDIService.svc` | [SAT contract](https://www.sat.gob.mx/minisitio/Factura/documentos/cancelacion/consulta_cfdi.pdf) |
| Verification on November 29, 2026 | The adapter passed a synthetic status fixture. The provider hostname did not resolve from the test machine. | The first live read needs working DNS and an operator-held invoice. |
