# Zambia · Read a published procurement award for one supplier

Zambia's Public Procurement Authority (ZPPA) publishes monthly e-GP record packages. Bell can identify an active award for a supplier in a saved package and show the date the source assigns to the award decision. A process can have several awards, and an award can have several suppliers. [ZPPA record packages](https://www.zppa.org.zm/record-packages) · [Publication policy](https://www.zppa.org.zm/ocds-publication-policy)

## Select the source and supplier

1. Use ZPPA's public monthly downloads. The month refers to the first release in the process. ZPPA can update a month's file when later decisions arrive. Download the ZIP and extract an original `recordPackage_…json` member outside both checkouts. The importer accepts individual JSON files up to 64 MiB. No portal account is needed. The January 2019 archive contains the sample used for the end-to-end check. [Official month index](https://www.zppa.org.zm/ocds/services/recordpackage/getrecordpackagelist) · [January 2019 sample ZIP](https://www.zppa.org.zm/ocds/services/recordpackage/getrecordpackage/2019/1)
2. Obtain the process OCID, award ID and the supplier's **registration scheme and identifier** from the procurement record you follow. ZPPA's source embeds the last two fields in `awards[].suppliers[].identifier.scheme` and `.id`. The match is case-sensitive, including any leading zeros. A display name or a supplier identifier that a third party constructed for a converted dataset cannot replace the original pair.
3. Save the mapping outside the checkouts. Give the organization and decision neutral local aliases. Keep the same alias attached to that supplier and award for the life of the Bell archive.

   ```json
   {
     "country": "zm", "organization": "purchasing-office", "environment": "prod",
     "references": {
       "supplier-award": {
         "ocid": "<original process OCID>", "award_id": "<specific award ID>",
         "supplier_scheme": "<source registration scheme>",
         "supplier_identifier": "<identifier in that register>"
       }
     }
   }
   ```

## Read the decision

1. In Bell, import the saved public file. Run Core from the Core checkout.

   ```sh
   python receipt_snapshot.py --config "<mapping.json>" --reference supplier-award --input "<recordPackage.json>" | python bell.py --input - --db "<awards.db>" --output "<zambia-feed.json>"
   python serve.py --plugin plugins/zm.json --bell-feed "<zambia-feed.json>"
   ```

2. Open **Zambia → Notifications**, or call `list_notifications(country="zm", reference="supplier-award")` through a connected MCP client. **Supplier listed on active procurement award** means that both the compiled snapshot and one explicit award-stage release identify that active award and list the same supplier exactly once. This describes the publisher's record when the file was downloaded. A contract signature, payment or decision on an appeal requires its own evidence.
3. Bell uses `awards[].date` from the explicit `award` or `awardUpdate` release and preserves its UTC instant. In the checked ZPPA file, the compiled award date differed from the original award decision by one second. A missing offset, multiple matching award-stage decisions, switch of supplier registry or cancelled compiled award prevents an import. Bell can read the local copy again without adding a second identical event.

**Access and reuse.** ZPPA publishes the underlying data under the Open Data Commons Public Domain Dedication and Licence 1.0. The download and local read use public data and require no purchase. Bell checks the package's published source markers. Keep a trusted original download because an editable JSON copy alone cannot authenticate its origin. [ZPPA data license](https://www.zppa.org.zm/ocds-license) · [ODC PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/)

**Verification.** A complete public ZPPA package was imported twice through the Bell CLI. Core HTTP and the installed v0.8.0 MCP server returned one event with the award-stage timestamp. Selecting the same supplier number under a different registration scheme produced no event. Source records, local mappings and public case identifiers used for the check were kept outside Git.
