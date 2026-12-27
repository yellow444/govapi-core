# Bosnia and Herzegovina · e-Nabavke procurement

The Public Procurement Agency publishes award notices, termination notices and lot contracts without login. [Agency announcement](https://www.javnenabavke.gov.ba/hr-ba/news/378/novi-javni-dio-portala-e-nabave-i-otvoreni-podaci-u-javnim-nabavama) · [OpenAPI](https://open.ejn.gov.ba/docs/index.html)

Run `python serve.py --plugin plugins/ba.json` and choose **public-example** for a recent award notice. For a fixed record, save a JSON file outside the checkout and pass its absolute path with `--status-config`.

```json
{"ba":{"my-award":"187569","my-termination":"termination:37310","my-contract":"contract:1039716"}}
```

Use the record ID from the relevant resource. A bare ID selects an award. For a one-time notice lookup you can also use its complete number, such as `269-7-1-121-5-110/26` or `termination:16475-1-1-91-4-177/26`. Bell requires a fixed numeric record ID. A procedure ID identifies a different resource.

Select the alias in Core or call `get_provider_status(country="ba", alias="my-termination")` through [local MCP](../../../MCP.md). Notices include publication time, procedure ID and notice number. Contracts include the recorded date, value and IDs of the authority and supplier group. The response supplies no currency or execution status. Times are UTC. A termination notice does not explain the reason.

## Watch a record

Run Bell against the running Core instance. Keep a separate database and export per alias.

```sh
python bell.py --public-case ba --reference my-termination --organization office --environment prod --db /private/termination.sqlite --output /private/termination.json
```

The first successful read establishes a baseline. Repeat the command to record changes in the returned fields, including the full update timestamp. An update timestamp alone does not establish what changed. A failed read leaves the last observation intact. Restart Core with the same configuration and `--bell-feed /private/termination.json` to read the archive with `list_notifications(country="ba", reference="my-termination")`.

The three example records were checked on December 27, 2026. Repeating each check added no duplicate. [Agency contract](https://open.ejn.gov.ba/docs/v1/swagger.json) · [Regional comparison](../BALKAN_PROCUREMENT.md)
