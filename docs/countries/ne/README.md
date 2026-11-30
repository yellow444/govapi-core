# Niger · Read a sale closed by a local SECeF module

Niger's DGI specifies a sale-closing exchange between enterprise invoicing software (SFE) and a local fiscal control module (MCF). Core reads the captured request and response and compares the returned security elements with the printed sale receipt. The status **Sale closed by the local MCF** establishes an operation on that device. Remote transmission from the device to the tax authority follows a separate audit channel. [DGI machine specification, sections 3.8–3.12 and 12.3–12.5](https://www.impots.gouv.ne/media/telech/Specfications_Techniques_machines.pdf) · [DGI supplier protocol, including the worked close exchange](https://www.impots.gouv.ne/media/telech/SECeF%20-%20Protocole%20SFE-MCF%20pour%20les%20fournisseurs.pdf)

## Collect one close exchange

1. As the authorized merchant or its SFE integrator, export the original binary request and reply for a single `38h` **Fermeture de la facture** from the SFE's own device log. Choose an ordinary sale (`FV`). This reader accepts the six device-status bytes shown in the successful DGI supplier example. A different state requires separate interpretation.
2. Independently scan the receipt's printed QR code. Copy the printed counters in the form `<sale count>/<total transactions> FV`. Save the following UTF-8 JSON file and replace the placeholders with the observed values.

   ```json
   {"qr":"<entire scanned QR text>","counters":"<sale count>/<total transactions> FV"}
   ```

3. In a private directory outside Git, name each binary capture `<its lowercase SHA-256>.bin` and name the printed-evidence file `<its lowercase SHA-256>.json`. A local PowerShell command such as `(Get-FileHash -Algorithm SHA256 -LiteralPath 'request.bin').Hash.ToLowerInvariant()` computes a digest. Keep the exact captured bytes. Set `GOVAPI_NE_RECEIPT_DIR` to this directory, `GOVAPI_NE_NIF` to the merchant's fiscal identifier, and `GOVAPI_NE_DEVICE` to the module identifier with its activation suffix. Use independent operator records for these two values.
4. Set `GOVAPI_NE_ENVIRONMENT` to `demo` for the publisher's example, `test` for an authorized test device, or `prod` for your organization's own production receipt. The operator supplies this label. Create a private status configuration outside Git with the three actual digests in request, reply, print order.

   ```json
   {"ne":{"my-sale":"<request SHA-256>|<reply SHA-256>|<printed evidence SHA-256>"}}
   ```

5. In Core, run `python serve.py --plugin plugins/ne.json --status-config PRIVATE_MAP --port 8765`. Select **Niger → my-sale → Check status**. Core checks the frame lengths, checksum, command and sequence in both directions. It verifies the successful close, positive counters, sale type, the issuer, the activated device and the printed security data. The screen shows `receipt_issued_local` as the device's local time without an assumed UTC offset. The reference, counters and QR remain private.
6. In Bell, run `python bell.py --provider-events ne --reference my-sale --environment test --organization local-office --core-port 8765 --db PRIVATE_DB --output PRIVATE_FEED`. Choose the same environment as Core. The first matching observation adds a UTC `observed_at`. Running the command again preserves it. Restart Core with the same mapping, evidence, operator settings and `--bell-feed PRIVATE_FEED`. A local MCP client can read `get_provider_status(country="ne", alias="my-sale")` and `list_notifications(country="ne", reference="my-sale")`.

## Published evidence and operator acceptance

Page 24 of the DGI supplier presentation contains a complete 10-byte request, a 91-byte reply, decoded receipt fields and the QR contents. An archived copy of the DGI-hosted PDF supplied the original example for this check. The current source hostname's certificate had expired when checked. Both frame lengths and checksums passed, with matching command, sequence, QR fields and counters. Chromium displayed the local MCF time. Bell added one observation on first read and zero on repeat. After restart the installed MCP returned the same time and one UTC observation. Changing the declared environment or substituting another issuer was rejected. [Archived copy of the DGI supplier protocol](https://web.archive.org/web/20230730000639id_/https://www.impots.gouv.ne/media/telech/SECeF%20-%20Protocole%20SFE-MCF%20pour%20les%20fournisseurs.pdf)

Field acceptance requires an enrolled merchant or its authorized SFE operator, the matching registered MCF in its approved mode, a retained two-way close exchange and the receipt that the customer-facing printer produced. Compare the printed counter pair, device, issuer, QR and local issuance time. DGI also provides a separate public verification form using the fiscal code and machine identifier. A tax-authority acknowledgment, taxpayer submission or buyer delivery requires separate evidence. [DGI public verification](https://sygmef.impots.gouv.ne/Verification) · [DGI SFE enrollment](https://esecef.impots.gouv.ne/esfe/registration) · [DGI homologation test cases](https://www.impots.gouv.ne/media/telech/SFE%20cas%20de%20test.pdf)

## Existing services and code

The public DGI verification form opens without login or payment. e-SECeF separately offers taxpayer access. ECOHADA publishes downloads for a Niger-compatible MCF CLI, server and SDK. Its CLI documents reading an invoice and returning the device response. The reviewed developer page establishes software availability. A source license or hosted free allowance for those applications, or a public code license for the deployed DGI system, was not established. [Public verification](https://sygmef.impots.gouv.ne/Verification) · [DGI e-SECeF](https://esecef.impots.gouv.ne/Home/) · [ECOHADA developer tools](https://web.ecohada.com/?country=ne&page=dev)
