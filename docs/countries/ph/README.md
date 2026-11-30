# Philippines · Follow a procurement opinion, merger decision or TEST invoice

Taxpayer operators can also check one previously submitted synthetic certification invoice. [BIR EIS certification guide](EIS_CERTIFICATION.md)

When a bid team cites an earlier Government Procurement Policy Board opinion, its procurement officer can check how the Board currently labels that opinion. The GPPB Technical Support Office publishes answers to requests for guidance in its Non-Policy Matter (NPM) register. Anyone can read a published entry without an account or a fee, including suppliers and public-sector procurement staff. The agency handling the procurement retains responsibility for decisions on an actual dispute. [GPPB opinion register](https://www.gppb.gov.ph/non-policy-matter/) · [GPPB Circular 06-2013](https://www.gppb.gov.ph/wp-content/uploads/2023/05/GPPB-Circular-No.-06-2013.pdf)

1. Find the NPM opinion cited in your procurement paperwork. Copy its three-digit number, hyphen and four-digit year from the first column of the register.
2. Save this mapping as UTF-8 JSON **outside the checkout**. Replace the placeholder with the number you copied.

   ```json
   {"ph":{"my-opinion":"<NNN-YYYY>"}}
   ```

3. From the Core checkout, run `python serve.py --plugin plugins/ph.json --status-config "<local mapping.json>"`. Open the displayed local URL and select **Philippines → my-opinion → Check status**. A bot connected to that instance can call `get_provider_status(country="ph", alias="my-opinion")`.
4. Read the result alongside the **Remarks** column. **Opinion marked applicable** means the register says “Applicable”. **Opinion marked not applicable** means the register explicitly marks it as such. **Opinion listed with remarks** directs you to the full qualification. **Opinion listed without an applicability remark** means the Board has published the entry and left the field blank. Open the Board's linked opinion for its reasoning and the circumstances it addresses.

Each lookup reads the Board's register, requires exactly one opinion with that number under the expected column headings, and returns the normalized label. Core omits titles, requesting agencies, names, opinion numbers and full remarks. No date accompanies this result. The public register describes published opinions. Filing a question, determining whether it is pending and receiving a reply addressed to the applicant are separate operations.

On 30 November 2026, three distinct official entries returned the applicable, not applicable and blank-remark results through Core HTTP. A separate local MCP stdio client read the same “not applicable” result for its configured alias.

The GPPB already supplies the public register. Its page did not identify an open-source repository or a dataset-specific reuse licence. BetterGov.ph separately publishes open-source Philippine civic data services, including free access to historical PhilGEPS tenders and awards. Those are separate procurement records. [GPPB-TSO](https://www.gppb.gov.ph/non-policy-matter/) · [BetterGov data portal](https://data.bettergov.ph/) · [BetterGov source organization](https://github.com/bettergovph)

## Other Philippine routes

| Official service | Access and next usable evidence |
| --- | --- |
| [Quezon City building permits](https://quezoncity.gov.ph/departments/department-of-the-building-official/) | The department offers an application status generator. Its [2026 Citizen's Charter](https://quezoncity.gov.ph/wp-content/uploads/2020/09/DBO-CITIZEN-CHARTER_2026-1.pdf) directs an applicant to sign into QC e-Services and enter their application number. An operator-owned case and a supported export would enable a separate owner-only pilot. |
| [DENR environmental certificates](https://eiais.emb.gov.ph/internal/public/approved.aspx) | The Environmental Management Bureau publishes a search for environmental compliance and non-coverage applications by reference. This host could not establish a connection to the official service. A result carrying both an exact reference and the authority's published state is needed. |
| [PhilGEPS supplier award notices](https://notices.philgeps.gov.ph/geps/helppages/supplier/awards/help_AwardNoticeSearchUI.htm) | The portal documents individual awards and linked bid records. Requests to the notices site and open-data host returned HTTP 403 locally. The BetterGov data portal already offers a historical, attributed derivative. |
| [SEC company registration](https://esparc.sec.gov.ph/application/selection) | SEC says regular-processing applicants receive review status at the email address on their application. The portal returned 403 locally. An authorized applicant's saved notification and its exact application reference could support a separate local reader. |
| [IPOPHL Gazette and registers](https://www.ipophil.gov.ph/reference/notice-of-publication/) | IPOPHL publishes patent and trademark notices. Its Gazette landing host returned 403 and the linked public patent search returned 500 locally. Publication is a distinct milestone from grant or registration. [IPOPHL report to WIPO](https://confluence.wipo.int/confluence/spaces/ATR/pages/1772814695/CWS%2BATR%2BPI%2B2025%2BPH) |
| [Senate legislative records](https://ldr.senate.gov.ph/), [Supreme Court E-Library](https://elibrary.judiciary.gov.ph/) and [Official Gazette](https://www.officialgazette.gov.ph/) | All three returned 403 to the local client. A public bill stage, a published court decision and promulgated text each require their own reference and record semantics. |
| [Bangko Sentral regulatory sandbox](https://www.bsp.gov.ph/Regulations/Issuances/2022/1153.pdf) | BSP's circular sets entry and assessment requirements for regulated financial experiments. This route requires an eligible participant and an application. The circular documents neither a public case status feed nor anonymous TEST credentials. |


## Use a saved GPPB register

When GPPB interrupts a download, save the complete official HTML from the linked opinion register outside Git. Name it `gppb-YYYY-MM-DD.html` using the day you obtained it. Set `GOVAPI_PH_GPPB_SNAPSHOT` to the absolute path and restart Core. Core and MCP then report the operator-recorded retrieval date and the saved source. The operator controls this editable file. Clear the setting to resume live lookup. Bell requires a live lookup to record a new observation.

## Follow a decision or opinion in Bell

The Philippines plugin also reads [PCC merger decisions](MERGER_DECISIONS.md). Give each GPPB or PCC record a distinct local alias. Start Core with the Philippines plugin and your external mapping. While Core is running, run this command from Bell for an opinion named `my-opinion`.

```powershell
python bell.py --public-case ph --reference my-opinion --environment prod --organization my-office --db "<archive.sqlite>" --output "<feed.json>"
```

Restart Core with the same mapping and `--bell-feed "<feed.json>"`. Use the Philippines notifications pane or ask your bot for `list_notifications(country="ph", reference="my-opinion")`. For a merger decision, substitute its alias in both places. The observation time comes from Bell. The separate PCC status lookup returns the date the Commission gives for its decision.
