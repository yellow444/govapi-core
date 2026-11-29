# Colombia · Read one DIAN ApplicationResponse

DIAN describes `ApplicationResponse` as the signed notification of invoice validation and requires the response to carry the referenced invoice's CUFE. Its technical annex defines response code `02` as “Documento validado por la DIAN” and `04` as “Documento Rechazado por la DIAN”. [DIAN model](https://factura-electronica.dian.gov.co/modelo-operacion-19.html) · [DIAN technical annex](https://www.dian.gov.co/impuestos/factura-electronica/Documents/Anexo-Tecnico-Factura-Electronica-de-Venta-vr-1-9.pdf)

`adapters/colombia_dian.py` is a local, read-only importer. Save the signed `ApplicationResponse` received through an authorized DIAN/provider channel outside Git as `<96-character-CUFE>.xml`; Core requires the exact UBL root and exactly one `cac:DocumentResponse`, `cac:Response/cbc:ResponseCode`, and `cac:DocumentReference/cbc:UUID`, then exposes only the two documented validation labels. It rejects DTD/entity declarations, oversized files and checkout-contained directories. It sends no invoice or event and does not claim that a local file is a fresh provider read. The checked-in XML is a placeholder template; substitute a synthetic CUFE only in a runtime test copy.

DIAN offers a free electronic-invoicing service for eligible issuers, while own software requires DIAN enablement or an approved provider. [Free service](https://www.dian.gov.co/impuestos/factura-electronica/facturacion-gratuita/paginas/default.aspx) · [Own software and issuer options](https://www.dian.gov.co/impuestos/factura-electronica/como-hacerlo/ser-facturador-electronico.aspx)

In the external status mapping, set `{"co":{"my-invoice":"<96-character CUFE>"}}`. Start Core and choose **Colombia → my-invoice**, or call `get_provider_status(country="co", alias="my-invoice")` over MCP.

```powershell
$env:GOVAPI_CO_STATUS_DIR = 'C:\Operator\GovApi\co-responses'
python .\serve.py --plugin .\plugins\co.json --status-config 'C:\Operator\GovApi\status.json'
```

The adapter checks XML structure and CUFE correlation, not the DIAN XML signature; retain the original signed response for cryptographic verification.
