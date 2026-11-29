# Panama · PAC authorization of invoice use

Panama's DGI specifies a processing protocol that an authorized PAC returns for an electronic invoice. Code `0260` authorizes use of the invoice. A separate protocol carries that PAC authorization onward to DGI. Bell imports either of these **saved** single-invoice XML protocols and emits **Invoice use authorized**. DGI receipt, payment, subsequently recorded events and current validity require their own evidence. [DGI specification and schema downloads](https://dgi.mef.gob.pa/_7facturaelectronica/ftPAC) · [PAC technical specification, schemas 4 and 30 and section 8.3.1.3](https://dgi.mef.gob.pa/_7facturaelectronica/source/F-T%C3%A9cnica%20de%20Factura%20Electr%C3%B3nica%20para%20los%20Proveedores%20de%20Autorizaci%C3%B3n%20Calificados%20V1.00-Abril2025.pdf)

1. Obtain one existing `rProtFe` XML from the organization's PAC records and the expected invoice CUFE from its own issuance record. Keep the source file and identifiers outside Git. Bell expects the standalone protocol, with exactly one processing result. [Authorized providers](https://dgi.mef.gob.pa/_7FacturaElectronica/Proveedorespac)
2. In a private mapping set `country` to `pa`, choose one neutral `organization` alias, and set `environment` to `test` for `iAmb=2` or `prod` for `iAmb=1`. For the taxpayer-facing processing protocol, enter the original transmitted invoice's digest alongside its exact CUFE.

   ```json
   {
     "country": "pa",
     "organization": "pilot-org",
     "environment": "test",
     "references": {
       "pilot-invoice": {
         "cufe": "<CUFE in the original record>",
         "invoice_digest": "<base64 digest of the original transmitted invoice>"
       }
     }
   }
   ```

3. For the PAC's onward authorization protocol, use `authorization_number` in place of `invoice_digest`. Copy the PAC authorization number from the organization's own record. The DGI downloadable `Individual.rar` includes `ProtAutoFE_v1.00.xsd` for this form. [Official schema bundle](https://dgi.mef.gob.pa/_7facturaelectronica/source/Individual.rar)
4. In the Bell checkout, run:

   ```sh
   python receipt_snapshot.py --config "<mapping.json>" --reference pilot-invoice --input "<pac-protocol.xml>" | python bell.py --input - --db "<panama.db>" --output "<panama.json>"
   ```

5. Start Core with `python serve.py --plugin plugins/pa.json --bell-feed "<panama.json>"`. Open **Panama → Notifications** or call `list_notifications(country="pa", reference="pilot-invoice")`. A repeated import of the authorization retains the first local observation time.

For schema 4 Bell matches `gInfProt/dCUFE` and `dDigVal` to the transmitted invoice. It requires a populated `dProtAut` and `gInfProt/gResProc/dCodRes=0260`. For the downloadable authorization schema, it matches `gInfFE/dCufe` and `gInfFE/dProtAut`, then reads `gResProc/dCodRes` at the protocol root. The two field layouts and letter case matter. The XML comes from the operator's trusted PAC channel. Bell checks the field correlation locally and leaves XML signature verification to that channel. Only the alias, event and local observation time enter the archive.

DGI already offers a free web invoicer for qualifying small issuers. Its published description limits integrations with external systems. For PAC-based software, an independent MIT-licensed Go SDK calls The Factory HKA's service, and the provider publishes PHP examples. [DGI free invoicer](https://dgi.mef.gob.pa/_7FacturaElectronica/F-Gratuito) · [HKA Go SDK](https://github.com/angelnereira/HKA-SDK) · [Provider examples](https://felwiki.thefactoryhka.com.pa/lenguaje_php)

Verification used synthetic XML and local Bell imports. No production request or invoice submission is needed.
