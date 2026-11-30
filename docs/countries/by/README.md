# Belarus · Check an organization and follow its tax documents

## Look up an active taxpayer registration

The Ministry of Taxes and Duties (MNS) publishes a free legal-entity lookup in its State Register of Taxpayers (GRP). The REST help documents one lookup by taxpayer number (UNP) with JSON or XML output. The current documented HTTPS operation is `GET /api/grp-public/data` on `grp.nalog.gov.by`. Use the link labelled **REST API** in the register to see the parameters and field definitions. [MNS register](https://grp.nalog.gov.by/grp/) · [REST API help](https://grp.nalog.gov.by/grp/rest-api)

1. Search for the organization. Copy the nine-digit UNP, full registered name and registration date from the same row. The REST fields are `vunp`, `vnaimp` and `dreg`. The current reader recognizes the active state only when both the status code `ckodsost` and the register’s text `vkods` agree. The authority describes `dlikv` as the date the taxpayer’s state changed. The reader reports no termination date.
2. Keep the three fields in a private configuration outside the repositories. Replace the illustrative values with the selected organization.

   ```json
   {"by": {"my-company": "999999997|Example Test Organization|2000-02-29"}}
   ```

3. From the Core checkout run `python serve.py --plugin plugins/by.json --status-config /absolute/private/cases.json`. In **Belarus**, select **my-company** and check its status. A connected MCP client can also call `get_provider_status(country="by", alias="my-company")`. Core sends only the UNP to the public endpoint. The alias, stored full name and expected registration date stay local. The displayed result omits the UNP, registered name, address and local inspectorate.
4. To record when one organization first saw the active status, run Bell from its checkout. Keep the paths private.

   ```sh
   python bell.py --public-case by --reference my-company --organization office --environment prod --core-port 8765 --db ../local/by.db --output ../local/by-feed.json
   ```

5. Restart Core with the same arguments and `--bell-feed ../local/by-feed.json`. Ask MCP for `list_notifications(country="by", reference="my-company")`. The date of registration comes from MNS. The UTC observation time comes from Bell. A repeat check of the same active registration keeps the original observation.

**Evidence.** Two different legal entities published by MNS matched the live JSON endpoint, by UNP and full name. Their registration dates were 30 June 1994 and 4 January 1994. Both returned the active code and label. Anyone can run the date and state checks without using an organization’s portal credentials. Public register access supplies no filing acknowledgement or authority delivery event. [Registry help](https://grp.nalog.gov.by/grp/rest-api)

## Follow an electronic VAT invoice

1. An authorized issuer prepares an electronic VAT invoice (*ЭСЧФ*). It may enter it on the portal or send signed XML from its accounting system through the web service. Retain the original invoice number, the creation date and the signing identity locally. Regulation No. 14 of 31 March 2026 specifies a 23-digit invoice number formed from the issuer's UNP, the year and a sequence. [MNS regulations, No. 14, paragraphs 8–12 and 20.1](https://nalog.gov.by/actual/el_invoices/el_invoices_documents/)
2. Save the portal's XML receipt from the original web-service exchange. Its initial controls return acceptance or a refusal with errors. Further format and logic checks have a separate result, which the sender’s accounting system can request. Keep each message and its own timestamp. [Official instructions, paragraphs 11–12](https://nalog.gov.by/actual/el_invoices/el_invoices_documents/)
3. In the account, compare **Issued** with **Issued, signed by recipient**. The second status records the recipient’s electronic signature. An issuer and its counterparty can verify this change against their own invoice. MNS’ public GRP only identifies the organization. The invoice itself is accessible to the authorized parties. [Official instructions, paragraph 7](https://nalog.gov.by/actual/el_invoices/el_invoices_documents/)
4. For an integration test, the issuer or its authorized software provider should confirm access to a designated invoice TEST endpoint and a recipient account. HTTPS certificate verification failed on the VAT portal during this review. A live invoice exchange and an independent invoice sandbox were not established. [VAT invoice portal](https://vat.gov.by/)

## Track goods declarations and domestic consignment notes

MNS publishes the **SPT open API 4.0** for goods traceability. A trader can submit a report on imported goods using `POST /document/import`. The ministry's response includes an assigned `RecordId`, status code and `DocumentReply`. The published example contains a Base64-encoded XML acknowledgement with the same record number and receipt time as the JSON response. A correction can refer to an earlier assigned record. Core can check the original JSON and its embedded XML. The example alone establishes neither an exchange with TEST nor delivery to a trading partner. [Read the acknowledgement in Core and Bell](SPT_IMPORT.md) [Official API download and access instructions](https://nalog.gov.by/landing-traceability/)

Domestic electronic consignment notes use a separate EDI-provider procedure. The consignor’s EDI provider signs the request to `/document/local`. SPT returns a signed synchronous receipt stating whether the goods movement is permissible. If the connection drops or the response is other than HTTP 200, MNS instructs the provider to check `/document/local/status` before retrying. For an existing document, it supplies the status and errors to the client. A **document not found** result can allow retransmission. An authorized EDI provider can confirm the receipt and actual client delivery against its own logs. [MNS instructions for EDI providers](https://nalog.gov.by/landing-traceability/)

The ministry lists a traceability TEST environment and requires a national public-key infrastructure certificate carrying the organization's UNP. The specification calls for locally certified cryptographic software for authenticated access. A trader or EDI provider with suitable credentials can verify their specific interface and record the processing receipt. The portal also supports uploads in the taxpayer cabinet and APM Taxpayer desktop software. [Test access and client options](https://nalog.gov.by/landing-traceability/)

## Free software and public source

- A community client for the exact GRP lookup already exists. It exposes a simple web form and publishes its code under GPL-3.0. GovAPI’s independently written client uses the public MNS contract. A reuse licence for the government register data was not identified. [Community source](https://github.com/pavelhalanin/grp.nalog.gov.by_api/tree/7143fd9a58380f7976f8df768bddf04ccb673374) · [Client licence](https://github.com/pavelhalanin/grp.nalog.gov.by_api/blob/7143fd9a58380f7976f8df768bddf04ccb673374/LICENSE)
- The public lsFusion ERP repository contains Belarus VAT-invoice Java code for signing, sending and querying invoice status. Its authors describe this ERP as commercial. A reuse licence for this specific source was not established. [VAT client implementation](https://github.com/lsfusion-solutions/erp/blob/24fed0c20f6a519549f65ff283cfcaa2bb5ee630/erp-logics/src/main/java/lsfusion/erp/region/by/finance/evat/EVATHandler.java) · [Project description](https://github.com/lsfusion-solutions/erp/tree/24fed0c20f6a519549f65ff283cfcaa2bb5ee630)
