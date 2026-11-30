# Country plugin contract v1

A country plugin is a UTF-8 JSON manifest. Pass one or more `--plugin <file>` arguments to `serve.py` to load selected manifests in argument order, or use `--all-plugins` to load the bundled manifests in filename order. Restart Core to change the manifest set. Plugin IDs must be unique across the loaded files. A rejected manifest or duplicate ID stops startup and reports the file.

## Manifest fields

| Field | Type | Requirement |
|---|---|---|
| `schema` | Integer | Exactly `1`. JSON booleans, decimal values, strings, and other versions are rejected. |
| `id` | String | Matches `[a-z]{2}`. Use the same ID in requests and any Bell feed for the country. |
| `country`, `platform`, `summary` | Strings | Non-blank display text. |
| `steps` | Array | One or more objects. Each has non-blank `title`, `detail`, `source`, and `url` strings. Use HTTPS links to public sources and omit credentials from URLs. |
| `fields` | Object | One or more entries. Keys match `[a-z][a-z_]{0,39}`. Values are non-blank form labels. |
| `bell` | Boolean | Enables the notifications section for this country. You can load the plugin before connecting a feed. |
| `test_adapter` | Optional string | Germany (`de`) supports `fit-connect` and uses v3 for new submissions. Existing `fit-connect-v2` manifests default to v2. Pass `--fit-connect-state` to enable it. The optional `--fit-connect-api` flag overrides the manifest's default for new submissions. |
| `status_adapter` | Optional string | Declares a supported country status reader. Credentials and aliases are configured locally. The public examples for Australia, Denmark, Estonia and New Zealand work with the manifest alone. |

Luxembourg provides a public petition snapshot with an edition date. Its sample also works with the manifest alone.

Poland (`pl`) declares `test_adapter: "ksef-fa3"`. Enable it with `--ksef-test-state <external-directory>`. Core then sets `ksef_test_enabled` on the loaded manifest.

Moldova (`md`) declares `status_adapter: "mnotify-test"`. A separate runtime capability, `mnotify_test_enabled`, identifies an enabled sender for one preconfigured TEST mailbox. MCP exposes the corresponding status and Bell archive reads. [Operator settings](docs/countries/md/README.md)

Use [the bundled examples](plugins/) as a starting point. Copy an example, give it a new ID and appropriate guide text, and load it in a clean start with `--plugin path\to\country.json`. Check that the country appears and the demo form shows the declared fields. Keep credentials and account data outside the manifest. A manifest provides reference content and demo inputs. Official adapters and permissions are separate.

## Record checks that need a person

When a step requires a personal account, a device held by a taxpayer, an original receipt, or visual acceptance by an operator, add it to the deferred human test queue and continue with the other operations. Record the service and environment, who is eligible, what they need to open, the steps to follow and what result would confirm the match. A role is enough until someone volunteers. Keep the actual identifiers and receipt with the operator. [Deferred human test queue](docs/project/HUMAN_TEST_QUEUE.md)

Record automated evidence in the country guide. State whether it used a live provider, a retained official original, or a synthetic example. A future operator can then see which step still needs their account or judgment. The queue checker compares the indexed services and deferred checks with `python docs/project/check_human_test_queue.py`. [Country rollout](docs/project/COUNTRY_ROLLOUT.md)

## Local HTTP endpoints

| Country | Enable the TEST sender | Confirm one local submission | What a bot can read |
|---|---|---|---|
| Bulgaria | Load the Bulgaria profile with `--ssev-test-dir`, the institution's certificate and a controlled recipient. | `POST /api/ssev-test/send` with `{"confirm":"send-one-ssev-test-message"}`. | For `my-ssev-test`, the status of the same message and the recipient's opening time when SSeV returns it. [Guide](docs/countries/bg/README.md) |
| Cyprus | Load the Cyprus profile with `--cy-notify-test-dir`, a department account and its controlled mailbox. | `POST /api/cy-notify-test/send` with `{"confirm":"send-one-controlled-cy-test-email"}`. | For `my-cy-test-email`, the saved synchronous gateway response and Bell's first local observation of a matched acceptance. [Guide](docs/countries/cy/README.md) |
| Greece | Load `--mydata-dev-dir` with the development issuer and controlled buyer. | `POST /api/mydata-dev/send` with `{"confirm":"send-one-mydata-dev-invoice"}`. | For `my-mydata-test`, match the transmitted record to the original invoice and observe it through Bell. [Guide](docs/countries/gr/README.md) |
| Democratic Republic of the Congo | Load the e-DEF TEST manifest with a persistent, issuer-specific directory using `--edef-test-dir`. | The operator confirms creation and fiscal confirmation separately. | Core matches pending UID, issuer, device and complete sale before the confirmation. [Guide](docs/countries/cd/README.md) |
| Benin | Load the DGI TEST manifest and the issuer’s private directory with `--emecef-test-dir`. | The browser asks for separate confirmation before creating and before confirming the sale. | Read the pending invoice and retain the fiscal security elements from the matched confirmation. [Guide](docs/countries/bj/README.md) |
| Portugal | Load `--feap-test-dir` with the preproduction supplier’s signed invoice and controlled public buyer. | `POST /api/feap-test/upload` with `{"confirm":"send-one-feap-test-invoice"}`. | For `my-feap-test`, read the monitor outcome by request ID and the status and date of a matched supplier queue message when supplied. [Guide](docs/countries/pt/README.md) |

