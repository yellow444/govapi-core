# Read a published trademark action for a Madrid designation

A trademark holder, adviser or software client can use the international registration number and the **designated office** to find an office action that WIPO published for that pair. Core reads a daily export held by the operator. A result can establish, for example, that WIPO published a refusal for some goods or services in one designation and a later grant following refusal in that same designation. To establish the precise scope and present legal position, open the office decision and subsequent entries for that registration. [WIPO transaction glossary and Madrid Monitor](https://www3.wipo.int/madrid/monitor/en/) · [Madrid Protocol and Regulations](https://www.wipo.int/en/web/madrid-system/legal_texts/index)

## Set up one registration and office

1. In eMadrid **Find and monitor**, open the international registration. Select the designated office and confirm the registration number, the party and the mark from the original record. The office code identifies where protection was sought. The holder’s address and the office of origin can be elsewhere. A regional designation has its own code. Core’s supported individual offices are listed below. [WIPO search instructions](https://www.wipo.int/en/web/madrid-system/find-and-monitor-international-trademark-registrations)
2. Obtain the relevant dated update from WIPO’s published download service. An update contains the state of registrations changed on that day and can include earlier actions. A mark may be absent from an update, and other registrations can appear for the same office. Keep the original ZIP and a locally computed SHA-256 in a private directory outside the checkouts. WIPO instructs datasets built from successive editions to process them chronologically. [Download instructions and XML-format documentation](https://www.wipo.int/en/web/madrid-system/monitor/download)
3. Install `defusedxml` in the Python environment running Core. Save the following as `madrid.json` alongside the original ZIP. Replace the digest and registration locally. Here `om` selects Oman, `my-mark` is a local alias, and `daily` names the private export entry. Select a different office only if the registration has a corresponding designation in the file.

   ```json
   {
     "exports": {
       "daily": {"file": "20261127.zip", "sha256": "<64 lowercase hex characters>"}
     },
     "cases": {
       "om": {"my-mark": {"export": "daily", "registration": "<international registration number>"}}
     }
   }
   ```

4. Start `python serve.py --all-plugins --madrid-config /private/madrid.json`. Choose **Oman**, select **my-mark** and check the provider status. An MCP client connected to the same Core can call `get_provider_status(country="om", alias="my-mark")`. Check the action label and its recorded and publication dates, alongside the extract date. Where supplied, the source notification date describes WIPO’s record. It does not confirm delivery to the holder. Several actions can share the latest WIPO publication date. Read each of them before drawing a conclusion. A missing match gives no result. [Local MCP setup](../../MCP.md)
5. To retain when your organization first observed an action, run Bell against the running Core. Use the following command from the Bell checkout, replacing the private paths and the organization alias.

   ```text
   python bell.py --madrid om --reference my-mark --environment prod --organization my-office --db /private/madrid-bell.sqlite3 --output /private/madrid-bell.json
   ```

   Reopen Core with the same `--madrid-config` and add `--madrid-feed /private/madrid-bell.json`. Select the registration locally or call `list_notifications(country="om", reference="my-mark", source="madrid")`. Keep the original export, private mapping and Bell database. A repeated observation of the same official action preserves the original **local** observation time. [Bell instructions](https://github.com/yellow444/govapi-bell/blob/main/README.md#madrid-protection-actions)

## An accredited office can submit a decision to WIPO

WIPO describes a **live Office API** through which a national or regional IP office can send its designation decision, receive immediate validation feedback and have the information registered at WIPO. Technical documentation and credentials are available for offices integrating with WIPO, together with a test environment. The Madrid Office Portal is a separate secure channel for an office to send documents. Whether a particular office has implemented the API and which credentials and operations it has been issued must be confirmed with that office. A published action can also have arrived through another channel. [WIPO Working Group 24 roundtable, pp. 3, 9–10](https://www.wipo.int/edocs/mdocs/madrid/en/mm_ld_wg_24/mm_ld_wg_24_roundtable_2_ib.pdf#page=9)

**Deferred office pilot.** A designated office’s authorized integration lead obtains WIPO’s current documentation and credentials for the office TEST environment. With a WIPO-approved synthetic registration and decision, the lead submits one decision and saves the transmitted reference, the validation outcome or errors, and the office’s response identifier if present. The office and WIPO verify how they correlate acceptance and later registration. A separate holder checks any formal communication. GovAPI’s public reader needs only the local dated export. Applicant e-Filing eligibility and alternative filing routes depend on the office of origin. [WIPO filing channels by office](https://www.wipo.int/en/web/madrid-system/how_to/file/file) · [Madrid Office APIs and TEST](https://www.wipo.int/edocs/mdocs/madrid/en/mm_ld_wg_24/mm_ld_wg_24_roundtable_2_ib.pdf#page=10)

## Interpret the record

The office sends its decision to WIPO, which records and publishes transactions in the International Register. `recorded_on` and `published_on` relate to that record. `extract_date` identifies the retained edition, and Bell’s `observed_at` records a local read. The decision document and the competent office’s procedures govern goods and services, appeals and time limits. An international application begins with the eligible applicant’s office of origin, which certifies and transmits it to WIPO. A holder can receive formal notices through the Madrid System. eMadrid watchlists, the free Madrid Electronic Alert and GovAPI Bell serve separate monitoring functions. [WIPO application procedure](https://www.wipo.int/en/web/madrid-system/file-your-international-trademark-application) · [Madrid Monitor and electronic alerts](https://www3.wipo.int/madrid/monitor/en/monitor-help.html) · [Madrid System members and procedures](https://www.wipo.int/en/web/madrid-system/members/index)

The supported public action codes come from WIPO’s Madrid transaction glossary. WIPO uses distinct records for an office of origin notifying cessation of effect of the basic mark, such as a `CBN` transaction. Such an entry cannot be substituted for an action by the selected designated office. [WIPO Madrid glossary](https://www3.wipo.int/madrid/monitor/en/) · [Madrid legal texts](https://www.wipo.int/en/web/madrid-system/legal_texts/index)

| Code | Published WIPO action |
| --- | --- |
| `GP18N` | Statement of grant of protection |
| `GPN` | Grant of protection |
| `GPON` | Grant subject to opposition |
| `ISN` | Examination complete, opposition or observations still possible |
| `RFNP` | Partial refusal of protection |
| `RFNT` | Total refusal of protection |
| `R18NP` | Partial grant following a provisional refusal |
| `R18NT` | Confirmation of total refusal |
| `R18NV` | Full grant following a provisional refusal |
| `INNP` | Partial invalidation |
| `INNT` | Total invalidation |
| `FDNP` | Further statement specifying protected goods and services |
| `FDNT` | Further statement refusing protection for all goods and services |
| `FDNV` | Further statement granting protection for all goods and services |
| `FINT` | Final statement refusing protection for all goods and services |
| `FINV` | Final statement granting protection for all goods and services |
| `FINCD` | Final decision confirming a disclaimer |
| `FINO` | Other final decision recorded |

## When a holder finds an error

1. Compare the receipt or notice, the International Register and the underlying designated-office decision for the same registration and office. Keep the original documents, dates and the entry you believe needs correcting. Confirm with the designated office or representative if an appeal, response or other national procedure is involved. [Official member information](https://www.wipo.int/en/web/madrid-system/members/index)
2. For a correctable error in the International Register, an authorized holder can select the asset in its eMadrid workbench and choose **Correction**. WIPO publishes eligibility and timing by the source and effect of the error. It describes different rules for WIPO errors, office errors affecting rights, and minor office spelling errors. The service is free. The operator should review the request before submitting because it cannot subsequently be changed or withdrawn. [WIPO guidance and correction procedure](https://www.wipo.int/en/web/madrid-system/how_to/manage/correction) · [Regulations, Rule 28](https://www.wipo.int/en/web/madrid-system/legal_texts/index)
3. The holder or representative keeps the acknowledgement and checks any subsequent official entry or communication. A case requiring a real holder, filing, response, formal delivery or correction is recorded in the country’s human-test queue. [Deferred operator checks](../project/HUMAN_TEST_QUEUE.md)

## Free services, public code and data rights

| Option | Access, cost and scope | Source and licence evidence |
| --- | --- | --- |
| WIPO Find and monitor, Madrid Monitor and Electronic Alert | WIPO offers public search and a free alert for selected international registrations. A watchlist and notifications about the official mark are useful to a holder without running GovAPI. An account is required for some personalized features. | WIPO publishes the service terms. A downloadable public server implementation was unconfirmed. [WIPO help](https://www3.wipo.int/madrid/monitor/en/monitor-help.html) · [Terms of use](https://www3.wipo.int/madrid/monitor/en/terms.jsp) |
| WIPO update files and full XML backfile | The published download instructions provide access to dated updates. WIPO lists the complete Madrid XML backfile at CHF 30,000. The separate sale conditions specify the purchaser’s permitted internal use and use of individual extracts. | The free public search terms prohibit automated querying and bulk acquisition there. WIPO imposes separate conditions on resale, redistribution and commercial use of personal data. Customers can consult WIPO before redistributing data or offering a hosted product. The examples here use local operator-held files. [WIPO download and price](https://www.wipo.int/en/web/madrid-system/monitor/download) · [Official sale conditions](https://www.wipo.int/documents/d/madrid-system/docs-en-madrid-system-data-general-conditions-sale.pdf) · [Search terms](https://www3.wipo.int/madrid/monitor/en/terms.jsp) |
| Community trademark-management client | A public repository contains a WIPO integration and describes synchronization and notifications. The inspected snapshot had visible source and no identified licence grant. Public deployment, an approved provider API, and equivalent office-action coverage were unconfirmed. | [Repository and file tree](https://github.com/dandreevmos-crypto/trademark-system/tree/67b18d14fcea94c2480bd2be1d488ab03d879056) |
| CompuMark International Trademark Watching | Clarivate markets a commercial monitoring service to brand owners and counsel. Its watching product is an alternative for organizations looking for trademark monitoring. A public implementation and list price were unconfirmed. | [Clarivate product](https://clarivate.com/intellectual-property/compumark/trademark-monitoring/international-trademark-watch/) |
| GovAPI Core and Bell | The local reader, read-only MCP and Bell software are available under Apache-2.0. Operators supply their own source material. Country mappings, source ZIPs, registrations, notices and contact data stay local. | [Core licence](../../LICENSE) · [Bell licence](https://github.com/yellow444/govapi-bell/blob/main/LICENSE) |

## Covered designated offices

The following individual offices had qualifying records in WIPO’s 27 November 2026 update. The codes in the last column were present on the privately selected registration for that office in this edition. The 101 selected registration-and-office pairs returned 332 recorded actions across 13 of the reader’s 18 supported action types. Other registrations and editions can contain different actions. An entry here establishes a WIPO publication route for a specific designation. Availability of a national filing API, TEST facility or domestic notification channel requires separate evidence. [WIPO update files](https://www.wipo.int/en/web/madrid-system/monitor/download)

The integration check read all 101 selections through the running Core HTTP interface, observed them with the Bell CLI, and repeated the same reads. The repeat produced identical Bell exports. After a Core restart, all 101 archives were readable. A separate set of 18 selected cases returned all 18 action labels through the same status interface. The case numbers, source records and archive files stay with the operator.

| Designated office | Core code | Action codes on the selected registration |
| --- | --- | --- |
| Albania | `al` | `R18NV`, `RFNT` |
| Algeria | `dz` | `R18NV`, `RFNP` |
| Antigua and Barbuda | `ag` | `R18NV`, `RFNT` |
| Armenia | `am` | `R18NT`, `R18NV`, `RFNT` |
| Australia | `au` | `INNT`, `ISN`, `R18NP`, `RFNT` |
| Austria | `at` | `FINT`, `RFNT` |
| Azerbaijan | `az` | `R18NT`, `RFNP`, `RFNT` |
| Bahrain | `bh` | `R18NP`, `RFNP` |
| Belarus | `by` | `R18NP`, `R18NT`, `RFNP`, `RFNT` |
| Belize | `bz` | `R18NP`, `RFNT` |
| Bhutan | `bt` | `R18NT`, `RFNT` |
| Bosnia and Herzegovina | `ba` | `R18NV`, `RFNT` |
| Botswana | `bw` | `GP18N`, `ISN` |
| Brazil | `br` | `R18NP`, `RFNT` |
| Brunei Darussalam | `bn` | `R18NV`, `RFNT` |
| Bulgaria | `bg` | `FINT`, `GP18N`, `ISN`, `RFNT` |
| Cabo Verde | `cv` | `RFNP` |
| Cambodia | `kh` | `R18NV`, `RFNT` |
| Canada | `ca` | `R18NP`, `R18NT`, `RFNT` |
| Chile | `cl` | `R18NP`, `RFNP` |
| China | `cn` | `FDNP`, `R18NP`, `RFNP` |
| Colombia | `co` | `R18NP`, `R18NT`, `RFNP`, `RFNT` |
| Croatia | `hr` | `R18NV`, `RFNP` |
| Cuba | `cu` | `FINO`, `RFNT` |
| Cyprus | `cy` | `R18NP`, `RFNP` |
| Czech Republic | `cz` | `GP18N`, `R18NT`, `RFNT` |
| Democratic People’s Republic of Korea | `kp` | `R18NT`, `RFNP`, `RFNT` |
| Denmark | `dk` | `GP18N`, `ISN`, `RFNT` |
| Egypt | `eg` | `R18NP`, `RFNP` |
| Estonia | `ee` | `R18NP`, `RFNP` |
| Finland | `fi` | `R18NP`, `R18NT`, `RFNP`, `RFNT` |
| France | `fr` | `R18NP`, `RFNP` |
| Georgia | `ge` | `INNT`, `ISN`, `R18NT`, `R18NV`, `RFNT` |
| Germany | `de` | `R18NT`, `R18NV`, `RFNP`, `RFNT` |
| Greece | `gr` | `GP18N`, `R18NT`, `RFNT` |
| Hungary | `hu` | `FINT`, `GPON`, `RFNT` |
| Iceland | `is` | `FINT`, `RFNT` |
| India | `in` | `INNT`, `RFNT` |
| Indonesia | `id` | `R18NP`, `RFNP` |
| Iran (Islamic Republic of) | `ir` | `R18NV`, `RFNP` |
| Ireland | `ie` | `GP18N`, `GPON`, `ISN` |
| Israel | `il` | `ISN`, `R18NP`, `RFNP`, `RFNT` |
| Italy | `it` | `R18NV`, `RFNT` |
| Jamaica | `jm` | `R18NV`, `RFNT` |
| Japan | `jp` | `FINT`, `R18NT`, `RFNT` |
| Kazakhstan | `kz` | `R18NV`, `RFNT` |
| Kenya | `ke` | `GP18N` |
| Kyrgyzstan | `kg` | `R18NT`, `RFNP`, `RFNT` |
| Lao People’s Democratic Republic | `la` | `R18NV`, `RFNT` |
| Latvia | `lv` | `GP18N`, `R18NP`, `RFNT` |
| Liechtenstein | `li` | `R18NP`, `RFNP` |
| Lithuania | `lt` | `GP18N`, `R18NP`, `RFNP` |
| Madagascar | `mg` | `GP18N`, `RFNP` |
| Malawi | `mw` | `GP18N` |
| Malaysia | `my` | `R18NP`, `RFNP` |
| Mauritius | `mu` | `R18NV`, `RFNT` |
| Mexico | `mx` | `R18NP`, `RFNP`, `RFNT` |
| Monaco | `mc` | `R18NT`, `RFNT` |
| Mongolia | `mn` | `GP18N`, `R18NV`, `RFNT` |
| Montenegro | `me` | `R18NV`, `RFNT` |
| Morocco | `ma` | `R18NT`, `RFNT` |
| Mozambique | `mz` | `RFNT` |
| Namibia | `na` | `ISN`, `RFNT` |
| New Zealand | `nz` | `GP18N`, `ISN`, `R18NP`, `RFNP` |
| North Macedonia | `mk` | `R18NV`, `RFNT` |
| Norway | `no` | `R18NV`, `RFNP`, `RFNT` |
| Oman | `om` | `R18NV`, `RFNT` |
| Pakistan | `pk` | `R18NT`, `RFNT` |
| Philippines | `ph` | `GP18N`, `INNT`, `R18NT`, `RFNT` |
| Poland | `pl` | `GP18N`, `RFNT` |
| Portugal | `pt` | `R18NT`, `R18NV`, `RFNP`, `RFNT` |
| Qatar | `qa` | `GP18N` |
| Republic of Korea | `kr` | `FINT`, `R18NT`, `RFNT` |
| Republic of Moldova | `md` | `R18NP`, `R18NT`, `RFNP`, `RFNT` |
| Romania | `ro` | `GP18N`, `ISN`, `R18NT`, `RFNT` |
| Russian Federation | `ru` | `R18NP`, `R18NT`, `RFNP`, `RFNT` |
| Rwanda | `rw` | `R18NV`, `RFNP` |
| Samoa | `ws` | `GP18N` |
| San Marino | `sm` | `GP18N` |
| Sao Tome and Principe | `st` | `GP18N` |
| Serbia | `rs` | `FINO`, `RFNP` |
| Singapore | `sg` | `GP18N`, `ISN`, `R18NP`, `RFNP` |
| Slovakia | `sk` | `GP18N`, `R18NT`, `RFNT` |
| Slovenia | `si` | `GP18N`, `R18NT`, `RFNP` |
| Spain | `es` | `GP18N`, `R18NV`, `RFNT` |
| Sweden | `se` | `R18NT`, `R18NV`, `RFNT` |
| Switzerland | `ch` | `R18NP`, `R18NT`, `RFNP`, `RFNT` |
| Syrian Arab Republic | `sy` | `GP18N`, `ISN`, `RFNT` |
| Tajikistan | `tj` | `R18NP`, `R18NT`, `RFNP`, `RFNT` |
| Thailand | `th` | `FDNP`, `R18NP`, `RFNT` |
| Trinidad and Tobago | `tt` | `R18NV`, `RFNT` |
| Tunisia | `tn` | `R18NV`, `RFNP` |
| Turkmenistan | `tm` | `GP18N`, `R18NT`, `RFNP` |
| Türkiye | `tr` | `GP18N`, `ISN`, `R18NT`, `RFNT` |
| Ukraine | `ua` | `R18NP`, `R18NV`, `RFNP`, `RFNT` |
| United Arab Emirates | `ae` | `R18NV`, `RFNP` |
| United Kingdom of Great Britain and Northern Ireland | `gb` | `GP18N`, `GPN`, `INNT` |
| United States of America | `us` | `FDNP`, `FINO`, `INNT`, `ISN`, `R18NP`, `RFNT` |
| Uzbekistan | `uz` | `R18NP`, `R18NT`, `RFNP`, `RFNT` |
| Viet Nam | `vn` | `R18NP`, `RFNP` |
| Zimbabwe | `zw` | `ISN` |
