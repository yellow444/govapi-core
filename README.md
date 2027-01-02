# GovAPI Core

[![M8ven Score](https://m8ven.ai/badge/mcp/yellow444-govapi-core-4dtqm8?v=ff57a1387ed2390dd10659138037a730)](https://m8ven.ai/mcp/yellow444-govapi-core-4dtqm8?s=readme)

GovAPI helps people and businesses follow government applications and check official records at home and across borders. Choose a country in one local interface. You can check a record yourself or ask your bot to read the same result.

[GovAPI Hub](https://yellow444.github.io/govapi/) · Installation, a public NSW planning example and the monitoring pilot request form.

[Download the 29-second English introduction (MP4)](https://github.com/yellow444/govapi-core/releases/download/v0.28.0/govapi-at-home-and-across-borders.mp4) · [English captions (SRT)](https://github.com/yellow444/govapi-core/releases/download/v0.28.0/govapi-at-home-and-across-borders.en.srt)

- **For residents.** Want to know what is happening with a proposed building on your street? In New South Wales, check whether its planning application is on public exhibition or whether the council has published a decision. You can try a live Sydney example without an account. [Follow a planning application](docs/countries/au/README.md)
- **For local businesses.** A small supplier in Ghana can check whether a public buyer named it in an award notice and when the buyer approved the award. Bell keeps the first time the business saw that result. [Check a contract award](docs/countries/gh/README.md)
- **For businesses working across borders.** Before placing an order with a supplier in the UAE, an overseas buyer can match the product type and certificate holder against the ministry's register and read the printed expiry date. The buyer and supplier can refer to the same official record. [Check a product certificate](docs/countries/ae/README.md)

The [global directory](docs/countries/GLOBAL_INDEX.md) covers 198 jurisdictions. Use the [operations matrix](docs/countries/OPERATIONS.md) to find official APIs, web forms, eligible callers, status trackers and notification routes by service. MCP clients can start with `govapi://catalog/countries` and read `govapi://catalog/countries/{code}` for an individual jurisdiction. The [operation evidence report](docs/project/OPERATION_EVIDENCE.md) distinguishes documented interfaces from observed results and TEST runs.

For a service with a web form, look for a separate status or notification source and check whether [GovAPI Bell](https://github.com/yellow444/govapi-bell) supports it. Bell records when it first sees a supported result. Delivery of an official notice requires separate evidence. Germany and Poland support operator-confirmed synthetic filings in TEST. In Moldova, an enrolled sender can configure a TEST mailbox. [Moldova setup](docs/countries/md/README.md)

[Contribute a fix or country guide](CONTRIBUTING.md) · [Public task board](https://github.com/users/yellow444/projects/7) · [Roadmap and goals](docs/project/ROADMAP.md)

The [Go and Python SDKs](sdk/README.md) provide typed access to Core’s local read-only API.

## NSW development application status with MCP

Use the [read-only NSW planning skill](skills/govapi-nsw-planning-readonly/SKILL.md) to check the published stage and any recorded decision for a public development application in New South Wales, Australia. The built-in City of Sydney example needs no NSW account. For a specific public application, map its Planning Portal number to a local alias first. The skill is available under Apache-2.0.

From your agent's project directory, install the skill with the skills CLI.

```bash
npx skills add yellow444/govapi-core --skill govapi-nsw-planning-readonly
```

Select your skills-compatible client, such as Codex, then follow the [local Core and MCP setup](skills/govapi-nsw-planning-readonly/references/local-setup.md). The skill uses `get_provider_status` for a single lookup. Try asking your agent, “Check the public City of Sydney development application example with GovAPI MCP. Give me the published stage, any recorded decision, the UTC check time, and the official source.”

## Quick start

Use Git and Python 3.11 or later. The demo uses the Python standard library. Run the commands from a directory where you want to keep the clone.

```powershell
git clone https://github.com/yellow444/govapi-core.git
Set-Location govapi-core
python .\serve.py --all-plugins
```

Open <http://127.0.0.1:8765>. For a first live read, choose **Australia**, **New Zealand**, **Estonia** or **Denmark**, leave **public-example** selected and click **Check status**. These reads need no account. Australia shows a New South Wales development application and New Zealand shows a Canterbury resource consent. Estonia returns the phase of a collective initiative. Denmark returns the Folketinget status of a resolution proposal in Danish. [Australia](docs/countries/au/README.md) · [New Zealand](docs/countries/nz/README.md) · [Estonia](docs/countries/ee/README.md) · [Denmark](docs/countries/dk/README.md)

Open **Find a government service** to explore filing routes, status checks, notifications, free alternatives and published source code in all 198 jurisdictions. The directory works with any set of connected plugins. For example, choose **Cuba (CUB)** to find the official birth certificate form and case tracker. The applicant enters the case code and PIN directly in the ministry’s tracker. [Cuba guide](docs/countries/cu/README.md)

For cross-border trade, open an EU country profile or the UK profile for Northern Ireland. The VIES panel checks a customer’s VAT registration. The two official test examples work without an account. [Cross-border VAT guide](docs/countries/VIES.md)

A voyage operator can prepare one synthetic maritime arrival to Dominica, Grenada or Saint Lucia. Core requests a notice ID and uploads the manifest with MDEX’s TEST flag. Bell can retain the matched response locally. An operator-held TEST run is queued. [CARICOM voyage pilot](docs/countries/dm/MDEX_VOYAGE_TEST.md)

Trademark holders can read WIPO’s published actions for a privately selected registration and one of 101 national designated offices, and keep a local Bell observation. The regional directory covers three shared designation offices and links each one from its member jurisdictions. The Madrid Office API accepts decisions from authorized IP offices. [Reader, office TEST, data terms and coverage](docs/countries/MADRID_DESIGNATIONS.md) · [Regional designations](docs/countries/MADRID_REGIONAL_OFFICES.md)

The catalog contains 173 country profiles. There are 145 country-specific status adapters. Including the shared Madrid reader, Core can read provider or case records in 165 distinct countries with a configured reference. The read-only MCP can query Bell archives for 161 countries. To find supported reads on your own installation, ask your MCP client to read `govapi://local/capabilities`. [MCP setup](MCP.md)

An overseas buyer can read a Marshall Islands corporation’s status and the time printed on its registry report. In Seychelles, a customer can check the effective date of a securities dealer’s licence surrender. A Tunisian invoice issuer can compare a retained SFTP response with the invoice it sent. The Tunisia guide identifies what the local match proves and what still needs an enrolled issuer. [Marshall Islands](docs/countries/mh/README.md) · [Seychelles](docs/countries/sc/README.md) · [Tunisia](docs/countries/tn/README.md)

A customer in Azerbaijan can check when the Central Bank issued or revoked a payment institution’s licence. An Eswatini supplier can see whether a pension fund named it as the best evaluated tenderer. In Saint Lucia, a policyholder can check whether the regulator listed an insurer under judicial management in its July 2025 register. [Azerbaijan](docs/countries/az/README.md) · [Eswatini](docs/countries/sz/README.md) · [Saint Lucia](docs/countries/lc/README.md)

An exchange in Uzbekistan can check the reason and dates on its published licence reissue. An e-money provider in Kuwait can check its Small or Large class on the Central Bank’s public register. Both work through Core and the read-only MCP, with Bell recording when the organization first observed the result. [Uzbekistan](docs/countries/uz/README.md) · [Kuwait](docs/countries/kw/README.md) · [MCP operator walkthrough](docs/countries/CHECK_A_REGULATED_PROVIDER.md)

In Liechtenstein, select a trust company in a saved FMA quarterly report to read a full or restricted licence grant or a licence return. The result shows the date of the change and the date of the report. [Liechtenstein guide](docs/countries/li/README.md)

To follow a public procurement award, save the original file from Liberia's guest portal and read the selected supplier's award in Core or your MCP client. The guide explains how to distinguish the award date, the publication date and the first time your organization observed the record. [Follow a supplier award](docs/countries/FOLLOW_A_SUPPLIER_AWARD.md)

In Bhutan, read the date on the Department of Surface Transport’s letter accepting a bid. In Kosovo, read a named supplier from a dated public procurement archive. In Saint Vincent and the Grenadines, check an insurer’s class and licence term in the live FSA register. [Bhutan](docs/countries/bt/MOIT_ACCEPTANCE.md) · [Kosovo](docs/countries/xk/README.md) · [Saint Vincent and the Grenadines](docs/countries/vc/README.md)

Papua New Guinea's IPA provides live company registration status and date. Solomon Islands Company Haus supports an exact company read from a saved public search result. Tonga matches a company's published consumption tax listing across two Revenue PDFs. In DR Congo, the e-DEF TEST create and fiscal confirmation were replayed locally. A provider run needs an eligible SFE operator. [Papua New Guinea](docs/countries/pg/README.md) · [Solomon Islands](docs/countries/sb/README.md) · [Tonga](docs/countries/to/README.md) · [DR Congo](docs/countries/cd/README.md)

In Niger, Core checks the SECeF device's invoice-close response against the printed QR fields. The DGI's published example was checked offline. An authorized operator can compare a real device response with its corresponding printout. [Niger](docs/countries/ne/README.md)

Benin supports a two-step synthetic sale in DGI TEST. Lao PDR and Macao expose public product registrations and procurement decisions. Samoa and Vanuatu share a TaxCore vendor sandbox for recovering a retained fiscal receipt. [Benin](docs/countries/bj/README.md) · [Lao PDR](docs/countries/la/README.md) · [Macao](docs/countries/mo/README.md) · [Samoa](docs/countries/ws/README.md) · [Vanuatu](docs/countries/vu/README.md)

Greece and Portugal support operator-confirmed invoice submissions in their development or preproduction environments. A Philippine taxpayer can query its own prior EIS certification invoice. In the UAE, anyone can look up a MoIAT ECAS certificate and read its issue and expiry dates. [Greece](docs/countries/gr/README.md) · [Portugal](docs/countries/pt/README.md) · [Philippines](docs/countries/ph/EIS_CERTIFICATION.md) · [United Arab Emirates](docs/countries/ae/README.md)

A Bulgarian institution can send one synthetic TEST message and check when its controlled recipient opens it. A Cypriot department can check whether the TEST gateway accepted its email. In Morocco a business can read the approval for its activity in the published ONSSA register. In Peru an issuer can match a daily summary receipt to its existing SUNAT BETA ticket. [Bulgaria](docs/countries/bg/README.md) · [Cyprus](docs/countries/cy/README.md) · [Morocco](docs/countries/ma/README.md) · [Peru](docs/countries/pe/README.md)

Suppliers in Ghana and Bangladesh can read a selected public contract award. Ghana reports the approval date in the original letter. Bangladesh reports the notification-of-award and signing dates. A Mongolian petitioner can see whether their petition reached its signature threshold. Romania adds an operator-confirmed synthetic invoice upload for ANAF TEST, exercised against a local provider replay. [Ghana](docs/countries/gh/README.md) · [Bangladesh](docs/countries/bd/BPPA_AWARDS.md) · [Mongolia](docs/countries/mn/README.md) · [Romania](docs/countries/ro/README.md)

A Nigerian certificate holder can check how NAFDAC lists a particular drug registration. A Chinese notifying party can match its transaction to a weekly unconditional merger clearance, and a Bahrain supplier can match the opening of a Main or Alternate financial bid. The latter two readers work from saved official publications. In Rwanda, Core reconciles a retained TEST normal-sale exchange with a printed VSDC receipt. [Nigeria](docs/countries/ng/README.md) · [China](docs/countries/cn/README.md) · [Bahrain](docs/countries/bh/README.md) · [Rwanda](docs/countries/rw/README.md)

A Croatian constitutional complainant can read the decision and publication dates of a selected U-III complaint upheld in *Narodne novine*. In Bolivia, an authorized issuer can follow one existing SIAT PILOTO mass invoice batch. Its three documented validation states were exercised locally against the published SOAP contract. [Croatia](docs/countries/hr/README.md) · [Bolivia](docs/countries/bo/README.md)

In Hungary, a taxpayer's technical user can confirm one synthetic invoice report in NAV TEST and follow the processing state for that invoice. In the Republic of the Congo, an authorized ERP operator can confirm one synthetic sales invoice in SFEC sandbox and match the returned fiscal signature and certification time to the same invoice. The two sender workflows have been exercised with local provider responses. [Hungary](docs/countries/hu/README.md) · [Republic of the Congo](docs/countries/cg/README.md)

Residents in Central Java, Indonesia, can follow the current public status of a LaporGub complaint. In Türkiye, a notifying business can check the Competition Board’s published merger authorization and decision date. Both readers were exercised on two existing cases. South Korea’s KIPRISPlus reader identifies a selected patent document and its receipt or dispatch date. The publisher’s XML example was checked. A live query with an approved product key is deferred. [Central Java](docs/countries/id/README.md) · [Türkiye](docs/countries/tr/README.md) · [South Korea](docs/countries/kr/README.md)

In Namibia, an undertaking can follow an actual merger investigation or a documented unconditional approval. In Botswana, an undertaking can check a saved CCA decision offline. The Botswana reader has been exercised with a synthetic PDF. [Namibia](docs/countries/na/README.md) · [Botswana](docs/countries/bw/README.md)

Norwegian service owners can confirm one TT02 correspondence in Core and follow its publication. Serbian DEMO issuers can confirm one synthetic sales invoice, match its returned UBL and read changes for a selected day. Both routes passed local contract replays. Independent runs with authorized provider accounts are deferred. [Norway](docs/countries/no/README.md) · [Serbia](docs/countries/rs/README.md)

In Barbados, applicants can read a formal planning application's public status and receipt time. Three other integrations use developer or applicant credentials. The UK pilot submits a synthetic VAT return and checks all nine boxes. Japan reads a verification filing and its selected notice. Italy creates one standard sandbox message and reads its sending state. These three routes have been exercised against provider contract fixtures. [Barbados](docs/countries/bb/README.md) · [UK VAT](docs/countries/gb/HMRC_VAT.md) · [Japan](docs/countries/jp/README.md) · [Italy](docs/countries/it/README.md)

A company that has notified a merger can check whether the Honduran commission acknowledged the notification or the Indian commission approved the combination. A bidder in Tanzania can check whether the appeals authority lists the selected decision and links the same PDF. Bell records the first time the organization sees each result. [Honduras](docs/countries/hn/README.md) · [India](docs/countries/in/README.md) · [Tanzania](docs/countries/tz/README.md)

Suppliers can follow published procurement review decisions in Kenya and Uganda. Residents can follow public field reports in Huế, Viet Nam. In Trinidad and Tobago, a project applicant can follow a published environmental clearance. Configure a local alias for the record and use it in Core, Bell or a bot. [Kenya](docs/countries/ke/README.md) · [Uganda](docs/countries/ug/README.md) · [Huế](docs/countries/vn/README.md) · [Trinidad and Tobago](docs/countries/tt/README.md)

In Helsinki and Zürich, a resident or civic group can follow a published street report through Core and Bell. Helsinki provides the time of the last update. Zürich publishes its current status in a daily register. A bot can read the same report and the organization's observation using the local MCP bridge. [Helsinki](docs/countries/fi/HELSINKI_FEEDBACK.md) · [Zürich](docs/countries/ch/ZURICH_REPORTS.md) · [Install the bridge](MCP.md)

Taiwan's JOIN reader shows the latest agency response date for a supported public proposal or whether its endorsement period closed below the threshold. Bell can record the first observation of either milestone. [Taiwan](docs/countries/tw/README.md)

Residents in Guyana can find a published EPA notice that exempts a project from an environmental impact assessment and follow it in Bell. Monaco publishes court rulings on building permits. San Marino publishes State Congress resolutions on land acquisition. Check the PDF in Core and track changes to the file and publication date in Bell. Each reader identifies which date the authority supplies. [Guyana](docs/countries/gy/README.md) · [Monaco](docs/countries/mc/README.md) · [San Marino](docs/countries/sm/README.md)

North Macedonian suppliers can use a free Bureau file to read the contract date and date of dispatch. Bell can record when an organization first found its contract in that edition. [North Macedonia](docs/countries/mk/README.md)

Select **Philippines** to follow a GPPB procurement opinion or a dated PCC merger decision. A fixed local alias works in the UI, Bell and the read-only MCP. [Philippines guide](docs/countries/ph/README.md)

For an Israeli planning case, choose **Israel → public-example** to read XPLAN, or follow a fixed plan in Bell. In Jamaica, find a GoJEP notice by procurement number and track changes to the contract award date in Bell. In South Africa, Bell can observe an active Treasury award in an operator-selected monthly file. [Israel](docs/countries/il/README.md) · [Jamaica](docs/countries/jm/README.md) · [South Africa](docs/countries/za/README.md)

You can also try **Latvia → public-example** for the stage of a national construction case, or **Switzerland → public-example** for the published status of a formal petition. Use a fixed local alias to follow your own record. [Latvia](docs/countries/lv/README.md) · [Switzerland](docs/countries/ch/README.md)

Other services have their own access requirements. To try a local form, choose a country with a **Demo application**, enter sample values and select **Get receipt**. A local receipt starts with `DEMO-`. Use repeated `--plugin <manifest>` arguments to load a specific set of countries.

Luxembourg also offers a no-account lookup of public petitions. Its result includes the official dataset's edition date so readers can tell how old the reported phase is. [Luxembourg guide](docs/countries/lu/README.md)

Choose **Bosnia and Herzegovina** to read a procedure, its lots and CPV codes, an award notice, termination notice or lot contract. Bell tracks changes to a fixed record ID. [Bosnia and Herzegovina guide](docs/countries/ba/README.md)
Choose **Djibouti** to verify a CNMP award by its five-digit reference. Bell compares the procurement status and the supplier, amount and award date of each lot. [Djibouti guide](docs/countries/dj/README.md)

If you have an Irish planning appeal number, map it to a local alias and choose **Ireland → Check status** to read the Commission's published decision and signature date. For a supplier tracking a public procurement award, Bell can import the dated award from an official release in the Dominican Republic, Uruguay or Zambia. [Irish appeal guide](docs/countries/ie/PLANNING_APPEALS.md) · [Procurement and delivery guides](https://github.com/yellow444/govapi-bell/blob/v0.8.0/SINGLE_ORGANIZATION.md#procurement-and-delivery-records)

To verify the API from a second PowerShell terminal:

```powershell
$base = 'http://127.0.0.1:8765'
(Invoke-RestMethod "$base/api/plugins").id
$body = '{"country":"ru","fields":{"organization":"ORG-DEMO","service":"demo-001"}}'
Invoke-RestMethod "$base/api/mock" -Method Post -ContentType 'application/json' -Body $body
```

The first request lists all loaded country codes. The second returns `mode: demo`, `country: ru`, and a receipt ID. Stop the server with Ctrl+C. If the port is already in use, pass `--port 8766` and use that port in the URL.

## Send a Germany TEST application

The Germany plugin can submit a synthetic application to an authorized FIT-Connect TEST recipient, read its transport status, and archive events in Bell. New submissions use API v3 by default. Older v2 receipts remain readable through the v2 adapter. Follow the [Germany TEST setup](docs/countries/de/README.md#run-the-test-adapter-in-core) to build both clients and enable Core with local credentials and storage.

## Read TEST status and notifications through MCP

Install the local MCP bridge to let an agent read a case, a provider status or your organization's Bell archive. A bot operator runs Core and the bridge with their own local configuration. [MCP installation and examples](MCP.md)

To explore the public catalog without a provider account or a host Python installation, run Core and MCP with [Docker Compose on Windows, macOS or Linux](COMPOSE.md).

## Send one Polish TEST e-invoice

Enable the Poland plugin with an external state directory, confirm one synthetic FA(3) in Core and read its matched UPO receipt in Bell. The Polish e-Doręczenia dispatch status uses separate credentials and a different service. [KSeF operator steps](docs/countries/pl/KSEF_TEST.md#run-the-pilot)

## Send one Malaysian sandbox e-invoice

A registered MyInvois sandbox ERP operator can select Malaysia, confirm one synthetic invoice, read its document status and archive the validation time in Bell. A local journal prevents a second send after a restart. The UI, Bell and MCP flow has been exercised with a simulated provider. The operator run against MyInvois is in the deferred test queue. [Sandbox setup](docs/countries/my/README.md#submit-one-synthetic-standard-invoice) · [Operator checks](docs/project/HUMAN_TEST_QUEUE.md)

## Add the Bell demo feed

Follow the [Bell quick start](https://github.com/yellow444/govapi-bell#quick-start) to clone Bell next to Core and create `feed.json`. Stop Core if it is already running, then restart it from the Core directory:

```powershell
python .\serve.py --plugin .\plugins\ru.json --plugin .\plugins\kz.json --plugin .\plugins\de.json --feed ..\govapi-bell\feed.json
```

Select **Russia** and look for two entries under **Notifications**. To show events for Germany TEST, follow [Connect Bell for one TEST organization](docs/countries/de/README.md#connect-bell-for-one-test-organization).

## Add a country plugin

Create a JSON manifest using the [country plugin contract](PLUGIN_CONTRACT.md). Pass it as a separate `--plugin` argument on startup. The manifest provides guide content and a demo form. Access to official environments and live adapters is evaluated per service.

## Read authorized provider status

Choose an existing record that your organization is authorized to read. The provider determines what its status describes.

| Manifest | Local environment settings | Reference |
| --- | --- | --- |
| `fr.json` | `GOVAPI_FR_STATUS_TOKEN` | Démarche Numérique dossier number in a procedure covered by a read-only token |
| `us.json` | `GOVAPI_US_STATUS_CLIENT_ID`, `GOVAPI_US_STATUS_CLIENT_SECRET` | Documented USCIS Sandbox receipt number |
| `gb.json` | `GOVAPI_GB_STATUS_KEY` for Notify; none for the public FSA rating route | Queryable GOV.UK Notify notification UUID, or exact public FSA selector `fhrs:<numeric FHRSID>` |
| `ca.json` | `GOVAPI_CA_STATUS_KEY` | Queryable GC Notify notification UUID on the configured service |
| `cz.json` | `GOVAPI_CZ_STATUS_USERNAME`, `GOVAPI_CZ_STATUS_PASSWORD` | Previously sent synthetic ISDS TEST message ID |
| `no.json` | [Altinn service-owner access](docs/countries/no/README.md) | Authorized Dialogporten dialog, or one synthetic TT02 correspondence for a designated recipient |
| `pl.json` | `GOVAPI_PL_STATUS_MAILBOX`, `GOVAPI_PL_STATUS_TOKEN` | Dispatch task from the organization's Polish e-Doręczenia INT mailbox |
| `my.json` | `GOVAPI_MY_STATUS_TOKEN` | Existing sandbox MyInvois e-invoice batch belonging to the submitting ERP |
| `it.json` | `GOVAPI_IT_STATUS_KEY` | Existing App IO message and permitted test recipient in the operator's restricted service |
| `jp.json` | `GOVAPI_JP_STATUS_TOKEN` | Applicant's verification e-Gov arrival number and optional notice sequence. [Setup](docs/countries/jp/README.md) |
| `sa.json` | `GOVAPI_SA_CLEARANCE_DIR` | [Saved Integration Sandbox clearance exchange](docs/countries/sa/ZATCA_SANDBOX.md) for a standard Saudi tax invoice |
| `fi.json` | None for Helsinki. Suomi.fi QA requires `GOVAPI_FI_STATUS_TOKEN` and `GOVAPI_FI_STATUS_SERVICE`. | [Published Helsinki feedback](docs/countries/fi/HELSINKI_FEEDBACK.md) or a sent QA message from the configured Suomi.fi sender service |
| `ec.json` | The certification document access key stays in the local alias mapping | Previously submitted SRI certification document from the authorized issuer |
| `cr.json` | `GOVAPI_CR_STATUS_TOKEN` | Document key from a prior Hacienda sandbox submission |
| `eg.json` | `GOVAPI_EG_STATUS_TOKEN` | Submission UUID from the submitting ERP in ETA preproduction |
| `cg.json` | `GOVAPI_CG_STATUS_KEY` | Existing SFEC sandbox invoice UUID from the authorized ERP |
| `bg.json` | `GOVAPI_BG_CERT_THUMBPRINT` and the [Windows helper](docs/countries/bg/README.md) | Sent message ID from an institution's eDelivery TEST mailbox |
| `hu.json` | [NAV technical user, signing key and software settings](docs/countries/hu/README.md) | Existing invoice-reporting transaction belonging to the taxpayer in TEST |
| `nl.json` | `GOVAPI_NL_STATUS_ORIGIN`, `GOVAPI_NL_STATUS_TOKEN` | Case UUID on an authorized municipal Open Zaak deployment |
| `mt.json` | `GOVAPI_MT_STATUS_KEY`, `GOVAPI_MT_STATUS_SECRET` | UUID of a message sent by the configured MITA service |
| `bd.json` | `GOVAPI_BD_STATUS_TOKEN` | DAK receipt belonging to the participating office in D-Nothi training. [HTTPS access requirement](docs/countries/bd/README.md) |
| `ru.json` | `GOVAPI_RU_GATEWAY_PORT`, `GOVAPI_RU_GATEWAY_SESSION` | One existing authorized EPGU TEST order through the operator's local public gateway. [Setup](docs/countries/ru/README.md) |
| `ge.json` | `GOVAPI_GE_STATUS_USERNAME`, `GOVAPI_GE_STATUS_PASSWORD` | An electronic waybill ID belonging to the authorized Revenue Service user |
| `zw.json` | [Local device settings and client certificate](docs/countries/zw/README.md) | Date and original operation ID of one existing FDMS TEST file upload |
| `ro.json` | [Local settings and credentials](docs/countries/ro/README.md) | Read the processing result of one uploaded invoice |
| `sk.json` | [Local settings and credentials](docs/countries/sk/README.md) | Match a received eDesk delivery notice to its original consignment and archive its timestamp in Bell |
| `ao.json` | [Local settings and credentials](docs/countries/ao/README.md) | Read the processing result of one invoice filing batch |
| `cv.json` | [Local settings and credentials](docs/countries/cv/README.md) | Check authorization, cancellation or presence of one fiscal document |
| `pe.json` | [Local settings and credentials](docs/countries/pe/README.md) | Read processing for one asynchronous fiscal batch ticket |
| `ar.json` | [ARCA homologation access and WSAA ticket](docs/countries/ar/README.md) | Confirm the authorization of an individual voucher by type, point of sale and number |
| `fj.json` | [Local settings and credentials](docs/countries/fj/README.md) | Retrieve a retained signed-invoice record and match the expected SDC invoice number |
| `lt.json` | [Local access settings](docs/countries/lt/README.md) | Read the processing state of an uploaded VAT invoice register file |
| `si.json` | [Local access settings](docs/countries/si/README.md) | Read a matching incoming reply and archive its deposit timestamp in Bell |
| `sv.json` | [Local access settings](docs/countries/sv/README.md) | Confirm reception and processing of an existing electronic invoice |
| `gt.json` | [Local access settings](docs/countries/gt/README.md) | Confirm a certified invoice exists under the expected taxpayer and UUID |
| `cl.json` | [Local access settings](docs/countries/cl/README.md) | Read schema, cover-sheet, signature or processing status for a known upload |
| `py.json` | [Local access settings](docs/countries/py/README.md) | Read batch progress and a matched electronic document's decision |
| `gr.json` | [myDATA DEV subscription](docs/countries/gr/README.md) | Exact MARK of the issuer's transmitted invoice |
| `mx.json` | [Original QR expression](docs/countries/mx/README.md) | An existing CFDI 3.3 or 4.0 invoice held by the operator |
| `bi.json` | [OBR TEST token](docs/countries/bi/README.md) | Full printed identifier of a previously reported invoice from the taxpayer's billing system |
| `mw.json` | [Saved MRA response](docs/countries/mw/README.md) | Invoice number from the organization's separate billing record |
| `rs.json` | [SEF DEMO access](docs/countries/rs/README.md) | Existing outgoing invoice, or one confirmed synthetic filing for a controlled recipient and its dated changes |
| `na.json` | [Public NaCC registers](docs/countries/na/README.md) | One exact merger case and its published receipt and decision dates |
| `bw.json` | [Saved CCA decision](docs/countries/bw/README.md) | One original text-readable PDF and a private, independently known transaction |
| `id.json` | [Central Java province](docs/countries/id/README.md) | Track the current badge of one public LaporGub complaint by its provincial code |
| `tr.json` | [Competition Board decisions](docs/countries/tr/README.md) | Match the selected merger, decision, original PDF and Board date |
| `kr.json` | [KIPRISPlus product access](docs/countries/kr/README.md) | Match one patent application and document in a saved XML response or with an approved API key |

Create a file outside the checkout mapping each enabled country and neutral local alias to its provider reference. Keep keys in the Core process environment. This example uses placeholders:

```json
{
  "fr": {"pilot-dossier": "<authorized dossier number>"},
  "us": {"pilot-receipt": "<sandbox receipt number>"},
  "gb": {"test-delivery": "<notification UUID>", "public-rating": "fhrs:<numeric FHRSID>"},
  "ca": {"test-delivery": "<notification UUID>"},
  "cz": {"test-delivery": "<sent TEST message ID>"},
  "no": {"test-dialog": "<authorized dialog UUID>"}
}
```

Include only the countries for which you have authorized credentials and a test reference. Pass the corresponding plugin manifests and `--status-config <absolute-local-file>` to `serve.py`. In the selected country, choose the local alias and select **Check status**. Agents can use the same aliases with the [local MCP](MCP.md).

Notify tracks delivery of a message. The UK FSA alias reads a separate public hygiene rating snapshot. A dossier or USCIS case status belongs to its own provider workflow. [UK Notify API](https://www.notifications.service.gov.uk/using-notify/api-documentation) · [FSA rating guide](docs/countries/gb/README.md#read-a-public-food-hygiene-rating) · [GC Notify testing](https://documentation.notification.canada.ca/en/testing.html) · [Country rollout](docs/project/COUNTRY_ROLLOUT.md)

### Show Notify delivery in Bell

1. Start Core with the UK or Canadian plugin and your local status configuration. Select an existing message by its neutral alias and read its status.
2. Run Bell for the same country and alias. Use a database and JSON output path outside both checkouts. Each distinct delivery state is archived with its first local observation time. [Bell CLI guide](https://github.com/yellow444/govapi-bell/blob/main/SINGLE_ORGANIZATION.md#5-observe-a-notify-delivery)
3. Restart Core with the same arguments and add `--notify-feed <absolute-path-to-bell-json>`. Select **Notifications** in the country view. After another Bell observation, select **Refresh** to read the updated export. The export is bound to its original country, organization and environment for the Core session.
4. A bot can read the same archive with `list_notifications(country="gb", reference="pilot-message")`. Substitute `ca` for Canada and your own local alias.

### Archive dated provider events

France, Czechia, Finland, Slovenia and Slovakia expose dated milestones for an authorized case or sent message. Select the relevant provider and alias in Core, then run Bell with `--provider-events fr`, `cz`, `fi`, `si` or `sk`. Supply the local alias, organization and export paths. Pass the resulting JSON file to Core with `--bell-feed <absolute-path>`. A bot can read the matching milestones with `list_notifications(country="cz", reference="pilot-message")`. The timestamp comes from the provider. [Bell commands and environments](https://github.com/yellow444/govapi-bell/blob/main/SINGLE_ORGANIZATION.md#6-archive-dated-provider-events)

### Read a previously obtained receipt

Operators in Ireland, Iceland, Mauritius and Singapore can import an official response already delivered to their organization. Bell matches it to a known record and exports the outcome under a local alias. Load the country manifest and `--bell-feed <absolute-path>` in Core. Bots can call `list_notifications`. Ireland reports customs intake, Iceland reports document-reference registration, Mauritius reports invoice fiscalisation, and Singapore reports government invoice processing or payment. [Ireland](docs/countries/ie/README.md) · [Iceland](docs/countries/is/README.md) · [Singapore](docs/countries/sg/README.md) · [Mauritius fiscalisation receipts](docs/countries/mu/README.md)

For Pakistan and Jordan, Bell matches an invoice to the response saved by the connected billing system. Dutch organizations can import a municipal case status notification. [Pakistan](docs/countries/pk/README.md) · [Jordan](docs/countries/jo/README.md) · [Netherlands](docs/countries/nl/README.md) · [Complete Bell guide](https://github.com/yellow444/govapi-bell/blob/main/SINGLE_ORGANIZATION.md)

In Côte d’Ivoire, Bell can match an FNE sales certification from a saved DGI TEST exchange to the seller and invoice on the operator's records. [FNE receipt guide](docs/countries/ci/README.md)

In Nepal, Bell matches the response to a saved sale reporting attempt against the issuer's own billing record. It exports the outcome, local observation time and operator-declared environment for Core and MCP. [Nepal](docs/countries/np/README.md)

[Country directory](docs/countries/README.md) · [Roadmap](docs/project/ROADMAP.md) · [Research](docs/project/RND.md) · [Workflow](docs/project/WORKFLOW.md)

Core follows the approach pioneered by [EPGU](https://github.com/yellow444/epgu) and has its own code and release cycle.

## License

Copyright 2026 GovAPI Hub contributors.

GovAPI Core is licensed under [Apache License 2.0](LICENSE). Individuals and organizations can use, modify, and redistribute it, including for commercial projects, under the license terms.

The optional FIT-Connect adapter uses [FITKO's current .NET SDK](https://www.nuget.org/packages/Fitko.FitConnect.Client/4.0.0) and its [legacy .NET SDK](https://www.nuget.org/packages/FitConnect/3.1.7) for v2. Both are distributed separately under the EUPL.
