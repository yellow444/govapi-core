# GovAPI Hub MCP

The local MCP server gives an agent read-only access to the configured country adapters.

Ask “How can someone follow a Cuban birth certificate request?” Read the public resource `govapi://catalog/countries` to find the jurisdiction code, then `govapi://catalog/countries/CUB` for filing, case tracking, notification or receipt, the eligible role, existing tools and source links. The directory covers all 198 jurisdictions and needs no provider account. Each country’s alternatives can concern several services. A question mark means the operation lacks confirmation, and a dash marks an operation outside the service’s scope. To check an individual record, use the connected reads advertised by `govapi://local/capabilities`. [Birth certificate guide](docs/countries/cu/README.md)

To find out who can independently check a service, read its `deferred_check` in the same country resource. It gives the eligible role and access, what a future operator can verify, and any `additional_sources` beyond the service’s own links. In Core, open **Find a government service**, choose a country and expand **Deferred operator check** for the service. Operator checks are available from Core v0.34.0. The v0.33.0 wheel and desktop bundle can also read them when connected to this version of Core. [Operator queue](docs/project/HUMAN_TEST_QUEUE.md)

For an Azerbaijani payment institution, read the public date of issue or revocation for the selected licence. For an Eswatini supplier, read the first publication date of an ENPF intention to award. For a Saint Lucian insurer, the date identifies the edition of the register that carries the judicial-management annotation. Once a Bell archive is connected, ask separately when your organization first saw the record. [Azerbaijan](docs/countries/az/README.md) · [Eswatini](docs/countries/sz/README.md) · [Saint Lucia](docs/countries/lc/README.md)

To see which countries this Core instance has loaded, use the MCP client's resource browser or call `resources/read` with the URI `govapi://local/capabilities`. The JSON lists the available read tools for each country. An empty `tools` list means the profile is loaded for its guide or demo. Where `public_example` is present, pass that value to `get_provider_status` as the alias for a first lookup. For other cases, the operator supplies the local alias privately. The list reflects local configuration. Reading a case checks the provider's response.

Call `get_vat_registration(country="de", alias="test-valid")` for the Commission’s hosted VAT example. It returns validity, the issuer, the environment and the check date. For a real qualifying trade use a counterparty alias from the operator’s private configuration. The same read works for all 27 EU profiles and Northern Ireland (UK profile). [VIES guide](docs/countries/VIES.md)

Desktop hosts that support MCPB v0.4 can install the local bridge from a tagged GitHub Release. [MCPB installation and release guide](packaging/mcpb/README.md)

For an agent that supports skills, install the [read-only NSW planning skill](skills/govapi-nsw-planning-readonly/SKILL.md) to check a public development application's stage and published outcome. The skill uses your local GovAPI MCP connection.

For a live first call, run Core with `--all-plugins`, connect the bridge and ask the bot to call `get_provider_status(country="ee", alias="public-example")`. This reads the phase of a published Estonian citizens' initiative. Choose `dk` to read a Danish resolution proposal instead. New South Wales development applications (`au`) and Canterbury resource consents (`nz`) offer the same no-credential sample. To follow the same record over time, save a fixed local alias using the country guide. [Estonia](docs/countries/ee/README.md) · [Denmark](docs/countries/dk/README.md)

