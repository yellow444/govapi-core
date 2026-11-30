# Bhutan · Citizen Services move-in and move-out tracking

Bhutan’s Department of Civil Registration and Census (DCRC) documents a concrete G2C tracking route for a citizen or special resident registered in the Bhutan Civil Registration System who has applied to change their civil registration. DCRC says that the applicant’s registered mobile receives an SMS containing the application number. **Track your application** on the Citizen Services homepage accepts that number. [DCRC move-in and move-out instructions](https://dcrc.moha.gov.bt/index.php/move-in-move-out/) · [Government to Citizen portal](https://www.g2c.gov.bt/)

| Step | Confirmed scope |
| --- | --- |
| Apply | Follow the DCRC procedure for the applicable move through the civil registration offices involved. Inter-district verification can also involve communication between offices. |
| Track | The applicant enters the application ID from their own SMS in the G2C tracker. The documented SMS establishes receipt of a reference. |
| Observe a decision | The field names, possible states, provider timestamps and any subsequent decision notification still need an authorized response or provider specification. |
| Use software | The tracker is a public web form. A supported applicant API, TEST account or public license for the deployed tracking software was not established. The open form alone gives no evidence for any result value. |

**Deferred applicant check.** A citizen or registered special resident who filed this service and holds the SMS should open the official tracker and enter their own reference. Compare the service name, application identifier, displayed state, and any separately labeled dates with the local filing receipt. Record whether the portal requires additional authentication and whether a later SMS identifies this same application. Keep identity data, phone, SMS, reference and original response local. GovAPI has no Bhutan status or Bell adapter for this service.

## Business procurement · e-GP public contract awards

The Bhutan plugin reads the Department of Surface Transport’s decision on one supplier’s bid from the published letter and exposes the letter date in Core and MCP. Bell records when the organization first observed the decision. [Read a Ministry letter of acceptance](MOIT_ACCEPTANCE.md)

The Ministry of Finance’s public **Contract Search Results** lists tender ID and reference, procuring agency, notification-of-award date, awardee and value. The advanced search accepts the contract number, tender ID, tender reference, awardee and date filters. **Date of Notification of Award** is a calendar field in the public register. A bidder should use its receipt to establish when it received its notice. The separate offline-procurement list labels its date as **Date of Letter of Acceptance**. [Official e-GP register](https://egp.gov.bt/resources/common/ContractListing.jsp) · [Advanced contract search](https://www.egp.gov.bt/resources/common/AdvContractListing.jsp) · [Offline contract search](https://www.egp.gov.bt/resources/common/SearchAwardedContractOffline.jsp)

The e-GP portal credits Dohatec as developer. The bidder manual describes registration and electronic bidding, and the official assessment describes free public access to contract awards. A third-party actor also offers a priced, searchable e-GP tender and award API. We did not verify an open-source release of the portal or actor. [Government bidder manual](https://mof.gov.bt/wp-content/uploads/2021/01/Bidder-Tendering-User-Manual-Version-2.0.pdf) · [Public procurement assessment](https://nms.gov.bt/wp-content/uploads/2026/02/MAPS-Assessment-Bhutan-Report-2025-1.pdf) · [Third-party API](https://apify.com/a-g-d/bt-egp)

**Deferred register check.** An authorized representative of a supplier that submitted a tender should search for its tender ID and reference, open the public result and match the named awardee, procuring agency and notification date to the supplier’s own award notice. Save the original and receipt privately. Two ordinary HTTPS clients could not retrieve the dynamic award rows from the research network. The plugin reads Ministry-published letters separately.
