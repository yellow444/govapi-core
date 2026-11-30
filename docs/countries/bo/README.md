# Bolivia · Follow an existing mass invoice batch in SIAT PILOTO

An authorized taxpayer or its invoicing software provider can read the validation result for one batch of purchase-and-sale invoices. Start with the reception code returned by SIN's mass submission operation. A batch can be pending, validated or marked with observations. A batch-level result supplies no individual invoice outcome or delivery time to a buyer. [SIN mass submission and validation](https://siatinfo.impuestos.gob.bo/index.php/facturacion-en-linea/emision-y-envio-de-facturas/emision-y-envio) · [PILOTO authorization](https://siatinfo.impuestos.gob.bo/index.php/facturacion-en-linea/autorizacion-de-sistemas/proceso-de-autorizacion)

## Read the batch

1. In the operator's PILOTO system, select an existing synthetic *Compra Venta* mass batch. Use sector 1, invoice document type 1 and mass emission type 3. Use the branch, point of sale and online modality that submitted the batch. Retain the original reception code locally. The portal provides the system code and endpoint details when authorization is requested. [Electronic modality](https://siatinfo.impuestos.gob.bo/index.php/facturacion-en-linea/implementacion-servicios-facturacion/facturacion-electronica/validacion-recepcion-masiva-electronica) · [Computerized modality](https://siatinfo.impuestos.gob.bo/index.php/facturacion-en-linea/implementacion-servicios-facturacion/facturacion-computarizada/validacion-recepcion-masiva-factura-computarizada)
2. Configure the local Core process. Set `GOVAPI_BO_TOKEN` to the delegated PILOTO token, `GOVAPI_BO_SYSTEM` to the system code and `GOVAPI_BO_NIT` to the issuer's NIT. Set `GOVAPI_BO_BRANCH` and `GOVAPI_BO_POINT` to the applicable numbers (0 for the head office and for no separate point of sale), `GOVAPI_BO_MODE` to 1 for electronic or 2 for computerized online invoicing, and `GOVAPI_BO_CUIS` and `GOVAPI_BO_CUFD` to the authorized system and daily codes. [SIN token instructions](https://siatinfo.impuestos.gob.bo/index.php/facturacion-en-linea/emision-y-envio-de-facturas/solicitud-token)
3. Outside the checkout, save a UTF-8 JSON mapping such as `{"bo":{"my-batch":"<original PILOTO reception code>"}}`. Start `python serve.py --plugin plugins/bo.json --status-config "<absolute private mapping>"`. Open the printed address, select **Bolivia → my-batch → Check status**. A bot can use `get_provider_status(country="bo", alias="my-batch")`.
4. Core invokes the read operation `validacionRecepcionMasivaFactura` over SOAP on SIN's PILOTO host. It checks the echo of the original receipt before interpreting state 901 (pending), 904 (observations) or 908 (validated). Without that match, the status is unavailable. Only the batch state and environment are returned. [Deployed SOAP binding](https://pilotosiatservicios.impuestos.gob.bo/v2/ServicioFacturacionCompraVenta?wsdl) · [SIN response codes](https://siatinfo.impuestos.gob.bo/index.php/facturacion-en-linea/implementacion-servicios-facturacion/codigos-error-siat)

## Record a change for one organization

From the Bell checkout, run the following with the port printed by Core.

```sh
python bell.py --provider-events bo --reference my-batch --organization local-office --environment test --core-port 8765 --db "<private directory>/batch.db" --output "<private directory>/batch.json"
```

Restart Core with the same settings and add `--bell-feed "<private directory>/batch.json"`. In the interface open **Notifications**, or call `list_notifications(country="bo", reference="my-batch")` from the connected MCP. Bell records each distinct state once and reports its own first observation time in `observed_at`. The case binding includes the issuer, system, location, modality and receipt. Keep one database for this batch. The daily credential can rotate.

## Evidence, alternatives and operator check

The PILOTO host supplied the SOAP binding and imported operation schema over HTTPS. The three outcomes and mismatched receipts were exercised with synthetic fiscal responses. A credentialed batch read remains queued for a taxpayer or authorized software provider with a previously submitted PILOTO batch. Compare the original acknowledgement, reception code and batch state in the operator's own software. If a buyer reports a notice, retain separate proof of delivery locally.

SIN offers the **Facturación Portal Web** modality to eligible taxpayers. The independent factura.bo service documents a hosted MCP with invoice lookup and optional issuance, plus a sandbox. Its tax-account operations require the provider's key. Public source for that hosted implementation has not been established. A separate PHP SIAT client publishes its implementation. [SIN portal](https://siatinfo.impuestos.gob.bo/index.php/informacion/modalidades-facturacion/facturacion-portal-web) · [factura.bo integration and MCP](https://api.factura.bo/guia) · [PHP client source](https://github.com/arcquars/amyrit-in)
