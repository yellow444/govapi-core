# GovAPI Hub roadmap

November 30, 2026

The [public task board](https://github.com/users/yellow444/projects/7) tracks open Core and Bell work, contributor tasks and completed milestones. Open a card to see the expected outcome or propose a change through a linked repository.

The goal is for a resident following a local application, a business checking a domestic award and a buyer checking an overseas supplier to use the same workflow. Each country plugin connects a specific service to Core. Bell keeps the time one organization first saw a result. As more countries connect, the guides will show which checks people can already make and which still need an authorized participant. [Examples for residents and businesses](../../README.md)

The public distribution supports one operator and organization. The team edition adds roles, multiple organizations, scheduling, routing, and an audit trail.

| Phase | Deliverables | Exit criteria |
|---|---|---|
| **01 · Foundation** | Plugin and feed contracts, quick start, and reproducible local demo | A clean checkout runs without government credentials. Verify country switching, a demo receipt, and reimport without duplicates. |
| **02 · Guides and R&D** | Step-by-step guides for Russia, Kazakhstan, and Germany, a single-organization Bell guide, and research on access and source availability | Each guide identifies the eligible role, environment, steps and observable result. Record any independent operator walkthrough in the [deferred queue](HUMAN_TEST_QUEUE.md). |
| **03 · Platform pilots** | One end-to-end operation in an official test environment, then one authorized notification source | Verify structured case status and notifications separately. Record permissions, identifiers, retries, and error handling. Evaluate the second adapter and team features afterward. |
| **04 · International release** | Country plugins in one interface, Bell exports for a single organization, and an installable read-only MCP for bot operators | Ship the public source, English setup and provider-specific evidence. Track unresolved access dependencies by jurisdiction. |

## Current focus

The public foundation has passed smoke checks from clean Core and Bell clones. The country guides and single-organization Bell guide describe the local workflow, official access requirements, and acceptance evidence.

The Germany pilot submitted synthetic applications and correlated their FIT-Connect TEST transport events through v2 and v3. Core uses v3 for new submissions with the bundled plugin and keeps status refresh for existing v2 receipts. Bell archives sender-side events for one TEST organization. Kazakhstan remains the first candidate that needs a partner. See the [FIT-Connect run log](../countries/de/TEST_PILOT.md) and the [pilot decision](RND.md).

[Research](RND.md) · [Workflow](WORKFLOW.md) · [Country directory](../countries/README.md)

[Country rollout and access conditions](COUNTRY_ROLLOUT.md)

For the 55 jurisdictions still awaiting a first Core profile, the [implementation backlog](../countries/REMAINING_COUNTRY_PROFILES.md) identifies the next official source or authorized operator for each.

Following v0.31.0, an importer can check a Gambian clearing agent and a bank in Timor-Leste can look up a published licence grant. A Polish buyer can retrieve the seller’s original FA(3) in the official KSeF test environment. [The Gambia](../countries/gm/README.md) · [Timor-Leste](../countries/tl/README.md) · [Poland](../countries/pl/KSEF_BUYER.md)

Version 0.30.0 opens the public service directory to people and bots. It covers 258 services in 198 jurisdictions, including official routes for countries without a plugin. Core has 141 profiles, reads status in 120 countries and supports read-only MCP access to Bell archives in 105. Two corporate reports from the Marshall Islands and two regulatory notices from Seychelles were read from original documents. Tunisia’s issuer workflow passed a local synthetic replay of the published El Fatoora SFTP contract. [Service directory](../countries/OPERATIONS.md) · [Marshall Islands](../countries/mh/README.md) · [Seychelles](../countries/sc/README.md) · [Tunisia](../countries/tn/README.md)

Version 0.29.0 covers 138 profiles, status readers in 117 countries and read-only MCP access to Bell archives in 102. A payment institution in Azerbaijan can check a licence event, a supplier in Eswatini can check an intention to award, and a policyholder in Saint Lucia can consult a dated insurer register. The operations index and human test queue cover 256 services across 198 jurisdictions. [Azerbaijan](../countries/az/README.md) · [Eswatini](../countries/sz/README.md) · [Saint Lucia](../countries/lc/README.md) · [Operator queue](HUMAN_TEST_QUEUE.md)

Version 0.28.0 covers 135 profiles, status readers in 114 countries and read-only MCP access to Bell archives in 99. Uzbekistan adds two published grounds for crypto-exchange licence reissue with distinct order and issue dates. Kuwait adds Small and Large e-money provider classes. The operations index and human test queue each cover 252 services across 198 jurisdictions, including Cambodia’s diploma verification guide. [Uzbekistan](../countries/uz/README.md) · [Kuwait](../countries/kw/README.md) · [Cambodia](../countries/kh/README.md)

Version 0.27.0 covers 133 profiles, status readers in 112 countries and Bell archives accessible through the read-only MCP in 97. The operations index and operator queue each cover 249 services across 198 jurisdictions. Three entries in Liechtenstein’s June 2026 FMA report verified how the reader distinguishes full grants, restricted grants and returned trust-company licences. [Liechtenstein](../countries/li/README.md) · [Operations](../countries/OPERATIONS.md) · [Operator queue](HUMAN_TEST_QUEUE.md)

Germany and Poland completed a synthetic filing, status read and matching Bell event in provider TEST. Version 0.25.0 covered 127 profiles, status readers in 108 countries and Bell archives accessible through the read-only MCP in 93. Its operations and deferred human queues each contained 245 services across 198 jurisdictions. It added the Bhutan Ministry bid acceptance, Kosovo archived supplier award and live FSA insurance register in Saint Vincent and the Grenadines. [Bhutan](../countries/bt/MOIT_ACCEPTANCE.md) · [Kosovo](../countries/xk/README.md) · [Saint Vincent and the Grenadines](../countries/vc/README.md)

Version 0.24.0 had 124 profiles, status readers in 105 countries and read-only MCP access to Bell archives in 90 countries. The operations matrix and operator queue covered 243 services in 198 jurisdictions. [Operations](../countries/OPERATIONS.md) · [Deferred checks](HUMAN_TEST_QUEUE.md)

Papua New Guinea's IPA provides live company registration status and date. Solomon Islands Company Haus supports an exact company read from a saved public search result. Tonga matches a company's published consumption tax listing across two Revenue PDFs. In DR Congo, the e-DEF TEST create and fiscal confirmation were replayed locally. A provider run needs an eligible SFE operator. [Papua New Guinea](../countries/pg/README.md) · [Solomon Islands](../countries/sb/README.md) · [Tonga](../countries/to/README.md) · [DR Congo](../countries/cd/README.md)

In Niger, Core checks the SECeF device's invoice-close response against the printed QR fields. The DGI's published example was checked offline. An authorized operator can compare a real device response with its corresponding printout. [Niger](../countries/ne/README.md)

Benin supports a two-step synthetic sale in DGI TEST. Lao PDR and Macao expose public product registrations and procurement decisions. Samoa and Vanuatu share a TaxCore vendor sandbox for recovering a retained fiscal receipt. [Benin](../countries/bj/README.md) · [Lao PDR](../countries/la/README.md) · [Macao](../countries/mo/README.md) · [Samoa](../countries/ws/README.md) · [Vanuatu](../countries/vu/README.md)

The Greek and Portuguese invoice senders and the Philippine certification inquiry have local contract evidence. The UAE ECAS reader matched two live public certificates. Version 0.21.0 covered 113 profiles, 94 countries with status readers, 77 with Bell archive access and 236 services. [Greece](../countries/gr/README.md) · [Portugal](../countries/pt/README.md) · [Philippines](../countries/ph/EIS_CERTIFICATION.md) · [United Arab Emirates](../countries/ae/README.md)

Public procurement award records in Ghana and Bangladesh identify individual suppliers. Mongolia’s parliamentary register reports a petition’s signature threshold. Romania’s operator-confirmed invoice upload and archive receipt passed a local ANAF TEST replay. A provider run requires a taxpayer-authorized certificate holder and controlled buyer. [Ghana](../countries/gh/README.md) · [Bangladesh](../countries/bd/BPPA_AWARDS.md) · [Mongolia](../countries/mn/README.md) · [Romania](../countries/ro/README.md)

Version 0.19.0 had 109 profiles, status readers in 90 countries and read-only MCP access to Bell archives in 69 countries. Its operations and human-check indexes covered 231 services across 198 jurisdictions.

China and Bahrain match a party or bid to saved original publications. Nigeria reads the dated registration in the live NAFDAC register. Rwanda matches an operator-declared TEST sale and local VSDC receipt. Bhutan’s census-transfer guide explains how the applicant can use the reference from their SMS in G2C. [China](../countries/cn/README.md) · [Bahrain](../countries/bh/README.md) · [Nigeria](../countries/ng/README.md) · [Rwanda](../countries/rw/README.md) · [Bhutan](../countries/bt/README.md)

Version 0.18.0 had 105 country profiles, status readers in 86 countries, and read-only MCP access to Bell archives in 65 countries. Its operations index and deferred human test queue covered 226 services in 198 jurisdictions. [Operations](../countries/OPERATIONS.md) · [Deferred checks](HUMAN_TEST_QUEUE.md)

The 0.18.0 routes add the dated gazette publication of upheld Croatian constitutional complaints and a Bolivian PILOTO batch-status reader. The Hungarian NAV TEST and Congolese SFEC sandbox senders each take one operator confirmation and then check the same invoice or report. Bolivia, Hungary and the Republic of the Congo require an authorized taxpayer or ERP operator for provider acceptance. [Croatia](../countries/hr/README.md) · [Bolivia](../countries/bo/README.md) · [Hungary](../countries/hu/README.md) · [Republic of the Congo](../countries/cg/README.md)

Version 0.17.0 covered 103 country profiles, status readers in 84 countries and read-only MCP access to Bell archives in 61 countries. Its research and deferred-test indexes covered 225 services across 198 jurisdictions. [Coverage and access](COUNTRY_ROLLOUT.md) · [Deferred checks](HUMAN_TEST_QUEUE.md)

In 0.17.0, Central Java’s public register returned two different complaint states. Türkiye’s Board register and original PDFs established authorization in two merger decisions. The Korean reader matched three dated document types in the KIPRISPlus publisher’s XML example. An independent Korean product-key run remains deferred. [Indonesia](../countries/id/README.md) · [Türkiye](../countries/tr/README.md) · [South Korea](../countries/kr/README.md)

The 0.16.0 catalog included 100 profiles, status readers in 81 countries, 58 MCP-accessible Bell archives and 219 indexed services across 198 jurisdictions.

Two existing Namibian merger cases and two Barbados planning cases were read through public registers. The Botswana merger reader has been exercised with a synthetic original-format PDF. Norway’s TT02 correspondence sender and Serbia’s SEF DEMO invoice sender passed local contract replays, as did the UK VAT, Italian App IO and Japanese e-Gov routes. Each sender pilot still needs an independently authorized provider run. [Country guides](../countries/README.md) · [MCP installation](../../MCP.md)

Partner pilots include a Dutch municipal case, an independent German TEST run and a Moldovan organization with permission to use the MNotify staging network and an operator-owned mailbox. The open-data work can proceed independently using published records. [Netherlands pilot](https://github.com/yellow444/govapi-core/issues/15) · [Germany reproduction](https://github.com/yellow444/govapi-core/issues/16) · [Moldova guide](../countries/md/README.md) · [International tracking issue](https://github.com/yellow444/govapi-core/issues/14)

## International release goal

Deliver an English-first public release of Core and Bell that an individual or a single organization can install and use with its own provider access. A person can switch country plugins in Core. A bot can read supported statuses and Bell notifications through MCP.

| Workstream | Release outcome |
|---|---|
| Country coverage | Work through all 198 jurisdictions in the [global index](../countries/GLOBAL_INDEX.md) in parallel. Identify the provider, service, supported operation and eligible caller for each usable official interface. Record free alternatives and link their source when publicly available. |
| Implementation | Ship country plugins and English setup instructions for the supported routes. Distinguish application submission, application status, and message delivery. For each route, record what is implemented, what ran in provider TEST, and which access or technical prerequisite is still outstanding. |
| Core, Bell and MCP | Keep the public single-organization workflow usable under Apache-2.0. Show related provider events in Bell where the provider exposes them. Document how another operator connects a bot with their own credentials. MCP tools are read-only. |
| Human acceptance | Put operator walkthroughs, cabinet access and independent reproduction in the [deferred human test queue](HUMAN_TEST_QUEUE.md). Record the tester role, environment, steps and expected evidence. Engineering and releases proceed independently. [Tracking card](https://github.com/yellow444/govapi-core/issues/18) |
| Delivery | Track country work and concrete blockers on the project board. Publish releasable code and guides in the appropriate public repository. Keep credentials, case identifiers and raw receipts local. Team and multi-organization automation belongs in the private repositories. |
| Outreach | Prepare posts for practitioners and installation information for bot developers alongside the integrations. Cite a released operation for each claim. Keep external posts in draft until the maintainer requests publication. |

## Foundation verification record

| Issue | Repository |
|---|---|
| [Finalize the country plugin v1 contract](https://github.com/yellow444/govapi-core/issues/1) | govapi-core |
| [Publish an end-to-end quick start](https://github.com/yellow444/govapi-core/issues/2) | govapi-core |
| [Verify the GovAPI Hub foundation in clean checkouts](https://github.com/yellow444/govapi-core/issues/3) | govapi-core |
| [Finalize the Bell feed contract and verify Core compatibility](https://github.com/yellow444/govapi-bell/issues/1) | govapi-bell |

[Core issues](https://github.com/yellow444/govapi-core/issues) · [Bell issues](https://github.com/yellow444/govapi-bell/issues)
