# Oman · Trace one Fawtara invoice through its service provider

Oman’s Tax Authority lists an SMP API specification for service-provider routing and metadata. A successful lookup can identify the route for an exchange. To determine what happened to an invoice, the issuer also needs the processing result for that particular exchange. Start with the Tax Authority’s [Fawtara programme](https://tms.taxoman.gov.om/portal/e-invoicing) and [SMP API specification, v1.3](https://tms.taxoman.gov.om/portal/documents/20126/7095805/API_Specifications_SMP_v1.3.pdf/cc2557c5-628b-5694-eb9e-a688b412361f?download=true&t=1795421345609&version=1.0).

The project recorded the SMP routing reference on 26 November 2026. On 30 November, the Tax Authority returned its maintenance notice for the Fawtara page, the service-provider FAQ, the general FAQ download and the direct SMP PDF link. The sources reviewed did not establish a Fawtara invoice-processing API, an applicant-accessible status lookup or a national notification profile. No TEST invoice was sent or retrieved. [Service-provider FAQ](https://tms.taxoman.gov.om/portal/service-provider-faq) · [General FAQ download](https://tms.taxoman.gov.om/portal/documents/d/taxportal/faq-s)

## One organization’s test

1. The Omani issuer’s authorized integration operator should identify the organization’s accredited service provider. Ask the provider for the applicable invoice profile and version, the processing-response specification, the TEST entry point and the permitted caller. Record who provides the credentials and an eligible test recipient. Keep production and test participant settings separate. [Service-provider FAQ](https://tms.taxoman.gov.om/portal/service-provider-faq)
2. Ask the provider what the SMP response establishes for that recipient and document type. Keep the relevant service metadata locally. Obtain the provider’s instructions for the subsequent invoice exchange, including whether the provider submits on the issuer’s behalf.
3. With the provider’s TEST access and recipient in place, prepare one synthetic invoice using the applicable profile. Save the submitted document and envelope, the issuer’s local invoice reference, the sending and receiving parties and the transmission time. Retain any provider-assigned transmission reference separately from the invoice number. Use the correlation field defined in the response specification.
4. Obtain the original result and its published code definition. Record who issued it, which document or transmission it references, its environment and its timestamp. Establish whether the code refers to transport, invoice validation, reporting to the Tax Authority or a buyer decision. Check each outcome against its own issuer and record.
5. If the provider offers status retrieval, read the same case again and check that the reference and outcome still match. For notifications, establish how the issuer obtains the event and how the event links to the invoice. Record when the organization first observed it separately from the timestamp supplied by the provider.

Keep test identities, original files, account details and credentials on the operator’s machine. A maintainer can investigate further from a public specification link, its version, the name of the correlation field and the definition of one response code.

## Access and software

The Tax Authority’s public information and SMP specification are starting points for an issuer or service provider. The reviewed material did not establish a public TEST registration, a free issuer client, the provider’s price or a publicly inspectable Oman-specific submission or response client. A generic Peppol provider listing does not define which Fawtara invoice responses a participant receives. Ask the provider to distinguish any onboarding, invoice-exchange and status-access fees. [Tax Authority FAQs](https://tms.taxoman.gov.om/portal/documents/d/taxportal/faq-s)

**Recorded operator check.** An accredited service provider and its authorized issuing customer can run the test above in the provider’s approved environment. The open question for Core is which documented result proves a status for one mapped invoice. For Bell, it is whether a separate provider event exists or whether the operator can only record a first observation of a retrieved result.

## Read a Madrid designation

Use the `om` profile and a privately configured registration to read WIPO-published actions for Oman. The 27 November 2026 update contained `R18NV`, `RFNT` on the selected designation. The guide explains the labels, dates, source file, official filing channels and how to keep a local observation. [Madrid designation guide](../MADRID_DESIGNATIONS.md) · [WIPO download service](https://www.wipo.int/en/web/madrid-system/monitor/download)
