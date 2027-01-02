# Bosnia and Herzegovina · e-Nabavke procurement

The Public Procurement Agency publishes award notices, termination notices and lot contracts without login. [Agency announcement](https://www.javnenabavke.gov.ba/hr-ba/news/378/novi-javni-dio-portala-e-nabave-i-otvoreni-podaci-u-javnim-nabavama) · [OpenAPI](https://open.ejn.gov.ba/docs/index.html)

Run `python serve.py --plugin plugins/ba.json` and choose **public-example** for a recent award notice. For a fixed record, save a JSON file outside the checkout and pass its absolute path with `--status-config`.

```json
{"ba":{"my-lots":"lots:2797208","my-procedure":"procedure:2797208","my-award":"187569","my-termination":"termination:37310","my-contract":"contract:1039716"}}
```

Use the record ID from the relevant resource. A bare ID selects an award. For a one-time notice lookup you can also use its complete number, such as `269-7-1-121-5-110/26` or `termination:16475-1-1-91-4-177/26`. Bell requires a fixed numeric record ID. A procedure ID identifies a different resource.

Select the alias in Core or call `get_provider_status(country="ba", alias="my-termination")` through [local MCP](../../../MCP.md). Notices include publication time, procedure ID and notice number. Contracts include the recorded date, value and IDs of the authority and supplier group. The response supplies no currency or execution status. Times are UTC. A termination notice does not explain the reason.

## Read lots by procedure ID

Call `get_provider_status(country="ba", alias="my-lots")`. Core reads `LotsBase` by `ProcedureId`, matches `LotCpvCodeLinks` by lot ID and resolves codes through `CpvCodesBase`. Each row includes the lot ID, number, status, estimated value as a decimal string, submission deadline, bid opening, documentation deadline, complaint flag and CPV codes with their main code flags. Times are UTC. A null value means the source left the field empty.

Core reads `LotSubcriterionsBase` by lot ID. Each row has a `criteria` list sorted by criterion ID. Entries contain `criterion_id`, `type`, `value_unit_type` and `share` as a decimal percentage string. An empty list means no criteria were returned. Older Bell observations omit the field.

Core returns numbered lots in `lots` and rows without a number in `unnumbered_rows`. For 2797208 and 2767307 the unnumbered row carries the total estimate. Keep it separate when summing the numbered lots. For 2003969 the sole row has no number and carries both criteria.

| Procedure | Lots | Main CPV codes | Evaluation weights |
| --- | --- | --- | --- |
| 2797208 | 1 and 2 awarded | 30192000-1 and 30199130-0 | Price 100% |
| 2767307 | 1 and 4 awarded, 2 and 3 terminated | 35811200-4 on all four | Price 100% |
| 2003969 | Unnumbered lot 2366171 | 33000000-0 | Price 80%, delivery 20% |

Use a separate Bell database and export for `my-lots`. Bell compares both sets of rows by ID, including changes to the main code flag and criteria. Reordering alone does not create an observation. Core requires complete pages of up to 100 rows per resource.

## Read a procedure

Call `get_provider_status(country="ba", alias="my-procedure")`. Core reads `ProceduresBase` by ID and matches the procurement, award and termination notices by `ProcedureId`. The response includes `procedure_status`, `procurement_notice_id`, `submission_deadline`, `bid_opening` and `outcome_notices`. Times are UTC. A null time means the source left that field empty.

Core requires one procurement notice and complete results of up to 100 notices per outcome type. An empty outcome list means neither register returned a match. Each outcome retains its kind, ID, number, publication time and last update. A single procedure can have both kinds.

| Procedure | Status | Submission deadline (UTC) | Opening (UTC) | Published outcomes |
| --- | --- | --- | --- | --- |
| 2797208 | PostAnnounced | 2026-11-17 09:00 | 2026-11-17 09:30 | Award 187569 |
| 2767307 | PostAnnounced | 2026-11-03 13:00 | 2026-11-03 14:00 | Termination 37310 and award 187561 |

## Watch a record

Run Bell against the running Core instance. Keep a separate database and export per alias.

```sh
python bell.py --public-case ba --reference my-termination --organization office --environment prod --db /private/termination.sqlite --output /private/termination.json
```

The first successful read establishes a baseline. Repeat the command to record changes in the returned fields, including the full update timestamp. An update timestamp alone does not establish what changed. A failed read leaves the last observation intact. Restart Core with the same configuration and `--bell-feed /private/termination.json` to read the archive with `list_notifications(country="ba", reference="my-termination")`.

For a procedure, use `my-procedure` and a separate database and export. Bell compares the procedure status, update time, procurement notice ID, both bid times and all outcome notices. Each history entry contains the full snapshot. [Agency contract](https://open.ejn.gov.ba/docs/v1/swagger.json) · [Regional comparison](../BALKAN_PROCUREMENT.md)
