# Slovenia · Read a related incoming reply in eDavki beta

FURS publishes a SOAP operation that lists the incoming replies visible to the current user for one EDP request and one form type. Core uses it to locate one expected reply, verify the link back to the originating request, and return the reply's recorded status. Reading this list does not download the content of the reply or sign an acknowledgement of service. [FURS incoming reply method](https://beta.edavki.durs.si/EdavkiPortal/OpenPortal/Pages/WebService/API/GetReceivedDocumentListByReferenceEdpNumber.html) · [Document information schema](https://beta.edavki.durs.si/SoapPortal/Schemas/DocumentInfo_1.xsd)

1. Use an authorized taxpayer or representative in FURS's beta sandbox with permission to view the selected incoming document type. Obtain an active beta SOAP session using its supported certificate login. For an intermediate server, FURS describes the separate registered server certificate and user login flow. Obtain a synthetic original request and an existing reply that explicitly refers to it. [Sandbox](https://edavki.durs.si/EdavkiPortal/OPENPORTAL/CommonPages/Opdynp/PageD.aspx?category=technicals_testenvironment) · [FURS login and certificates](https://beta.edavki.durs.si/EdavkiPortal/OpenPortal/Pages/WebService/API/Login.html)
2. Set `GOVAPI_SI_SESSION_HANDLE` to the current beta SOAP session handle. Set `GOVAPI_SI_CERT_FILE` and `GOVAPI_SI_KEY_FILE` to absolute paths outside Core for the PEM TLS client certificate and key used for this integration. Set `GOVAPI_SI_KEY_PASSWORD` if necessary. Refresh the handle locally when the FURS session expires.
3. Map the original **EDP request number**, expected incoming **EDP reply number** and **form code** under a neutral alias. An external JSON configuration looks like `{"si":{"sample-reply":"<original-EDP-number>/<incoming-EDP-number>/<form-code>"}}`. Use the form type returned by your integration. The FURS method example uses `G2G_R`. [FURS method and example](https://beta.edavki.durs.si/EdavkiPortal/OpenPortal/Pages/WebService/API/GetReceivedDocumentListByReferenceEdpNumber.html)
4. Run `python serve.py --plugin plugins/si.json --status-config <absolute-local-file>`. Select **Slovenia**, choose the alias and check the status. Agents can call `get_provider_status(country="si", alias="sample-reply")`. One row must match the reply number, original `requestDocumentNumber` and form type. Core interprets the returned status using FURS's document status table. A missing correlation field, unknown status or duplicate match makes the lookup unavailable. [Beta WSDL](https://beta.edavki.durs.si/SoapPortal/EdpSoapService.asmx?WSDL) · [Status table](https://beta.edavki.durs.si/EdavkiPortal/OpenPortal/Pages/WebService/API/StatusEnum.html)

## Show the deposited reply in Bell

Run the following from Bell while Core is running, with both archive paths outside Git:

```shell
python bell.py --provider-events si --reference sample-reply --organization sample-office --environment test --db "<external-furs.db>" --output "<external-furs.json>"
```

Bell archives **Reply deposited** using the incoming document's `depositedTimestamp`. A timestamp without a time zone yields the document status alone. Re-importing the same event preserves one observation. Add `--bell-feed <external-furs.json>` on Core's next start. The UI and `list_notifications(country="si", reference="sample-reply")` then show the deposit time. The recorded document status is a separate field. [FURS document metadata](https://beta.edavki.durs.si/EdavkiPortal/OpenPortal/Pages/WebService/APISchemas/DocumentInfo.html)

**Existing software.** FURS distributes C# and Java example clients. The independent `edavki-soap-client` project publishes SOAP client source, and the MIT-licensed `edavki-xml-converter` generates dividend reporting XML. The latter covers preparation of a filing. [FURS client examples](https://edavki.durs.si/EdavkiPortal/OpenPortal/CommonPages/Opdynp/PageD.aspx?category=technicals_webservice) · [Public SOAP client](https://github.com/docknight/edavki-soap-client) · [Open-source converter](https://github.com/rmilosic/edavki-xml-converter)

**Verification.** The beta WSDL and DocumentInfo XSD were retrieved from FURS. Synthetic responses were exercised through Core and Bell. An authorized beta session, certificate and correlated incoming reply are required to confirm the result against FURS.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