Romania's opt-in sender appears when the RO manifest and `--anaf-test-dir` are loaded. In the normal Core interface `anaf_test_enabled` enables the local confirmation button. Its same-origin `POST /api/anaf-test/upload` accepts `{"confirm":"upload-one-anaf-test-invoice"}` and reserves one attempt in the external journal. A bot can read `/api/provider-status?country=ro&reference=my-anaf-test` and the connected Bell archive. The boolean `receipt_matched` reports whether the authorized download returned the exact uploaded XML. [RO e-Factura guide](docs/countries/ro/README.md)

| Endpoint | Result |
|---|---|
| `GET /api/plugins` | JSON array of connected manifests. Core adds a Boolean `test_enabled` indicating runtime availability and `test_api_version` for the enabled Germany TEST adapter. With no plugins configured, the array is empty. |
| `POST /api/mock` | Send `application/json` with `country` and a `fields` object. Field keys must match the manifest exactly. Each value must be a string of 1 to 120 characters after trimming. Unknown countries and invalid fields return HTTP 400. |
| `GET /api/feed?country=ru` | Bell envelope for the requested country. For Germany with the TEST integration enabled, refreshes and returns its one-organization archive with an `unavailable` count of cases that could not be refreshed. Returns JSON `null` for an enabled section with no feed, HTTP 404 when the country or section is unavailable, and HTTP 503 when the configured feed is unavailable. |
| `GET /api/fit-connect/applications` | Recent local Germany TEST request references. |
| `POST /api/fit-connect/applications` | With the Core origin and `application/json`, send a synthetic `message` and a local UUID `reference`. Repeating a reference checks the recorded attempt. |
| `GET /api/fit-connect/applications/{reference}` | Current FIT-Connect transport status and matching events for a recorded request. Returns HTTP 404 for unknown references. |
| `GET /api/fit-connect/notifications` | Reads up to 25 recent entries from the configured Germany TEST Bell archive without syncing it. Returns HTTP 404 when the archive is disabled and HTTP 503 when it is unavailable. |
| `POST /api/ksef-test/applications` | Human-confirmed TEST send from the Core origin with `confirm: "send-one-fa3"` and an `attempt` of 32 lowercase hexadecimal characters. Reusing an attempt reads its existing operation. |
| `GET /api/ksef-test/applications` | Lists local Polish TEST operations. Append the displayed local alias to retrieve one record. An acknowledged record has a matched UPO. |
| `POST /api/mnotify-test/notifications` | Human-confirmed action from the Core origin with `{"confirm":"send-one-email"}`. Reserves one local operation before sending to the configured mailbox. Repeating the action reuses that operation. |
| `GET /api/mnotify-test/notifications` | Returns the state of the reserved TEST notification, including an unknown outcome if acceptance could not be established. |
| `GET /api/provider-status?country=fr&reference=pilot-dossier` | Reads a configured status using a local alias. Omit the reference to list aliases for the country. Unknown countries and aliases return HTTP 404. Status and milestone responses omit provider IDs. |
| `GET /api/notify-archive?country=gb&reference=pilot-message&limit=10` | Reads a configured UK or Canadian Bell export. The optional alias filters before the limit (1 to 25). Each observation contains the alias, delivery status and time Bell first observed it. |
| `GET /api/bell-archive?country=fi&reference=pilot-message` | Reads a connected Bell export. Milestones in France, Czechia and Finland return a local alias, event label and provider timestamp. The Notify format and filtering rules apply for the UK and Canada. |
| `GET /api/bell-archive?country=ie&reference=pilot-receipt` | Reads an Irish, Icelandic, Mauritian or Singaporean receipt outcome already imported into Bell. Returns the local alias, normalized status and first local observation time. |

