# Ecuador · SRI electronic tax documents

The Servicio de Rentas Internas (SRI) publishes separate SOAP services for receiving a signed electronic tax document and looking up its authorization. Core implements the single-document lookup in the certification environment. It reports a tax document decision. [SRI electronic invoicing](https://www.sri.gob.ec/facturacion-electronica) · [Certification lookup WSDL](https://celcer.sri.gob.ec/comprobantes-electronicos-ws/AutorizacionComprobantesOffline?wsdl)

## Read a certification result

1. As an authorized issuer or its operator, select a synthetic document your organization previously sent in SRI certification. Obtain its 49-digit access key from the issuing system. The key contains the issuer's tax identifier and document information. Keep it in the operator's local configuration.
2. Create a JSON file outside the Core checkout with the following structure. Replace the placeholder locally. Choose an alias that contains no identifying information.

   ```json
   {"ec": {"sample-document": "<your-certification-document-access-key>"}}
   ```

3. Run `python serve.py --plugin plugins/ec.json --status-config <absolute-path-to-local-file>`. In Core select **Ecuador**, select the alias and choose **Check status**. An MCP client configured for this Core instance can call `get_provider_status` with `country="ec"` and the same alias.
4. Read the outcome. SRI documents processing, authorization and refusal. An empty result means the lookup returned no authorization record. SRI specifies that repeated refusals return the latest status. Core accepts repeated identical outcomes and reports an error if the result is inconsistent. It discards the invoice, messages, access key and signature from the response. [SRI technical specification, sections 5 and 7](https://www.sri.gob.ec/facturacion-electronica)

## Access, alternatives and pilot evidence

SRI provides free invoicing tools for eligible taxpayers and publishes specifications and installer downloads. The official distribution page does not identify a source repository for the desktop invoicing application. [SRI invoicing tool](https://www.sri.gob.ec/herramienta-de-comprobantes-electronicos)

An independent PHP package already provides SRI reception and authorization clients under the MIT license. Its implementation is public and overlaps with the Ecuador lookup in Core. [sri-comprobantes-php source and license](https://github.com/julioserpone/sri-comprobantes-php)

Local SOAP fixtures exercise the read path. A provider pilot requires a queryable certification document owned by a participating operator. Core calls only the authorization lookup and exposes the normalized state.
