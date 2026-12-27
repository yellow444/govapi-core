# Belgium · Follow a planning application in Brussels

The Brussels-Capital Region publishes French-language planning application records in OpenPermits. Core reads one regional urban planning application of type `PU`. Anyone with its public regional reference can use this route without an account. Urban.brussels and Brussels Environment use the Nova system and publish selected data through OpenPermits. Other Belgian regions have separate planning services. [OpenPermits](https://openpermits.brussels/fr) · [How the regional platform works](https://openpermits.brussels/fr/about)

## Read an application

1. Open the published planning record. Copy **Référence régionale**, including the first number, the literal `PU` and the final number. Preserve leading zeros. A municipal reference, postcode or address identifies a different field.
2. Save an external UTF-8 mapping such as `{"be":{"my-permit":"<district>/PU/<dossier>"}}`. Replace the two bracketed values locally and keep the mapping outside both repositories.
3. From Core run `python serve.py --plugin plugins/be.json --status-config "<mapping.json>"`. Choose **Belgium → my-permit → Check status**. A connected bot can call `get_provider_status(country="be", alias="my-permit")`.
4. Core returns the published French status. **Instruction** means under review, **Octroyé** means granted, **Refusé** means refused, and **Recours** means an appeal. If the record includes **Décision (notification)**, `notification_date` gives the calendar date of the decision notification in YYYY-MM-DD format. A case under review may have no notification date. A date on this public page does not establish when a particular person received notice.

The reader checks the canonical case URL and the regional reference displayed on the page. It selects the labelled status and the date of notification. Addresses, applicants, documents and record identifiers stay out of the bot response. A new status or a change that prevents reliable matching produces an unavailable result.

## Watch changes locally

Use a separate archive for each alias. With Core running, run Bell on a schedule.

```sh
python bell.py --db /private/permit.sqlite --public-case be --reference my-permit --organization office --environment prod --output /private/permit.json
```

Add `--bell-feed /private/permit.json` to Core and call `list_notifications(country="be", reference="my-permit")`. Bell stores the first observation and changes to either the status or the notification date, including removal of a date. The observation time comes from the local clock. OpenPermits recommends WFS for automated access. This reader still uses the individual public record. [Publisher guidance](https://openpermits.brussels/llms.txt)

## Filing, alerts and existing alternatives

MyPermit Urban provides the official electronic filing workflow. OpenPermits already provides free public case search and weekly email alerts for public inquiries in a chosen area. The publisher states its application source is public. A source repository and reuse licence for that application have not been independently confirmed. [MyPermit Urban](https://mypermit.urban.brussels/) · [OpenPermits email alerts](https://openpermits.brussels/fr/email) · [Publisher's open-source statement](https://openpermits.brussels/fr/about)

For integrations requiring a GIS feed, the publisher links the Nova `PlanningPermits` WFS layer from its technical overview. The GovAPI connector uses the published individual HTML record. The WFS endpoint reset the connection from the pilot host. The case lookup sends no application and does not subscribe anyone to alerts. [Technical overview and WFS links](https://openpermits.brussels/fr/about) · [Regional privacy notice](https://openpermits.brussels/fr/legal)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