| Tool | Inputs and result |
| --- | --- |
| `get_application_status` | Defaults to German FIT-Connect TEST. Pass the eight-character Core reference for transport status and matching events. For Poland KSeF TEST use `country="pl"` and the local operation alias. For the UK HMRC VAT sandbox use `country="gb"` and the VAT alias for a matched return and its processing time. Omit the reference to read the latest local operation for the selected country. |
| `list_notifications` | Defaults to `country="de"`. An optional short reference selects events among the 25 most recent German TEST notifications in Bell. For `gb` or `ca`, an optional local alias selects observed delivery states from the connected Notify export. `observed_at` records the first time Bell saw that state. Set `limit` from 1 to 25. [Connect a Notify archive](README.md#show-notify-delivery-in-bell) |
| `get_provider_status` | Pass `country` and a local `alias` for a provider configured in Core. Returns the status kind, current status, and available milestones. |

For `fr`, `cz`, `fi`, `si` and `sk`, `list_notifications` reads the operator's connected Bell export and returns the provider event name and timestamp for each matching local alias. [Connect a provider event archive](README.md#archive-dated-provider-events)

For `ie`, `is`, `mu`, `pa` and `sg`, the tool reads the matched outcome of a receipt imported by the operator. `observed_at` is the time Bell first saw that outcome for the alias. [Import a local receipt](README.md#read-a-previously-obtained-receipt)

For Uzbekistan use `get_provider_status(country="uz", alias="my-exchange")` to read the reissue reason, `order_date` and `licence_issue_date`. In Kuwait the status of a mapped e-money provider is its published Small or Large class. For either country `list_notifications` returns Bell’s first local `observed_at` for the selected result. The Kuwaiti card publishes no decision date. [Uzbekistan](docs/countries/uz/README.md) · [Kuwait](docs/countries/kw/README.md)

For Liechtenstein, configure a local alias for one corporate trustee and a saved FMA quarterly report. Status returns the type of licence change, its printed date and the report’s as-of date. Notifications include the organization’s first local observation time. [Liechtenstein setup](docs/countries/li/README.md)

For Liberia, use a compiled release saved from the PPCC guest portal. For Kyrgyzstan, use a record extracted from the historical Ministry of Finance archive. Both return an award and a separate publication or compilation date. For the Bahamas, select a credit union or electronic money service provider in the October 23, 2026 Central Bank register. Each route supports the same local status and Bell tools. [Procurement walkthrough](docs/countries/FOLLOW_A_SUPPLIER_AWARD.md) · [Bahamas setup](docs/countries/bs/README.md)

For `al` and `me`, the operation returns the registration acknowledgement and provider timestamp from an imported signed fiscal response. [Albania](docs/countries/al/README.md) · [Montenegro](docs/countries/me/README.md)

For China, `get_provider_status` returns the review completion and publication dates from a selected weekly SAMR clearance list. For Nigeria, it returns the approval date for a selected active Greenbook registration. For Bahrain, select a supplier and bid variant from a published tender opening report. Bell records when the organization first observed each selected public result. [China](docs/countries/cn/README.md) · [Nigeria](docs/countries/ng/README.md) · [Bahrain](docs/countries/bh/README.md)

For Kosovo, read the supplier and award date in a selected annual PPRC procurement archive. For Bhutan, read the Department of Surface Transport’s acceptance of a supplier’s bid and the date of the Ministry letter. For Saint Vincent and the Grenadines, read a domestic insurer’s class and the licence term published by the FSA. Configure an alias for each record on your machine. Bell preserves the first local observation for that alias. [Kosovo](docs/countries/xk/README.md) · [Bhutan](docs/countries/bt/MOIT_ACCEPTANCE.md) · [Saint Vincent and the Grenadines](docs/countries/vc/README.md)

For Niger, use the local alias to read a retained SECeF MCF sale-close exchange and its separately captured printed receipt. Core and Bell preserve the operator-declared environment, the device-local issue time and the first UTC observation. [Niger](docs/countries/ne/README.md)

For Rwanda, read a retained normal sale from an operator-declared Test VSDC by its local alias. The receipt shows the device's local time. Bell records its own first observation in UTC. [Rwanda](docs/countries/rw/README.md)

For Romania, an authorized issuer can upload one prepared synthetic UBL invoice from the Core interface. Read its processing state and the result of the original-file comparison with `get_provider_status(country="ro", alias="my-anaf-test")`. Bell records when the organization first sees a matching returned invoice. [Romania](docs/countries/ro/README.md)

For Peru, read the result of the selected fiscal batch ticket. A daily summary alias also exposes the outcome and generation day of its matched CDR through `get_provider_status` and `list_notifications`. [Peru](docs/countries/pe/README.md)

For a Portuguese supplier, use `get_provider_status(country="pt", alias="my-feap-test")` and `list_notifications(country="pt", reference="my-feap-test")`. The monitor reports processing for the upload. A separately matched, operator-saved queue message carries its own issue date and technical or buyer status. Use `my-mydata-test` in Greece to read whether the issuer's development account returned the original invoice. [Portugal](docs/countries/pt/README.md) · [Greece](docs/countries/gr/README.md)

For Papua New Guinea, call `get_provider_status(country="pg", alias="my-company")` to read the public company status and `registration_date` from IPA. For country `sb`, Core reads the status and incorporation date from a saved Company Haus search result and returns `retrieval=operator-saved`. For Tonga, country `to` returns the company's CT listing, `ct_commencement_date` and `classification_register_as_of`. Use `list_notifications` with the country and alias to read Bell's local observation time. [Papua New Guinea](docs/countries/pg/README.md) · [Solomon Islands](docs/countries/sb/README.md) · [Tonga](docs/countries/to/README.md)

For the Democratic Republic of the Congo, ask for `get_provider_status(country="cd", alias="my-edef-test")` to read the stage of your synthetic e-DEF sale. After a Bell import, `list_notifications(country="cd", reference="my-edef-test")` reads the first local observation of the matched confirmation. [DGI setup](docs/countries/cd/README.md)

For Benin, ask for the state of the sale the integrator created or confirmed in DGI TEST. For Lao PDR and Macao, ask for the dates printed on the product registration or procurement decision. For Samoa or Vanuatu, ask for the matching receipt in the TaxCore shared vendor sandbox and compare the controller time with Bell’s first local observation. Use the selected country and local alias for both tools. [Benin](docs/countries/bj/README.md) · [Lao PDR](docs/countries/la/README.md) · [Macao](docs/countries/mo/README.md) · [Samoa](docs/countries/ws/README.md) · [Vanuatu](docs/countries/vu/README.md)

An ECAS certificate lookup in the UAE returns its published issue and expiry dates. Bell reports when the organization first observed the listing. An authorized Philippine taxpayer can read a prior EIS certification invoice outcome and its unqualified response time. Bell records its own UTC first observation. [United Arab Emirates](docs/countries/ae/README.md) · [Philippines](docs/countries/ph/EIS_CERTIFICATION.md)

Use the same two tools to read a Bulgarian TEST message's opening time, a Cypriot department's synchronous gateway acceptance, or an establishment approval in a dated Moroccan register. Each guide gives the local alias, required access and meaning of the observation. [Bulgaria](docs/countries/bg/README.md) · [Cyprus](docs/countries/cy/README.md) · [Morocco](docs/countries/ma/README.md)

For Ghana and Bangladesh, select the procurement decision for the relevant supplier. For Mongolia, select the parliamentary petition to read whether it reached the required signature threshold. Each guide explains how to bind the official record to a local alias, then use `get_provider_status` and `list_notifications` with that country. [Ghana](docs/countries/gh/README.md) · [Bangladesh](docs/countries/bd/README.md) · [Mongolia](docs/countries/mn/README.md)

For an operator's imported Ivorian FNE sales certification, use `list_notifications(country="ci", reference="<local-alias>")`. The timestamp records when Bell first observed the matched TEST receipt. [Côte d’Ivoire](docs/countries/ci/README.md)

For Poland, use `list_notifications(country="pl", reference="<local-alias>")` after Bell has archived the matched UPO from Core. In Pakistan and Jordan, the same tool reads a previously imported response for one invoice. Pakistan accepts sandbox evidence and Jordan accepts an operator's saved production response. [Poland](docs/countries/pl/KSEF_TEST.md#run-the-pilot) · [Pakistan](docs/countries/pk/README.md) · [Jordan](docs/countries/jo/README.md)

For Nepal, `list_notifications(country="np", reference="<local-alias>")` reads the archived outcome of a sale reporting attempt. The response includes `environment` (`test` or `prod`), `environment_source: "operator-declared"` and the time Bell first observed that outcome. [Nepal](docs/countries/np/README.md)

For `nl`, import a status notification received by an authorized municipal subscriber. The tool reports its provider timestamp. The separate `get_provider_status` tool can fetch the current case status when the municipality has granted access. [Netherlands](docs/countries/nl/README.md#import-a-municipal-case-notification)


For a Helsinki or Zürich municipal report, `get_provider_status` reads the city's status and `list_notifications` returns the organization's observations from its Bell feed. Use `fi` for Helsinki and `ch` for Zürich, with the selected report’s local alias. [Helsinki](docs/countries/fi/HELSINKI_FEEDBACK.md) · [Zürich](docs/countries/ch/ZURICH_REPORTS.md)

For `au`, `dk`, `ee` and `nz`, `list_notifications` reads public status observations from Bell. Each item includes a fixed local alias, the published status and the first time Bell observed that status. [Connect a public register to Bell](docs/PUBLIC_STATUS_OBSERVATIONS.md)

For a locally archived manual VIES check, call `list_notifications(country="de", reference="test-valid", source="vies")` against Core configured with a VIES feed. The tool reads the archive without contacting the Commission. [VIES Bell setup](docs/countries/VIES_BELL.md)

For a CARICOM maritime TEST arrival, ask `get_provider_status` for your configured destination (`dm`, `gd` or `lc`) and `my-mdex-test`. With the local Bell export connected, `list_notifications` reads the first receipt observation for the same country and alias. The operator confirms the submission in Core. [MDEX operator guide](docs/countries/dm/MDEX_VOYAGE_TEST.md)

## Install and connect a bot

For Bolivia (`bo`), Hungary (`hu`), the Republic of the Congo (`cg`) and Croatia (`hr`), use the local case alias to read a status and the matching Bell archive. In Congo an archived pilot receipt supplies the provider's certification time. In Bolivia, Hungary and Croatia the archive preserves when the organization first observed the result. [Bolivia](docs/countries/bo/README.md) · [Hungary](docs/countries/hu/README.md) · [Congo](docs/countries/cg/README.md) · [Croatia](docs/countries/hr/README.md)

A bot can use `get_provider_status` with a local alias to check a Central Java public complaint (`id`), a Turkish Competition Board merger decision (`tr`) or a document in a Korean patent application's procedural history (`kr`). To read the organization's observations, call `list_notifications` with the same country and alias as its `reference`. The Korean guide covers the provider's published XML example and the access a subscriber needs to read their own dossier. [Central Java](docs/countries/id/README.md) · [Türkiye](docs/countries/tr/README.md) · [South Korea](docs/countries/kr/README.md)

For Norway (`no`), a bot can read the Altinn TT02 sender's publication time. For Serbia (`rs`), the status tool can read a selected invoice's changes for a past day. Its Bell archive distinguishes the provider's timestamp from the first local observation. For Namibia (`na`) and Botswana (`bw`), ask for the case status and decision date, then the time Bell first observed that result. Namibia uses the public merger register. Botswana reads the operator's retained decision PDF. [Norway](docs/countries/no/README.md) · [Serbia](docs/countries/rs/README.md) · [Namibia](docs/countries/na/README.md) · [Botswana](docs/countries/bw/README.md)

In Luxembourg, `get_provider_status(country="lu", alias="public-example")` returns a petition's status **in the dated edition** published by the Chamber. The guide explains how to bind a specific petition number and where to check more recent activity. [Luxembourg](docs/countries/lu/README.md)

GitHub distributes the source. Each operator runs Core and the MCP bridge on the same machine. The bot's MCP client starts the bridge over stdio. This works on a workstation or on the bot operator's own server.

For a no-account read, try `get_provider_status(country="lv", alias="public-example")` for a Latvian construction case or `get_provider_status(country="ch", alias="public-example")` for a Swiss federal petition. A fixed Belgian permit can return its notification date. A Hong Kong planning outcome is scoped to the chosen quarter and section. Preserve the source credit supplied for Swiss and Hong Kong results. [Latvia](docs/countries/lv/README.md) · [Switzerland](docs/countries/ch/README.md) · [Belgium](docs/countries/be/README.md) · [Hong Kong](docs/countries/hk/README.md)

For Bosnia and Herzegovina, `get_provider_status(country="ba", alias="public-example")` reads a recent award notice. Configure a fixed alias for an award, termination notice or lot contract. Use `list_notifications` to read the connected Bell archive. [Procurement setup](docs/countries/ba/README.md)

Use a fixed alias to read a Guyana environmental notice, Monaco building-permit ruling, or San Marino land-acquisition resolution. For Guyana, the same alias can be used to read Bell's first observation. [Guyana](docs/countries/gy/README.md) · [Monaco](docs/countries/mc/README.md) · [San Marino](docs/countries/sm/README.md)

For North Macedonia, `get_provider_status(country="mk", alias="my-contract")` returns the contract date, Bureau dispatch date and source edition. After a Bell import, `list_notifications(country="mk", reference="my-contract")` returns the time your organization first observed that entry. [Bureau file guide](docs/countries/mk/README.md)

For the Philippines, use `get_provider_status(country="ph", alias="my-opinion")` or your configured merger alias. Use `list_notifications(country="ph", reference="my-opinion")` for Bell's observation. [Philippines](docs/countries/ph/README.md)

Use `get_provider_status` for a published Israeli plan or a Jamaican contract award. After a Bell import, `list_notifications` also reads an Israeli stage observation or a South African award observation. [Israel](docs/countries/il/README.md) · [Jamaica](docs/countries/jm/README.md) · [South Africa](docs/countries/za/README.md)

For a reproducible installation, clone Core with `git clone --branch v0.49.0 https://github.com/yellow444/govapi-core.git`. Core v0.49.0 is compatible with the existing Bell v0.44.0 release when connecting an archive. The MCP handshake reports the bridge version.

In Lesotho, `get_provider_status(country="ls", alias="my-receipt")` checks a retained signed acknowledgement. An authorized TEST device can use a separate alias for its offline file. `list_notifications(country="ls", reference="my-receipt")` reads the first local receipt observation. [Lekuka setup](docs/countries/ls/LEKUKA.md)

In Gabon, `get_provider_status(country="ga", alias="my-permit")` reads a published mining permit grant or annulment. It returns `decision_date` and `publication_date`. A supported grant also includes `application_dated_on` from the matched company application. [Gabon setup](docs/countries/ga/README.md)

For an Irish planning appeal, `get_provider_status(country="ie", alias="my-appeal")` returns the Commission's published decision. The `decision_date` field is its signed calendar date. A bot can also use `list_notifications` to ask whether a specific supplier appears on a dated award imported from the Dominican Republic (`do`), Uruguay (`uy`) or Zambia (`zm`). The organization's local mapping selects the exact award and supplier. [Irish planning decisions](docs/countries/ie/PLANNING_APPEALS.md) · [Dominican Republic](docs/countries/do/README.md) · [Uruguay](docs/countries/uy/README.md) · [Zambia](docs/countries/zm/README.md)

Use `get_provider_status` for a mapped procurement complaint in Ukraine, a Swedish TEST distribution, a Moldovan TEST notification, a Portuguese preproduction invoice, or a saved fiscal result in Brazil and Colombia. `list_notifications` also reads imported Spanish FACe and Austrian ERV outcomes, and decisions listing a specific supplier on a Dominican public procurement award. Each guide identifies who can access the source and whether Bell reports a provider timestamp or a local observation. [Country guides](docs/countries/README.md)

1. Clone Core and start it with your organization's provider configuration. For German transport events, connect the Bell archive for that organization. Leave Core running. [Provider setup](README.md#read-authorized-provider-status) · [Germany TEST and Bell setup](docs/countries/de/README.md#connect-bell-for-one-test-organization)
2. From the root of the Core checkout, install the bridge in a dedicated Python 3.11+ environment. Check the Python version first. `python` and `python3` must report 3.11 or later before you create the environment. On Windows:

   ```powershell
   python --version
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install .
   .\.venv\Scripts\govapi-mcp.exe --help
   ```

   On Linux or macOS, check `python3` first. If it is older than 3.11, for example the system Python 3.9 on macOS, install a newer Python and use it by name. On macOS with Homebrew Python 3.14:

   ```sh
   python3 --version
   /opt/homebrew/bin/python3.14 -m venv .venv
   .venv/bin/python -m pip install .
   .venv/bin/govapi-mcp --help
   ```

   If `python3 --version` already reports 3.11 or later, use `python3 -m venv .venv` in place of the Homebrew path. The installed command runs from any working directory.

   If Core is already running on the bot host, install the published bridge wheel with the Python executable from the bot's environment:

   ```sh
   python -m pip install https://github.com/yellow444/govapi-core/releases/download/v0.49.0/govapi_mcp-0.49.0-py3-none-any.whl
   ```

3. Configure the MCP client to start that executable. Use the absolute path on the bot host and Core's local port. For clients that use a JSON server configuration:

   ```json
   {
     "mcpServers": {
       "govapi-test": {
         "command": "C:/path/to/govapi-core/.venv/Scripts/govapi-mcp.exe",
         "args": ["--core-port", "8765"]
       }
     }
   }
   ```

4. Open the client's tool list and look for `get_application_status`, `list_notifications` and `get_provider_status`. With a configured Germany TEST case, ask the agent to read the latest application's status and show the Bell notifications for the same short reference.

The MCP subprocess calls Core over loopback. Core keeps provider credentials, IDs and raw receipts on the operator's machine. The Germany tools return short Core references, labels and timestamps. The provider tool returns the country, status type, status and available milestones.

### Catalog-only connection check

Before a provider read, confirm the installed bridge can reach the Core port without a provider account or credential. A Core directory-only run is enough. Use the Python from the virtual environment that installed the bridge. On macOS or Linux:

```sh
.venv/bin/python serve.py --port 8765
```

In the MCP client's resource browser, or with `resources/read`, read `govapi://catalog/countries` and then `govapi://catalog/countries/NIC`. The per-country URI is a resource template. Call `resources/templates/list` to find the template `govapi://catalog/countries/{code}`, then replace `{code}` with a three-letter country code, for example `NIC`. The first resource lists three-letter country codes; the second shows Nicaragua's services and operation evidence. For the CNRCST service, `source_only` means the official material documents that operation; it is not a live provider check. Then read `govapi://local/capabilities` to confirm which country tools and public examples this Core has configured. This smoke uses only the local Core port and makes no provider request.

For a real status read, configure the provider and its local alias in Core. Send only the documented local alias or reference in the MCP tool input; keep provider credentials and provider identifiers in Core's local configuration. In Poland, the KSeF issuer TEST operation is `get_application_status(country="pl", reference="<local-operation-alias>")`; the buyer's invoice read is `get_provider_status(country="pl", alias="<buyer-alias>")`. These are separate Core-local aliases. [KSeF issuer TEST guide](docs/countries/pl/KSEF_TEST.md#run-the-pilot) · [KSeF buyer guide](docs/countries/pl/KSEF_BUYER.md)

To use `get_provider_status`, [configure an authorized provider in Core](README.md#read-authorized-provider-status). Allow-list this tool in the MCP host if it only exposes selected tools. Provider references are resolved in Core from operator-defined aliases.

For example, ask the agent to read the status of the authorized French dossier with the local alias `pilot-dossier`. That alias is configured by the operator.

Use `govapi://catalog/regional-services` to find the OAPI, Benelux and EU regional Madrid services and their member jurisdictions. Use oa, bx or em in the country argument of the configured status or Bell lookup. A member directory entry links to the same office and local alias. [Regional setup](docs/countries/MADRID_REGIONAL_OFFICES.md)
