# Argentina · Confirm a WSFEv1 voucher authorization

An issuer can check whether Argentina's customs and revenue agency (ARCA) recorded authorization for one electronic voucher in **homologación**, its testing environment. `FECompConsultar` takes the voucher type, point of sale and voucher number. Its response contains the authorization method and code. The result concerns the issuer's voucher registration. Payment and customer delivery have separate workflows. [ARCA service and current manual](https://www.arca.gob.ar/ws/documentacion/ws-factura-electronica.asp) · [Homologation operation](https://wswhomo.afip.gov.ar/wsfev1/service.asmx?op=FECompConsultar)

1. Use an operator's authorized homologation integration for the represented taxpayer. Obtain the test certificate authorization and a currently valid WSAA access ticket for service `wsfe` through that operator's usual system. The WSFEv1 manual specifies the WSAA service value `wsfe`. Reuse an already-issued test voucher. [ARCA external homologation](https://www.arca.gob.ar/ws/documentacion/homologacion-externa.asp) · [Developer manual](https://www.arca.gob.ar/ws/documentacion/manuales/manual-desarrollador-ARCA-COMPG.pdf)
2. Set `GOVAPI_AR_HOMO_CUIT` to the represented taxpayer's CUIT and `GOVAPI_AR_HOMO_TOKEN` and `GOVAPI_AR_HOMO_SIGN` to the unwrapped token and signature from that homologation access ticket. Supply them only to the local Core process. The private signing key stays in the operator's WSAA system. Restart Core with fresh ticket values when they expire.
3. Outside the checkout, map one neutral alias to the colon-separated **type:point-of-sale:number**. Enter each component in decimal without leading zeros. Select an individual voucher for which the provider's number range identifies just that voucher.

   ```json
   {"ar":{"sample-voucher":"<type>:<point-of-sale>:<number>"}}
   ```

4. Run `python serve.py --plugin plugins/ar.json --status-config "<external-mapping.json>"`. In Core select **Argentina** and check the alias, or request `get_provider_status(country="ar", alias="sample-voucher")` through the read-only MCP.
5. A matching authorized voucher produces **Voucher authorized (CAE)** or **Voucher authorized (CAEA)**. Core checks the returned type and point of sale, both ends of the voucher number range, the authorization result and the format of its code. A missing record, a range covering multiple vouchers, a provider error or an unexpected authorization makes the lookup unavailable. The represented CUIT is scoped by the WSAA ticket and request. Customer data, amounts, authorization codes and document references stay out of the response.

The operation uses SOAP 1.1 over HTTPS POST to the fixed homologation service. The sole SOAP action is `FECompConsultar`, which the provider documents as a lookup. ARCA's test WSDL and operator manual were verified. Synthetic responses exercised the Core HTTP handler and the MCP bridge. A result from an authorized taxpayer's test account still requires an active WSAA ticket and its existing voucher. [Official homologation WSDL](https://wswhomo.afip.gov.ar/wsfev1/service.asmx?WSDL)

**Existing alternatives.** Argentina offers eligible monotributistas the free **Comprobantes en línea** web service for issuing electronic invoices. The independent LGPL-3.0 **PyAfipWs** project already implements WSAA and WSFEv1 for programmatic integration. [Government service guide](https://www.argentina.gob.ar/emitir-factura-electronica-para-monotributistas) · [PyAfipWs source and license](https://github.com/reingart/pyafipws)
