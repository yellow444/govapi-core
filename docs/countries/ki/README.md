# Kiribati · check a procurement award

A supplier can check which company the Central Procurement Unit (CPU) lists for a medium-value procurement in its **2024 Awarded Contracts** register. Core checks two public sources, the original invitation and a row in the award register. It returns the register year and the approved amount in Australian dollars. The award register gives the procuring entity and title, but omits the invitation’s procurement number. The supplier’s formal award letter is the source for that number and the actual award date. [Tender list](https://procurement.gov.ki/tender-list) · [Awarded contracts](https://procurement.gov.ki/-189) · [Public Procurement Manual, section 7.10.1](https://procurement.gov.ki/sites/default/files/2021-03/3.%20Final%20Public%20Procurement%20Manual%202020%20%28v1%29.pdf#page=132)

## Read a matched invitation and award

1. Find the invitation in **Tender List**. Open its detail page and note the number after `/-` in the address, the printed procurement number, the buyer and the complete description. Confirm the opening and closing year. [CPU tender list](https://procurement.gov.ki/tender-list)
2. Open **Awarded Contracts → Medium Value Procurement → 2024 Procurement**. Match the procuring entity and the exact invitation title. Check that the row identifies the supplier you are looking for and an approved amount. Core requires one matching row, an individually named awardee and aligned buyer, description, awardee and price columns. Titles that differ between the pages require manual review. The high-value section and other editions remain outside this reader. [CPU awards](https://procurement.gov.ki/-189)
3. Install `beautifulsoup4` in the Python environment running Core. Create this JSON file outside the checkout. Use the actual page number, procurement number, buyer, title and supplier only in your local file.

   ```json
   {
     "ki": {
       "my-tender": "<CPU page number>|<procurement number>|<exact entity>|<exact invitation title>|<exact awardee>"
     }
   }
   ```

4. Start `python serve.py --plugin plugins/ki.json --status-config /private/cases.json`. Choose **Kiribati**, select **my-tender** and use **Check status**. A local MCP client can request `get_provider_status(country="ki", alias="my-tender")`. Core reads the two CPU pages. Its result represents the CPU’s listed award and approved value. The checked row supplies no implementation date, signature date, payment or proof of delivery. The ministry's annual procurement performance reports describe system-wide activity. [Local MCP setup](../../../MCP.md) · [MFED annual reports](https://mfed.gov.ki/node/129)
5. To retain your organization’s first local observation, run the following command from the Bell checkout, with Core running. Start Core again with the same configuration and add `--bell-feed /private/ki-award.json`. A bot can call `list_notifications(country="ki", reference="my-tender")`. The archive identifies the local alias and observed result. The time records when Bell saw it. [Bell guide](https://github.com/yellow444/govapi-bell/blob/main/README.md#kiribati-procurement-award)

   ```text
   python bell.py --public-case ki --reference my-tender --environment prod --organization my-office --db /private/ki-award.sqlite3 --output /private/ki-award.json
   ```

A live check matched one Ministry of Education invitation to its unique 2024 medium-value row. The original pages agreed on the procuring entity and exact title. One supplier and approved value appeared in that row. Core, the installed MCP wheel and native MCPB returned the same result. Bell added one observation, added zero on repeat, and reopened the archive after Core restarted without outbound access. Local tests also rejected a different procurement number, a crossed supplier, a duplicate match and a misaligned source column.

## Submit a supplier response and check delivery

1. Obtain the buyer’s invitation and read its response requirements. For a notice using the ministry's TenderLink portal, an authorized representative registers their business there. Registration on the ministry’s portal is free. Registered suppliers can request the bidding documents, ask questions and lodge an electronic response through the tender box. GovAPI's reader does not access the supplier’s account. [Kiribati MFED TenderLink](https://portal.tenderlink.com/kiribatimofaed/login)
2. Follow the notice’s deadline and electronic submission instructions. The provider’s guide shows a submission-receipt email. Kiribati’s portal describes a separate email announcing new opportunities. A supplier with an existing bid can check the original receipt against its tender reference, own files and submission time. No production bid or account registration was performed for this guide. A public developer API for bidder filing, a TEST account and a Kiribati-specific delivery receipt still need confirmation. [Tender box receipt example](https://www.tenderlink.com/tenderers/2744.778/resources/ETB%20Instructions.pdf#page=5) · [Ministry portal](https://portal.tenderlink.com/kiribatimofaed/login)
3. The procurement manual directs the awarding body to communicate the award decision in writing to participating tenderers. The award letter includes the procurement reference, decision date, awardee, contract value and information about complaints. A participating supplier can compare its own award letter with the tender, public row and subsequent signed contract. The CPU or awarding body can verify which channel carried that letter. These checks are recorded for a future eligible tester. [Public Procurement Manual, section 7.10.1](https://procurement.gov.ki/sites/default/files/2021-03/3.%20Final%20Public%20Procurement%20Manual%202020%20%28v1%29.pdf#page=132) · [Operator queue](../../project/HUMAN_TEST_QUEUE.md)

## Free access, source code and commercial services

The CPU offers its tender list and awards register without a login. Its portal carries a copyright notice. A licence permitting redistribution of the complete dataset was unconfirmed. The ministry offers free supplier registration for its TenderLink portal. TenderLink separately markets subscriptions for broader tender monitoring, including award data that buyers publish. A publicly licensed implementation of the Kiribati portal, a public bidder API and a free independent client for the exact invitation-and-award check were unconfirmed. GovAPI publishes its reader under Apache-2.0. Kingfisher Collect is a BSD-3-Clause tool for downloading OCDS data. A Kiribati OCDS release for these CPU rows was unconfirmed. [CPU portal](https://procurement.gov.ki/) · [Ministry portal](https://portal.tenderlink.com/kiribatimofaed/login) · [TenderLink services](https://illion.tenderlink.com/faqs/) · [Kingfisher source and licence](https://github.com/open-contracting/kingfisher-collect) · [GovAPI licence](../../../LICENSE)

## Citizen passport application

Kiribati Immigration separately publishes the passport application and collection procedure and fees. A citizen with an existing application can match the lodgement reference and any collection or courier notice to the eventual passport. [Application and collection](https://www.mfa.gov.ki/passportapplication/) · [Fees](https://www.mfa.gov.ki/list-of-passport-fees/)
