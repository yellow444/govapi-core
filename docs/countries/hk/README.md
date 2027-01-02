# Hong Kong · Read a published planning application decision

The Town Planning Board publishes quarterly XML reports on applications considered by the Board and its planning committees. The reports identify each application, its statutory section, decision and calendar date. A resident, business or bot can use the same public source without an account. [Town Planning Board dataset on DATA.GOV.HK](https://data.gov.hk/en-data/dataset/tpd-tpb1-planning-applications-considered-by-the-tpb) · [Board data specification](https://www.ozp.tpb.gov.hk/api/AppStatistic/DataSpec)

## Read one decision in Core

1. Find the exact case number, section and quarter of consideration in the Board's application search or papers. Choose `S16` for a section 16 application, `S17` for a review or `S12A` for a plan amendment application. A section 16 decision and a subsequent section 17 review are separate records. [Application search](https://www.tpb.gov.hk/en/application-search.html)
2. Outside the Core checkout, create a private UTF-8 mapping file. Replace the bracketed value with the original application number, including its slashes. Use a neutral alias. The quarter refers to the decision date.

   ```json
   {"hk":{"my-planning-case":"2026-Q2|S16|<exact application number>"}}
   ```

3. From Core, run `python serve.py --plugin plugins/hk.json --status-config "<mapping.json>"`. Open Hong Kong, select the alias and choose **Check status**. The service downloads one published quarterly XML file and returns the matched decision, its date and the data credit. Only the year and quarter are sent to the Board. [Example quarterly data resource](https://data.gov.hk/en-data/dataset/tpd-tpb1-planning-applications-considered-by-the-tpb/resource/0321fcb8-e62b-4abb-8448-0c2d93490694)
4. A local MCP client can call `get_provider_status(country="hk", alias="my-planning-case")`. The response includes the English outcome in `status` and an ISO calendar date in `decision_date`. The `source` field credits the Board and DATA.GOV.HK. [MCP setup](../../../MCP.md)

An application can appear more than once in a quarter. Core returns the latest dated consideration in the chosen section and quarter. A deferral is a meeting outcome and can be followed by a decision in a later quarter. Conflicting outcomes on the latest matching date, an unknown label or a missing record produce no result. The earlier XML format uses `Decision`; more recent reports use `Decision_ENG`. The date field has no time of day. Check a later quarter or the Board's application search for subsequent action. [Quarterly reports](https://www.tpb.gov.hk/en/resources/open_data/statistical_reports.html)

## Follow an application across quarters

Use an inclusive range in the same private mapping file. The examples below use the Board's 2026 XML reports for [Q1](https://www.ozp.tpb.gov.hk/api/APPStatistic?year=2026&quarter=1&type=xml), [Q2](https://www.ozp.tpb.gov.hk/api/APPStatistic?year=2026&quarter=2&type=xml) and [Q3](https://www.ozp.tpb.gov.hk/api/APPStatistic?year=2026&quarter=3&type=xml).

```json
{"hk":{"my-planning-case":"2026-Q1..2026-Q3|A/K1/273","second-case":"2026-Q1..2026-Q3|A/FSS/304"}}
```

Select one to eight consecutive published quarters from 2019. Core reads S16, S17 and S12A in each report. The status response and local MCP status tool include a chronological `history` of `decision_date`, `section` and `status`. The top level shows the last meeting in that range. For a shared date the order is S16, S17, S12A. A quarter with no matching rows contributes no meetings. An unavailable report, missing section or conflicting outcome for the same date and section stops the lookup.

* A/K1/273 was deferred on 9 January and rejected on 13 March under S16. The S17 review was deferred on 17 July.
* A/FSS/304 was deferred on 13 March and approved on 8 May under S16.

Use the Bell command below with a separate archive for each alias. Bell records each meeting once and adds a new observation when its published outcome changes. Keep the application and start quarter fixed and extend the end quarter as new reports appear. If a previously recorded meeting disappears, check the reports before continuing. [Board reports](https://www.tpb.gov.hk/en/resources/open_data/statistical_reports.html)

## Watch one quarterly report

Use one archive per alias and keep the quarter, section and application fixed. With Core running, schedule Bell to read the same report.

```sh
python bell.py --db /private/planning.sqlite --public-case hk --reference my-planning-case --organization office --environment prod --output /private/planning.json
```

Add `--bell-feed /private/planning.json` to Core and call `list_notifications(country="hk", reference="my-planning-case")`. Bell stores the first observation and changes to either the latest decision or its date. A correction in this report can change the result. A later quarter or a review under S17 requires a separate alias and archive. Preserve the data credit in the feed.

## Published decisions read through Core and MCP

The second-quarter 2026 XML report contains 276 section 16 records, three section 17 records and eight section 12A records. One fixed application in each section was read through both Core and an independently installed v0.9.0 MCP bridge.

| Section | Decision in that quarter | Decision date |
|---|---|---|
| 16 | Approved/Agreed | 2026-05-08 |
| 17 | Rejected/Not agreed | 2026-04-24 |
| 12A | Deferred | 2026-04-17 |

Data from DATA.GOV.HK, *Planning Applications Considered by the Town Planning Board*. © Town Planning Board, Hong Kong SAR Government. [Published quarterly resource](https://data.gov.hk/en-data/dataset/tpd-tpb1-planning-applications-considered-by-the-tpb/resource/0321fcb8-e62b-4abb-8448-0c2d93490694)

## Rights and existing alternatives

The official application search and quarterly downloads are free. The Town Planning Board owns the intellectual property rights in this dataset. DATA.GOV.HK allows commercial and noncommercial reuse under its terms, including clear acknowledgment of the source and rights holder. Preserve the supplied `source` field when sharing a result. It credits DATA.GOV.HK and the Town Planning Board of the Hong Kong SAR Government. [Dataset and rights holder](https://data.gov.hk/en-data/dataset/tpd-tpb1-planning-applications-considered-by-the-tpb) · [DATA.GOV.HK terms](https://data.gov.hk/en/terms-and-conditions)

A third-party MIT-licensed MCP server already provides access to Hong Kong government open data. Its published source is an alternative for teams that want broader data tools. GovAPI's route matches a specific application under a local alias. [Public MCP source and license](https://github.com/mcp-open-data-hk/mcp-open-data-hk)
