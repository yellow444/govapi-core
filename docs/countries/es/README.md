# Spain · Import one FACe staging invoice status

FACe gives government suppliers a registry number when they file a public procurement invoice. Bell can import an existing successful single-invoice inquiry from the supplier's staging integration and show the official processing state. Spain's point of entry for official mail, DEHú, has a separate access model. [FACe documentation](https://administracionelectronica.gob.es/ctt/face/descargas) · [Official processing states, annex I.a](https://www.boe.es/buscar/pdf/2014/BOE-A-2014-10660-consolidado.pdf)

1. Use the supplier's registered testing integration. FACe's integrator portal manages profiles, certificates and platforms. Locate the original staging filing receipt and copy its registry number (`numeroRegistro`). Obtain a trusted local export of a subsequent successful `consultarFactura` inquiry from the same integration. The invoice number printed by the supplier can differ from the registry number. [FACe testing environments and admission](https://listas-ctt.administracionelectronica.gob.es/pipermail/face-notificacion/2024-January/000138.html) · [Supplier client and staging service](https://github.com/josemmo/Facturae-PHP/blob/master/src/Face/FaceClient.php)
2. Save one HTTP exchange as a local HAR. Retain the method, staging URL, request `postData.text`, response status and `content.text`. Preserve the response encoding when base64. Retain the SOAP envelopes and bodies for the matching inquiry and successful reply. Remove HTTP headers, SOAP security headers, signatures, free-text descriptions and reasons. The import checks the RPC-literal service at `https://se-face-webservice.redsara.es/facturasspp2`. [FACe compatibility service details](https://listas-ctt.administracionelectronica.gob.es/pipermail/face-notificacion/2026-February/000155.html) · [Supplier inquiry and response structure, section 3.3](https://w390w.gipuzkoa.net/WAS/HACI/HFAPortalProveedorWEB/estatico/doc/ServiciosSistemasAutomatizadosProveedores.pdf)
3. Save a private mapping outside both repositories, using the number from the independently retained filing receipt.

   ```json
   {"country":"es","organization":"test-supplier","environment":"test","references":{"test-invoice":{"registry_number":"<FACe registry number>"}}}
   ```

4. From Bell import the exchange. Start Core from its own checkout.

   ```sh
   python receipt_snapshot.py --config "<mapping.json>" --reference test-invoice --input "<query.har>" | python bell.py --input - --db "<local.db>" --output "<es-feed.json>"
   python serve.py --plugin plugins/es.json --bell-feed "<es-feed.json>"
   ```

5. Select **Spain → Notifications** or use `list_notifications(country="es", reference="test-invoice")`. Both SOAP bodies must match the registry number. A zero operation result and the invoice's `tramitacion.codigo` determine the observation. Supported codes are `1200` registered, `1300` entered in the accounting register, `2400` payment obligation recognized, `2500` paid, `2600` rejected, and `3100` cancelled. The separate `anulacion` field tracks a cancellation request. A pending request leaves the invoice's reported processing state in force. Bell timestamps the local import. It can only report what the supplier's trusted export recorded. [Official state definitions](https://www.boe.es/buscar/pdf/2014/BOE-A-2014-10660-consolidado.pdf)

Verification used synthetic saved exchanges through the Bell CLI, Core and MCP. The staging WSDL returned HTTP 403 from the test workstation. An operator's existing FACe staging record is required for provider-originated evidence.

## Portal and interfaces

| System | Confirmed operation | Conditions and official source |
|---|---|---|
| DEHú / LEMA | Automatic receipt of administrative notifications and communications | Web services for businesses with a large number of inbounds, and a connected recipient can distribute correspondence between their departments. [Description of DEHú and LEMA](https://administracionelectronica.gob.es/ctt/lema/infoadicional) |
| Notifica | Sending administrative notices | Common platform for participating sending bodies. [Overview of administration notices](https://administracionelectronica.gob.es/estrategias/racionaliza-comparte/elementos-comunes/notificaciones-en-la-administracion) |
| FACe | Filing an invoice to the state customer, receipt and request for status | Departmental outline of electronic invoices: For web services, the provider registers the integrator and specifies the certificate. [Integration of FACe](https://administracionelectronica.gob.es/ctt/face/infoadicional) · [API documentation for suppliers](https://api.face.gob.es/providers/doc) |
| FACe, bill notifications | Proactive transfer of status changes described for SOAP | The historical description relates to the 2017 announcement, and the support for this contract for new integrations needs to be checked with the operator. [History of FACE](https://administracionelectronica.gob.es/ctt/face) |

## Free and open-source alternatives

Facturae-PHP already offers an MIT-licensed FACe supplier client, including single-invoice queries. DEHú has a web interface for recipients and LEMA publishes integration documentation. [Facturae-PHP source and license](https://github.com/josemmo/Facturae-PHP) · [FACe client guide](https://github.com/josemmo/Facturae-PHP/blob/master/doc/envio-y-recepcion/face.md)

## Open questions

For a future DEHú connector, ask the LEMA operator which TEST operation lists notices for a recipient and which action formally acknowledges delivery. A FACe push connector would require the current callback contract and enrollment for that supplier.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