The public provider-status endpoint in Papua New Guinea matches a company number and name through the guest registration form. Solomon Islands binds a saved Company Haus result to its exact company and reports the original incorporation date. Tonga matches a TIN and company name across two official consumption tax register PDFs. Only a local alias appears in the endpoint request. Bell timestamps its first observation of each supported state. [Papua New Guinea](docs/countries/pg/README.md) · [Solomon Islands](docs/countries/sb/README.md) · [Tonga](docs/countries/to/README.md)

For example, the Russia plugin accepts:

```json
{"country":"ru","fields":{"organization":"ORG-DEMO","service":"demo-001"}}
```

The response contains `mode: "demo"`, `country: "ru"`, and `receipt: "DEMO-…"`. Equivalent requests with the same country and trimmed values return the same receipt regardless of field order. Demo receipts are local and carry no official application status.

For Niger, `get_provider_status` returns `receipt_issued_local` with the declared `demo`, `test` or `prod` environment. The Bell archive remains bound to the original digests, issuer and activated device. Its UTC observation records when the local operator first matched that receipt. [Niger SECeF](docs/countries/ne/README.md)

Eswatini’s `notice_published_on` dates the first publication of an intention to award. Saint Lucia’s `register_as_of` dates the register edition containing the selected annotation. Azerbaijan dates the selected licence issue or revocation. Clients should display these source dates with their meanings and label Bell’s `observed_at` as the first local observation. [Eswatini](docs/countries/sz/README.md) · [Saint Lucia](docs/countries/lc/README.md) · [Azerbaijan](docs/countries/az/README.md)

Uzbekistan binds one NAPP crypto-exchange licence by number, legal name, form and issue date. Core exposes the reissue reason, `order_date`, `licence_issue_date` and live or saved retrieval. Kuwait exposes the Small or Large e-money class on the named provider’s live CBK card. Bell’s `observed_at` is a local UTC timestamp in both cases. [Uzbekistan](docs/countries/uz/README.md) · [Kuwait](docs/countries/kw/README.md)

For Liechtenstein, the saved FMA report supplies the licence outcome, `licence_change_date` from the printed row and `report_as_of` from the dated report heading. Bell records its first local observation in `observed_at`. Keep the company name and the PDF digest in the operator’s local configuration. [Liechtenstein](docs/countries/li/README.md)

For Lesotho, a retained Lekuka acknowledgement exposes `server_signed_local` after its server signature matches the outgoing device signature and receipt ID. A separate authorized file inquiry exposes `file_processing_status` and its environment comes from the TEST endpoint. A hash calculation alone is ineligible for a Bell observation. [Lesotho](docs/countries/ls/LEKUKA.md)

For Gabon, the mining permit reader exposes `decision_date` and `publication_date` from the selected official act. A matched grant also exposes `application_dated_on`. An annulment is a separately selected act about its own permit. Both return `events: []`. [Gabon](docs/countries/ga/README.md)

For Bhutan, a selected Department of Surface Transport bid acceptance exposes its letter date as `decision_date`. For Kosovo the selected archived award exposes its own `award_date`. Saint Vincent and the Grenadines returns `licence_period_start` and `licence_period_end` from the FSA notice. Bell records each local first observation independently of the public source dates. [Bhutan](docs/countries/bt/MOIT_ACCEPTANCE.md) · [Kosovo](docs/countries/xk/README.md) · [Saint Vincent and the Grenadines](docs/countries/vc/README.md)

## Bell feed

Pass each feed as `--feed <file>`. Core accepts at most one feed for each loaded country plugin with `bell: true`. The JSON envelope contains integer `schema: 1`, a matching `country`, string `organization`, `environment: "demo"`, and an `items` array. Each item has string `id`, `subject`, and `received_at`. Core reads the configured file on each feed request. The [Bell importer](https://github.com/yellow444/govapi-bell#feed-contract) creates this format and checks the archive context.

Germany TEST uses its explicit `--fit-connect-bell` and `--fit-connect-organization` options. The adapter associates events with locally stored receipt references and gives Bell only normalized notification fields. An exported `--feed` file and the TEST archive cannot be used together for Germany.

[Quick start](README.md#quick-start)
