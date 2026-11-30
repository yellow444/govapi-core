# Netherlands · Municipal case status in Open Zaak

Dutch municipalities can use Open Zaak to store and serve cases through the VNG ZGW API standard. Each operator configures its own deployment and application permissions. The GovAPI plugin reads one case's current status, including the catalog label used by the municipality and the time the status took effect. [Open Zaak](https://openzaak.org/en/using-openzaak/) · [ZGW case APIs](https://open-zaak.readthedocs.io/en/latest/api/index.html)

## Read a synthetic municipal case

1. Ask your municipal or service-provider administrator for an authorized test deployment and one synthetic case. This adapter supports Open Zaak deployments with the Zaken and Catalogi APIs on the same HTTPS origin at `/zaken/api/v1/` and `/catalogi/api/v1/`. Ask for `zaken.lezen` restricted to the case type and confidentiality level you need, and `catalogi.lezen` for its status type. [Authorization configuration](https://open-zaak.readthedocs.io/en/latest/installation/config/openzaak_config.html) · [API specifications](https://open-zaak.readthedocs.io/en/latest/api/index.html)
2. Set `GOVAPI_NL_STATUS_ORIGIN` to that deployment's HTTPS origin and `GOVAPI_NL_STATUS_TOKEN` to the application token issued or generated under its registered credentials. Use a DNS hostname and omit API paths. When the token expires, restart Core with a fresh token. [Admin configuration and token generation](https://open-zaak.readthedocs.io/en/latest/installation/config/openzaak_config.html)
3. Map a neutral alias to the case UUID under `nl` in a JSON status configuration file outside the checkout. Start Core with `--plugin plugins/nl.json --status-config <absolute-local-file>`. Select **Netherlands**, choose the alias and click **Check status**. [Core setup](../../../README.md#read-authorized-provider-status)
4. Core reads the selected case, follows its current `status` reference and checks that the status belongs to the same case. It resolves the status type against the same case type and displays its `omschrijving`. A null status gives **No current status**. The timestamp comes from `datumStatusGezet`. Reading individual resources avoids scanning paginated lists and disclosing an unrelated case. Credentials stay on the configured origin. [Zaken schema](https://github.com/open-zaak/open-zaak/blob/main/src/openzaak/components/zaken/openapi.yaml) · [Catalogi schema](https://github.com/open-zaak/open-zaak/blob/main/src/openzaak/components/catalogi/openapi.yaml)

## Existing free software

Open Zaak publishes the case-management backend. Open Inwoner publishes a citizen-facing municipal portal that already integrates with Open Zaak. Both projects publish their source under the EUPL. [Open Zaak source](https://github.com/open-zaak/open-zaak) · [Open Inwoner source](https://github.com/maykinmedia/open-inwoner)

## Import a municipal case notification

An organization with an authorized VNG Notificaties subscriber can import one saved status-creation webhook into Bell. Its existing receiver must authenticate the delivery according to the subscription. Copy the received JSON body from that trusted system into local protected storage. The notification identifies the changed resource. The existing Core lookup reads the case's current status when needed. Municipalities already use the open-source Open Notificaties router. [VNG notification fields and example](https://vng-realisatie.github.io/gemma-zaken/themas/achtergronddocumentatie/notificaties) · [Open Notificaties source](https://github.com/open-zaak/open-notificaties)

1. Outside the repositories, store a mapping such as `{"country":"nl","organization":"sample-office","environment":"test","references":{"my-case":{"case_url":"<expected HTTPS URL for the municipal case>"}}}`. Use the environment of your authorized receiver.
2. From Bell, run `python receipt_snapshot.py --config "<mapping.json>" --reference my-case --input "<received.json>" | python bell.py --input - --db "<nl.sqlite>" --output "<nl.json>"`. Bell requires the `zaken` channel, resource `status`, action `create`, the expected case URL, a status URL on the same service and a provider timestamp with time zone.
3. Start Core with `--plugin plugins/nl.json --bell-feed "<nl.json>"` and select **Notifications**. A bot can call `list_notifications(country="nl", reference="my-case")`. Bell records **Case status created** at the provider's event time. Copies for the same alias and instant count once. Reopen the original municipal record for the actual status or a full audit history.

## Verification

The Core route was exercised with synthetic fixtures, including a case with no status, cross-case links and a redirect. A live read requires an authorized deployment, a token and a corresponding synthetic case. External catalogs on another origin require a separate integration.

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
