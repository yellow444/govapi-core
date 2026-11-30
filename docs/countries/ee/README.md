# Estonia · Public citizens' initiatives

To follow the same initiative through signature collection and parliamentary processing, configure a fixed local alias and archive when Bell first observes each phase. [Public status observations](../../PUBLIC_STATUS_OBSERVATIONS.md)

Rahvaalgatus is operated by the Estonian Cooperation Assembly in cooperation with the Chancellery of the Riigikogu. Residents use the platform to draft, sign and submit collective initiatives to parliament or local government. Its public API publishes each visible initiative's phase. [Platform and responsibilities](https://sisu.rahvaalgatus.ee/) · [API](https://rahvaalgatus.ee/api)

1. Run `python serve.py --plugin plugins/ee.json`. Select **Estonia**, choose **public-example** and click **Check status**. Core requests one published initiative addressed to parliament and reads its phase. A different record can appear in a later sample.
2. To follow the same record over time, get its public UUID from the catalog, then put `{"ee":{"my-initiative":"<public initiative UUID>"}}` in an external local JSON file. Restart with `--status-config "<file>"` and select **my-initiative**. The single-record read matches the returned UUID to the requested one. Supplying a local mapping replaces the sample alias for that country. [Public API specification](https://github.com/rahvaalgatus/rahvaalgatus/blob/master/openapi.yaml)
3. A bot can call `get_provider_status(country="ee", alias="public-example")` on the default setup or supply its own configured alias. Results describe discussion, signature collection, parliamentary processing, government processing or conclusion. The service exposes separate procedures for actual signatures and submissions.

The GovAPI adapter read the public service directly without credentials. The combined event feed documented by the operator supports ordering and limiting across initiatives. Core returns the phase for the selected initiative. Rahvaalgatus publishes its own implementation and license. [Public source and license](https://github.com/rahvaalgatus/rahvaalgatus) · [Parliament initiative portal](https://rahvaalgatus.ee/parliament)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
