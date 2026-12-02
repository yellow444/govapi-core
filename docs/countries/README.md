# Public Services and Public APIs by Country

Use the [198-jurisdiction operations matrix](OPERATIONS.md) to find the specific service, submission channel, available status, notifications and access conditions for each jurisdiction.

In Core, open **Find a government service** and choose a jurisdiction to see its entries and public alternatives. A read-only bot can read the same references from `govapi://catalog/countries/{code}` using a three-letter jurisdiction code. For example, Cuba’s civil registry publishes separate forms for requesting a birth certificate and tracking an existing request. [Cuba guide](cu/README.md) · [MCP setup](../../MCP.md)

Core includes 147 country profiles. Of these, 126 offer a status reader when configured and 111 support reading a Bell archive through MCP. The [queue for the other 51 jurisdictions](REMAINING_COUNTRY_PROFILES.md) identifies a service, evidence and next action for each. Checks that require a person are tracked in the [operator queue](../project/HUMAN_TEST_QUEUE.md).

The directory covers 193 UN member states and five additional GTMI jurisdictions. Use the global index for service discovery and the rollout table to see which operations have code or provider TEST evidence. [Global index](GLOBAL_INDEX.md) · [Free services and public code for 58 countries](PUBLIC_CLIENTS.md) · [Free services and public code for 140 more](FREE_ACCESS.md) · [Country rollout](../project/COUNTRY_ROLLOUT.md)

