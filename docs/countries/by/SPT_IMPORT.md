# Belarus · Check an acknowledgement for an import declaration

An importer reporting traceable goods brought into Belarus from another Eurasian Economic Union member can keep the MNS portal's reply to `POST /document/import`. The response contains the assigned record number and an XML acknowledgement. An employee of that importer can use Core to check the acknowledgement for a known record without reconnecting to the ministry. The ministry publishes the request, reply format and an example in sections 2.1.3.2 and 2.1.3.5 of the SPT 4.0 specification. [MNS goods traceability and connection instructions](https://nalog.gov.by/landing-traceability/) · [Official SPT 4.0 specification (DOCX)](https://nalog.gov.by/upload/doc/Спецификация%20открытого%20API%20ПК%20СПТ%204.0.DOCX)

1. In the importer's own integration log, find the successful HTTP exchange for `POST /document/import`. Save the **original JSON response body** as `receipt.json` in a private directory outside Git. For a first walkthrough with no importer account, save just the JSON response from section 2.1.3.5 of the ministry's specification and choose `specimen` below.
2. Obtain the importer's nine-digit UNP and the portal's assigned `RecordId` for the expected record. Calculate the SHA-256 of the saved file. On Windows, `(Get-FileHash -Algorithm SHA256 receipt.json).Hash.ToLowerInvariant()` prints the digest. Keep these values on your machine.
3. Set `GOVAPI_BY_SPT_DIR` to the private directory. In your local status configuration, give the case a neutral alias. Replace the placeholders below. Choose `test` or `prod` for an exchange whose environment you know from your own log, or `specimen` for the published example. The JSON body alone does not identify an environment.

   ```json
   {"by":{"my-import":"spt-import|specimen|receipt|<UNP>|<assigned-record-number>|<lowercase-sha256>"}}
   ```

4. Start Core with `python serve.py --plugin plugins/by.json --status-config <private-config>`. In **Belarus**, select **my-import** and choose **Check status**. A local MCP client can read the same alias with `get_provider_status(country="by", alias="my-import")`.

Core checks the file digest, successful processing result, import-specific XML namespace and document type, and the taxpayer in the acknowledgement. It compares the status code, assigned record number and receipt time between the JSON and embedded XML. The result gives the provider's printed time, which has no UTC offset. The receipt acknowledges portal intake. The XML omits the original request's `DocumentId`, so the importer needs its own request/response log to establish which outgoing file received this acknowledgement. The reader performs no cryptographic signature verification.

**Evidence.** GovAPI read the actual example reply extracted from the ministry's specification. Its outer JSON and embedded XML agreed. The encoded outgoing document as printed in the adjoining request example failed strict Base64 decoding. A live submission, a later status query and delivery to a separate recipient remain unverified. For independent TEST acceptance, an eligible importer must connect using the certificate and transport software specified by MNS and save the original successful exchange for one synthetic declaration in the designated test environment. [MNS connection and TEST FAQ](https://nalog.gov.by/landing-traceability/)

## Record a first observation for one organization

With Core running on port 8765, run Bell from its checkout. This example uses a private alias `my-import` configured for the ministry's published specimen. For a receipt actually obtained from TEST or production, use the matching `test` or `prod` environment declared in your own selection.

```sh
python bell.py --provider-events by --reference my-import --organization office --environment specimen --core-port 8765 --db ../local/by-import.db --output ../local/by-import-feed.json
```

Restart Core with the same configuration, the same private receipt directory and `--bell-feed ../local/by-import-feed.json`. Read `list_notifications(country="by", reference="my-import")`. The archive contains the printed local receipt time and Bell’s UTC observation time. The environment is operator-declared. Keep this archive separate from a public taxpayer observation.
