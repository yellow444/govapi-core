# Netherlands · Municipal case status in Open Zaak

Dutch municipalities can use Open Zaak to store and serve cases through the VNG ZGW API standard. Each operator configures its own deployment and application permissions. The GovAPI plugin reads one case's current status, including the catalog label used by the municipality and the time the status took effect. [Open Zaak](https://openzaak.org/en/using-openzaak/) · [ZGW case APIs](https://open-zaak.readthedocs.io/en/latest/api/index.html)

## Read a synthetic municipal case

1. Ask your municipal or service-provider administrator for an authorized test deployment and one synthetic case. This adapter supports Open Zaak deployments with the Zaken and Catalogi APIs on the same HTTPS origin at `/zaken/api/v1/` and `/catalogi/api/v1/`. Ask for `zaken.lezen` restricted to the case type and confidentiality level you need, and `catalogi.lezen` for its status type. [Authorization configuration](https://open-zaak.readthedocs.io/en/latest/installation/config/openzaak_config.html) · [API specifications](https://open-zaak.readthedocs.io/en/latest/api/index.html)
2. Set `GOVAPI_NL_STATUS_ORIGIN` to that deployment's HTTPS origin and `GOVAPI_NL_STATUS_TOKEN` to the application token issued or generated under its registered credentials. Use a DNS hostname and omit API paths. When the token expires, restart Core with a fresh token. [Admin configuration and token generation](https://open-zaak.readthedocs.io/en/latest/installation/config/openzaak_config.html)
3. Map a neutral alias to the case UUID under `nl` in a JSON status configuration file outside the checkout. Start Core with `--plugin plugins/nl.json --status-config <absolute-local-file>`. Select **Netherlands**, choose the alias and click **Check status**. [Core setup](../../../README.md#read-authorized-provider-status)
4. Core reads the selected case, follows its current `status` reference and checks that the status belongs to the same case. It resolves the status type against the same case type and displays its `omschrijving`. A null status gives **No current status**. The timestamp comes from `datumStatusGezet`. Reading individual resources avoids scanning paginated lists and disclosing an unrelated case. Credentials stay on the configured origin. [Zaken schema](https://github.com/open-zaak/open-zaak/blob/main/src/openzaak/components/zaken/openapi.yaml) · [Catalogi schema](https://github.com/open-zaak/open-zaak/blob/main/src/openzaak/components/catalogi/openapi.yaml)

## Existing free software

Open Zaak publishes the case-management backend. Open Inwoner publishes a citizen-facing municipal portal that already integrates with Open Zaak. Both projects publish their source under the EUPL. [Open Zaak source](https://github.com/open-zaak/open-zaak) · [Open Inwoner source](https://github.com/maykinmedia/open-inwoner)

## Verification

The Core route was exercised with synthetic fixtures, including a case with no status, cross-case links and a redirect. A live read requires an authorized deployment, a token and a corresponding synthetic case. External catalogs on another origin require a separate integration.