| Country | Integration | Priority for the project | Plugin |
|---|---|---|---|
| [Cambodia](kh/CDC_QIP.md) | CDC investment registration certificate | Core reads the public specimen’s saved Verify.gov.kh verdict. An authorized holder can test matching an issued form locally. | [Core and Bell](../../plugins/kh.json) |
| [Iran](ir/README.md) | Taxpayer System v2 invoice processing | Match an original submission acknowledgement with a saved failed processing result and record a first local observation. | [Core and Bell](../../plugins/ir.json) |
| [Belarus](by/README.md) | MNS taxpayer register and SPT import acknowledgements | Match a live organization’s status or read the intake time of a retained goods declaration receipt. | [Core and Bell](../../plugins/by.json) |
| [Senegal](sn/README.md) | ARCOP procurement appeal | Read a saved ruling that declares the appeal inadmissible and separates the filing and decision dates. | [Core and Bell](../../plugins/sn.json) |
| [Tunisia](tn/README.md) | TTN El Fatoora retained SFTP response | Match a TEST issuer’s signed file with the returned reference and generation date. | [Core and Bell](../../plugins/tn.json) |
| [Marshall Islands](mh/README.md) | Corporate Registry Non-Resident Entity Report | Read Active, the existence date and the as-of GMT timestamp for an exact corporation in a saved report. | [Core and Bell](../../plugins/mh.json) |
| [Seychelles](sc/README.md) | FSA securities dealer licence surrender | Read the dealer surrender’s effective date and the regulator’s publication date. | [Core and Bell](../../plugins/sc.json) |
| [Azerbaijan](az/README.md) | Central Bank payment institution licences | Read the issue or revocation date for one institution and licence. | [Core and Bell](../../plugins/az.json) |
| [Saint Lucia](lc/README.md) | FSRA insurance companies register | Match the dated judicial-management annotation to one insurer and class. | [Core and Bell](../../plugins/lc.json) |
| [Eswatini](sz/README.md) | ENPF procurement intentions on ESPPRA | Read the named tenderer’s designation and the printed date of first publication. | [Core and Bell](../../plugins/sz.json) |
| [Liechtenstein](li/README.md) | FMA quarterly changes to trust-company licences | Read a full or restricted grant or a returned licence and its date from a saved report. | [Core and Bell](../../plugins/li.json) |
| [Papua New Guinea](pg/README.md) | IPA Business Entity Search | Read the legal registration status and date from the public company row. | [Profile](../../plugins/pg.json) |
| [Solomon Islands](sb/README.md) | Company Haus companies register | Read the status and incorporation date from one saved public result. | [Profile](../../plugins/sb.json) |
| [Tonga](to/README.md) | Revenue consumption tax register | Match a company across two CT publications. | [Profile](../../plugins/to.json) |
| [Lao PDR](la/README.md) | LAOREG public registrations | Read a matched licence owner’s printed authorization and expiry dates | [Core and Bell](../../plugins/la.json) |
| [Macao](mo/README.md) | DSAL written consultation awards | Read the decision date from the original award to one company | [Core and Bell](../../plugins/mo.json) |
| [Democratic Republic of the Congo](cd/README.md) | DGI e-DEF TEST | Create a synthetic sale, match the pending details and confirm it separately | [Core and Bell](../../plugins/cd.json) |
| [Benin](bj/README.md) | DGI e-MCeF TEST | Create, inspect and separately confirm a synthetic sale | [Core and Bell](../../plugins/bj.json) |
| [Samoa](ws/README.md) | TIMS developer workflow | Recover one retained signed invoice in the shared vendor sandbox | [Core and Bell](../../plugins/ws.json) |
| [Vanuatu](vu/README.md) | VSMS developer workflow | Recover one retained signed invoice in the shared vendor sandbox | [Core and Bell](../../plugins/vu.json) |
| [Ghana](gh/README.md) | GHANEPS contract award | Match the named supplier and tender against the approval in the original notice | [Core and Bell](../../plugins/gh.json) |
| [Mongolia](mn/README.md) | D-Petition | Read a petition’s public signature-threshold milestone. [eBarimt](mn/EBARIMT.md) is a separate issuer access study. | [Core and Bell](../../plugins/mn.json) |
| [United Arab Emirates](ae/README.md) | MoIAT ECAS | Read the printed issue and expiry dates of one certificate matched to its holder and product type | [Core and Bell](../../plugins/ae.json) |
| [Bangladesh](bd/BPPA_AWARDS.md) | BPPA contract award | Match the notification-of-award recipient to the signing supplier and read the two dates | [Core and Bell](../../plugins/bd.json) |
| [Bahrain](bh/README.md) | Tender Board public opening reports | Read the opening status of one supplier’s Main or Alternate financial offer in a saved original | [Core and Bell](../../plugins/bh.json) |
| [China](cn/README.md) | SAMR weekly merger clearances | Read an unconditional clearance and its review-completion and publication dates from the selected edition | [Core and Bell](../../plugins/cn.json) |
| [Niger](ne/README.md) | DGI SECeF MCF | Match a local sale-close exchange to the printed QR and counters, with separate device and Bell times | [Core and Bell](../../plugins/ne.json) |
| [Nigeria](ng/README.md) | NAFDAC Greenbook | Read the public Active registration for one certificate’s NAFDAC registration number, record and approval date | [Core and Bell](../../plugins/ng.json) |
| [Rwanda](rw/README.md) | RRA EBM VSDC | Read one matched TEST normal-sale receipt and device issue time from retained evidence | [Core and Bell](../../plugins/rw.json) |
| [Bhutan](bt/README.md) | Department of Surface Transport • public procurement | Read the exact supplier acceptance and letter date. Census transfer tracking is separate. | [Profile](../../plugins/bt.json) |
| [Kosovo](xk/README.md) | PPRC archived procurement award | Read the sole named supplier and dated award record from an annual OCP file. | [Profile](../../plugins/xk.json) |
| [Saint Vincent and the Grenadines](vc/README.md) | FSA domestic insurer register | Read the exact insurer’s class and published licence period. | [Profile](../../plugins/vc.json) |
| [Croatia](hr/README.md) | Constitutional Court decisions in Narodne novine | Read the outcome, decision date and gazette publication date for a selected upheld U-III complaint | [Core and Bell](../../plugins/hr.json) |
| [Bolivia](bo/README.md) | SIN · SIAT PILOTO | Follow the validation state of an existing mass invoice batch | [Core and Bell](../../plugins/bo.json) |
| [Honduras](hn/README.md) | CDPC merger resolutions | Find a Commission acknowledgement of the selected merger notification | [Core and Bell](../../plugins/hn.json) |
| [Barbados](bb/README.md) | Digital Registers · formal planning applications | Read the state and receipt time of an exact application | [Core and Bell](../../plugins/bb.json) |
| [India](in/README.md) | CCI Section 31 orders | Read the approval and date from the matched original combination order | [Core and Bell](../../plugins/in.json) |
| [Tanzania](tz/README.md) | PPAA procurement appeals | Check whether the fiscal-year register links the selected original appeal decision | [Core and Bell](../../plugins/tz.json) |
| [Taiwan](tw/README.md) | JOIN public policy proposals | Read a missed endorsement threshold or latest published agency response date | [Core and Bell](../../plugins/tw.json) |
| [Kenya](ke/README.md) | Public Procurement Administrative Review Board | Read a signed procurement order and its explicit disposition when supported | [Core and Bell](../../plugins/ke.json) |
| [Uganda](ug/README.md) | PPDA Appeals Tribunal | Read the signed decision in a bidder’s appeal | [Core and Bell](../../plugins/ug.json) |
| [Viet Nam](vn/README.md) | Huế Hue-S | Follow a published municipal field report and read the city’s processing date when present | [Core and Bell](../../plugins/vn.json) |
| [Trinidad and Tobago](tt/README.md) | EMA environmental clearance | Read a dated certificate issuance or letter on a specific application | [Core and Bell](../../plugins/tt.json) |
| [Saudi Arabia](sa/ZATCA_SANDBOX.md) | ZATCA Integration Sandbox | Match an operator-saved clearance response to its original standard invoice | [Local reader](../../plugins/sa.json) |
| [Thailand](th/README.md) | Bangkok Metropolitan Administration procurement | Read a municipal award date from a locally downloaded OCP archive | [Local public-data reader](../../plugins/th.json) |
| [Brunei Darussalam](bn/README.md) | Judiciary · Court of Appeal | Read the decision date on a specific published judgment | [Public read](../../plugins/bn.json) · [Four ASEAN jurisdictions](ASEAN_PUBLIC_RESULTS.md) |
| [Bosnia and Herzegovina](ba/README.md) | e-Nabavke award notices | Read the public notice's publication date by notice number or ID | [Public read](../../plugins/ba.json) · [Four Balkan registers](BALKAN_PROCUREMENT.md) |
| [Russia](ru/README.md) | EPGU and ESIA | Read one authorized TEST order's status through the public local EPGU gateway | [Read-only](../../plugins/ru.json) |
| [Kazakhstan](kz/README.md) | eGov, Smart Bridge and eLicense | Pilot for one structured response | [Demo](../../plugins/kz.json) |
| [Germany](de/README.md) | FIT-Connect Submission API and event log | Submit, read transport status and correlate a Bell event in TEST | [TEST adapter](../../plugins/de.json) |
| [Brazil](br/README.md) | NF-e NfeConsultaProtocolo | Read one operator-saved protocol result by access key | [Local reader](../../plugins/br.json) |
| [Dominican Republic](do/README.md) | DGCP open procurement data | Match a specific supplier to an active award in a saved release and read the award date | [Bell award event](../../plugins/do.json) |
| [Uruguay](uy/README.md) | ARCE historical procurement data | Match a supplier to one active award in the original monthly package and read its award date | [Bell award event](../../plugins/uy.json) |
| [Sri Lanka](lk/README.md) | Right to Information Commission | Read the decision date from a public appeal order matched to its case page | [Public read](../../plugins/lk.json) |
| [Maldives](mv/README.md) | Tax Appeal Tribunal | Find a decision document or check an entry in a selected appeal register | [Public read](../../plugins/mv.json) · [South Asia](SOUTH_ASIA_CASES.md) |
| [Guyana](gy/README.md) | EPA environmental screening | Read an EIA exemption notice and find the affected person’s appeal instructions | [Read and observe](../../plugins/gy.json) |
| [South Africa](za/README.md) | National Treasury eTenders | Observe a specific active award in a saved monthly procurement file | [Bell observation](../../plugins/za.json) |
| [Zambia](zm/README.md) | ZPPA e-GP public procurement | Match the supplier's registration scheme and identifier to an active award and read the original decision date | [Bell award event](../../plugins/zm.json) |
| [Estonia](ee/README.md) | Rahvaalgatus public initiatives | Read the phase of a public citizens' initiative without credentials | [Public read](../../plugins/ee.json) |
| [Denmark](dk/README.md) | Folketinget Open Data | Read a parliamentary resolution proposal's published status without credentials | [Public read](../../plugins/dk.json) |
| [Czechia](cz/README.md) | ISDS, Datové schránky | Human-confirmed TEST dispatch, delivery status and dated Bell events | [Plugin](../../plugins/cz.json) · Local fixture |
| [Kyrgyzstan](kg/README.md) | Tunduk and X-Road | Request a test contract service from a local participant | — |
| [Uzbekistan](uz/README.md) | NAPP crypto-exchange licences and MyGov | Read the reissue order date and the separate licence issue date for the selected exchange | [Core and Bell](../../plugins/uz.json) |
| [Kuwait](kw/README.md) | CBK e-Money Services Providers register | Read one company’s Small or Large class | [Core and Bell](../../plugins/kw.json) |
| [Finland](fi/README.md) | PRH YTJ company status, Helsinki Open311 and Suomi.fi Messages REST | Read a public Trade Register status, published resident feedback status in Helsinki or matching outbound QA message events | [Read-only](../../plugins/fi.json) · [PRH company status](fi/PRH_COMPANY_STATUS.md) |
| [Italy](it/README.md) | pagoPA App IO | Send one standard sandbox message and follow its sending state and creation time | [Core and Bell](../../plugins/it.json) |
| [Japan](jp/README.md) | e-Gov Electronic Application API v2 | Read a verification filing and observe one selected notice | [Core and Bell](../../plugins/jp.json) |
| [Monaco](mc/README.md) | Tribunal Suprême · planning | Read one court decision's date and publication state | [Reader](../../plugins/mc.json) |
| [San Marino](sm/README.md) | UPTE land acquisition | Read the publication date of a specific resolution | [Reader](../../plugins/sm.json) |
| [North Macedonia](mk/README.md) | Public Procurement Bureau | Read a contract date and a separate date of dispatch to the Bureau from an annual file | [Core and Bell](../../plugins/mk.json) |
| [Israel](il/README.md) | XPLAN statutory plans | Read a published plan stage and observe a fixed plan in Bell | [Core and Bell](../../plugins/il.json) |
| [Jamaica](jm/README.md) | GoJEP procurement | Read the published contract award date by notice and tender | [Public reader](../../plugins/jm.json) |
| [Philippines](ph/README.md) | GPPB, PCC and BIR EIS | Follow a procurement opinion or merger decision, or sign a [certification inquiry](ph/EIS_CERTIFICATION.md) for a previously submitted invoice | [Core and Bell](../../plugins/ph.json) |
| [Belgium](be/README.md) | Brussels-Capital Region · OpenPermits | Read one public planning application's state and date of decision notification | [Core reader](../../plugins/be.json) |
| [Latvia](lv/README.md) | BIS public construction case list | Follow a published case stage and archive its first observation | [Core and Bell](../../plugins/lv.json) |
| [Moldova](md/README.md) | MNotify | Send one fixed synthetic TEST Email and read its canonical status | [Core TEST + read-only](../../plugins/md.json) |
| [Ukraine](ua/README.md) | Prozorro | Read a formal procurement complaint and archive its published milestones | [Core and Bell](../../plugins/ua.json) |
| [Norway](no/README.md) | Altinn Dialogporten and Correspondence | Read an authorized dialog or confirm one TT02 correspondence and archive its publication time | [Core and Bell](../../plugins/no.json) |
| [Poland](pl/README.md) | e-Doręczenia UA API and [KSeF TEST](pl/KSEF_TEST.md) | Read a dispatch task in INT or send a synthetic FA(3) and match its UPO in KSeF TEST | [Core and Bell](../../plugins/pl.json) |
| [Pakistan](pk/README.md) | FBR Digital Invoicing | Match an authorized sandbox invoice-number response to the saved request | [Bell receipt](../../plugins/pk.json) |
| [Burundi](bi/README.md) | OBR EBMS TEST | Find a previously reported invoice and read its cancellation flag when provided | [Read-only adapter](../../plugins/bi.json) |
| [Côte d’Ivoire](ci/README.md) | DGI FNE TEST | Match a saved sales certification to the seller NCC, FNE reference and QR on the issued invoice | [Bell receipt](../../plugins/ci.json) |
| [Jordan](jo/README.md) | JoFotara | Match the saved production response to one invoice | [Bell receipt](../../plugins/jo.json) |
| [Nepal](np/README.md) | IRD CBMS | Match a saved sale POST and its response to the issuer's independent billing record | Bell receipt import · offline fixture, operator-declared environment |
| [Malaysia](my/README.md) | MyInvois Sandbox | Submit one operator-prepared synthetic invoice, follow its validation and Bell milestone, or read an existing batch | [Core and Bell](../../plugins/my.json) · Local fixture |
| [Colombia](co/README.md) | DIAN ApplicationResponse | Read one operator-saved validation result by CUFE | [Local reader](../../plugins/co.json) |
| [Ecuador](ec/README.md) | SRI electronic tax documents | Read a certification document's authorization state | [Read-only](../../plugins/ec.json) |
| [Republic of the Congo](cg/README.md) | SFEC sandbox | Certify one synthetic sales invoice and match its fiscal certification, or read an existing invoice by UUID | [Core and Bell](../../plugins/cg.json) |
| [Bulgaria](bg/README.md) | Secure Electronic Delivery | Read the receipt state of a previously sent TEST message | [Read-only](../../plugins/bg.json) |
| [Hungary](hu/README.md) | NAV Online Invoice TEST | Submit one synthetic invoice report and follow processing, or read an existing reporting transaction | [Core and Bell](../../plugins/hu.json) |
| [Netherlands](nl/README.md) | Municipal Open Zaak | Read the current status of an authorized case on a configured deployment | [Read-only](../../plugins/nl.json) |
| [Malawi](mw/README.md) | MRA EIS | Match one previously saved lookup response to an expected invoice number | [Local read](../../plugins/mw.json) |
| [Armenia](am/README.md) | SRC cash-register service | Prepare access to the TEST register and the original returned receipt | [Guide and local demo](../../plugins/am.json) |
| [Malta](mt/README.md) | MITA Notifications Platform | Read the operator's delivery report for one previously sent message | [Read-only](../../plugins/mt.json) |
| [Bangladesh](bd/README.md) | D-Nothi training | Read movement of one known DAK receipt after confirming the provider's HTTPS training route | [Read-only](../../plugins/bd.json) |
| [Ireland](ie/README.md) | Commission planning appeals and Revenue customs | Read a [published planning appeal decision](ie/PLANNING_APPEALS.md) or import a customs transport receipt | [Core and Bell](../../plugins/ie.json) |
| [Hong Kong SAR, China](hk/README.md) | Town Planning Board | Read the decision and date of the latest consideration of a mapped application in a particular statutory section and quarter | [Public reader](../../plugins/hk.json) |
| [Iceland](is/README.md) | Digital Mailbox | Import and read a document-reference registration outcome | [Bell receipt](../../plugins/is.json) |
| [Georgia](ge/README.md) | Revenue Service WayBill | Read a known electronic transport waybill's state | [Read-only](../../plugins/ge.json) |
| [Zimbabwe](zw/README.md) | ZIMRA FDMS TEST | Read the processing state of a fiscal device upload | [Read-only](../../plugins/zw.json) |
| [France](fr/README.md) | Démarche Numérique | Authorized dossier status | [Read-only](../../plugins/fr.json) |
| [United Kingdom](gb/README.md) | GOV.UK Notify and [HMRC VAT sandbox](gb/HMRC_VAT.md) | Track a Notify delivery or match a synthetic VAT filing and processing receipt | [Core and Bell](../../plugins/gb.json) |
| [Canada](ca/README.md) | GC Notify | Authorized notification delivery status and Bell observations | [Read-only](../../plugins/ca.json) |
| [United States](us/README.md) | USCIS Case Status; [SEC EDGAR filer status](us/EDGAR_FILING_STATUS.md) | Authorized USCIS Sandbox receipt status; SEC filer-owned status documented, adapter not implemented | [Read-only](../../plugins/us.json) |
| [Austria](at/README.md) | eZustellung / ERV | Verify a sender's archived ERV confirmation against its dispatch and signing certificate | [Bell event](../../plugins/at.json) |
| [Sweden](se/README.md) | Mina meddelanden | Read one TEST distribution to an organization and archive its observed digital delivery result | [Core and Bell](../../plugins/se.json) |
| [Spain](es/README.md) | FACe procurement invoices | Import one staging supplier status query and match the filing registry number | [Bell receipt](../../plugins/es.json) |
| [Portugal](pt/README.md) | FE-AP preproduction | Submit one signed procurement invoice, follow its processing and import the corresponding supplier status message | [Core and Bell](../../plugins/pt.json) |
| [Egypt](eg/README.md) | ETA eInvoicing | Read an existing preproduction e-invoice submission's status | [Read-only](../../plugins/eg.json) |
| [Costa Rica](cr/README.md) | Comprobantes Electrónicos | Read a sandbox tax document's validation state | [Read-only](../../plugins/cr.json) |
| [Romania](ro/README.md) | ANAF RO e-Factura TEST | Confirm a synthetic upload in a controlled taxpayer scope and match the returned archive to the submitted XML. Local contract replay completed. | [Core and Bell](../../plugins/ro.json) |
| [Slovakia](sk/README.md) | eDesk FIX delivery notice | Match a received eDesk delivery notice to its original consignment and archive its timestamp in Bell | [Read-only adapter](../../plugins/sk.json) |
| [Angola](ao/README.md) | AGT homologation | Read the processing result of one invoice filing batch | [Read-only adapter](../../plugins/ao.json) |
| [Cabo Verde](cv/README.md) | DNRE e-Fatura TEST | Check authorization, cancellation or presence of one fiscal document | [Read-only adapter](../../plugins/cv.json) |
| [Peru](pe/README.md) | SUNAT BETA | Read processing for one asynchronous fiscal batch ticket | [Read-only adapter](../../plugins/pe.json) |
| [Argentina](ar/README.md) | ARCA WSFEv1 homologation | Confirm authorization for one existing fiscal voucher by type, point of sale and number | [Read-only adapter](../../plugins/ar.json) |
| [Fiji](fj/README.md) | FRCS V-SDC sandbox | Retrieve a retained signed-invoice record and match the expected SDC invoice number | [Read-only adapter](../../plugins/fj.json) |
| [Singapore](sg/README.md) | Vendors@Gov InvoiceNow | Import one government buyer's response to a commercial invoice | [Local receipt import](../../plugins/sg.json) |
| [Mauritius](mu/README.md) | MRA e-Invoicing | Import the fiscalisation result of one invoice from the billing system's response | [Local receipt import](../../plugins/mu.json) |

| [Australia](au/README.md) | NSW development applications | Read the published status of a development application in New South Wales | [Live public read via Core](../../plugins/au.json) |
| [New Zealand](nz/README.md) | Environment Canterbury resource consents | Read the regional council's published status for a consent | [Live public read via Core](../../plugins/nz.json) |
| [Lithuania](lt/README.md) | VMI i.SAF DEMO | Read the processing state of an uploaded VAT invoice register file | [Read-only adapter](../../plugins/lt.json) |
| [Slovenia](si/README.md) | FURS eDavki beta | Read a matching incoming reply and archive its deposit timestamp in Bell | [Read-only adapter](../../plugins/si.json) |
| [El Salvador](sv/README.md) | Hacienda DTE TEST | Confirm reception and processing of an existing electronic invoice | [Read-only adapter](../../plugins/sv.json) |
| [Guatemala](gt/README.md) | Digifact FEL TEST | Confirm a certified invoice exists under the expected taxpayer and UUID | [Read-only adapter](../../plugins/gt.json) |
| [Panama](pa/README.md) | DGI / PAC | Import a saved PAC authorization for one invoice | [Local receipt import](../../plugins/pa.json) |
| [Albania](al/README.md) | Tax Administration fiscalization | Read a signed acknowledgement of invoice registration | [Local receipt import](../../plugins/al.json) |
| [Montenegro](me/README.md) | EFI fiscalization | Read a signed acknowledgement of invoice registration | [Local receipt import](../../plugins/me.json) |
| [Chile](cl/README.md) | SII DTE certification | Read schema, cover-sheet, signature or processing status for a known upload | [Read-only adapter](../../plugins/cl.json) |
| [Paraguay](py/README.md) | DNIT SIFEN TEST | Read batch progress and a matched electronic document's decision | [Read-only adapter](../../plugins/py.json) |
| [Mexico](mx/README.md) | SAT CFDI | Verify an invoice held by the operator through its QR expression | [Read-only adapter](../../plugins/mx.json) |
| [Luxembourg](lu/README.md) | Chamber of Deputies petition dataset | Read a published petition's phase with the edition date | [Public snapshot](../../plugins/lu.json) |
| [Switzerland](ch/README.md) | Federal Assembly petitions and City of Zürich | Read a petition's parliamentary status or follow a [Zürich infrastructure report](ch/ZURICH_REPORTS.md) in Core and Bell | [Public status](../../plugins/ch.json) |
| [Greece](gr/README.md) | AADE myDATA development ERP | Send a synthetic service invoice, match its UID, MARK and original business fields, or read an existing MARK | [Core and Bell](../../plugins/gr.json) |
| [Serbia](rs/README.md) | SEF DEMO | Confirm a synthetic sale, read its matched invoice and archive changes for a selected day | [Core and Bell](../../plugins/rs.json) |
| [Namibia](na/README.md) | NaCC merger registers | Read a case under investigation or an explicit unconditional approval and observe it in Bell | [Live public read](../../plugins/na.json) |
| [Indonesia](id/README.md) | Central Java · LaporGub public complaints | Read a provincial complaint’s current status and observe it in Bell | [Public case reader](../../plugins/id.json) |
| [Türkiye](tr/README.md) | Competition Board · merger decisions | Match an authorization and its Board date in the official card and PDF | [Public decision reader](../../plugins/tr.json) |
| [Republic of Korea](kr/README.md) | KIPRISPlus · patent administrative history | Follow a single document’s receipt or dispatch day. Official XML example checked. Live use requires an approved product key | [Document reader](../../plugins/kr.json) |
| [Botswana](bw/README.md) | CCA merger decisions | Check unconditional approval and date in a saved original, and archive the local observation | [Offline PDF reader](../../plugins/bw.json) |

For a new entry, record the official contract, eligible operator role and permitted operations. Document public source, free service access and authorization to read records separately. [Country guide template](TEMPLATE.md)

[Public procurement sources and access checks in Africa and Asia](PUBLIC_PROCUREMENT_SOURCES.md)

[Applicant services and developer sandboxes in eight Pacific countries](PACIFIC_APPLICANT_SERVICES.md)

[Latin American environmental cases and citizen participation](LATIN_AMERICAN_ENVIRONMENTAL_CASES.md)

[Kuwait · CAIT UAT onboarding and the agency-specific contract](kw/README.md)

[Cambodia · Verify an issued school diploma](kh/README.md)

[Oman · What an issuer needs to verify one Fawtara invoice](om/README.md)

[Tunisia · What an issuer needs to verify one El Fatoora invoice](tn/README.md)
