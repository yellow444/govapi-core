# Dominica · Finding a registered cargo manifest

Dominica Customs and Excise publishes a May 2020 ASYCUDA World manual for the national customs system. An agent can look up a stored manifest by customs office, voyage and departure date. After Customs registration, the finder uses the customs office alongside the **manifest registration year** and **manifest registration number**. These two kinds of references answer different questions. [Customs ASYCUDA World page](https://www.customs.gov.dm/asycuda-world) · [Carrier manual, sections 3.5–3.8](https://customs.gov.dm/uploads/DOM_User_Manual_May_2020_db501e9092.pdf#page=18)

| What the operator wants to establish | Evidence and limits |
| --- | --- |
| Import and check a carrier XML file | Section 3.11 describes importing XML from the carrier’s system and selecting **Check xml content**. This populates the manifest and returns “Check Done: xml valid” or a PDF listing errors. After a successful check, select **Save** and **Store**. To register the stored manifest, retrieve it through Manifest Finder and choose **Direct Register**. Printed page 22, PDF page 23. [XML integration](https://customs.gov.dm/uploads/DOM_User_Manual_May_2020_db501e9092.pdf#page=23) |
| Locate a draft or stored manifest | The finder for stored manifests accepts office, voyage number and departure date. Those fields identify the carrier’s filing without proving Customs registered it. Printed pages 16–17. [Finder instructions](https://customs.gov.dm/uploads/DOM_User_Manual_May_2020_db501e9092.pdf#page=17) |
| Register the manifest | Section 3.5 gives two registration controls. The agent can select **Direct Register** in the finder or use the registration icon in an open manifest. An error stops registration. A success dialogue confirms completion. The reviewed text does not establish that the dialogue displays the registration number or an authority timestamp. Printed page 17. [Registration procedure](https://customs.gov.dm/uploads/DOM_User_Manual_May_2020_db501e9092.pdf#page=18) |
| Find an already registered manifest | Section 3.8 uses customs office, registration year and registration number. Look up the resulting entry using that key, then compare its shipment details to the stored manifest. The manual establishes those fields for retrieval. The reviewed evidence establishes neither a government response schema nor an authority-issued timestamp. Printed page 19. [Registered-manifest finder](https://customs.gov.dm/uploads/DOM_User_Manual_May_2020_db501e9092.pdf#page=20) |
| Obtain a port release | Section 3.6 describes the agent's electronic port release as a separate action in the process for port charges and delivery. Successful Customs manifest registration alone does not establish port release, payment or delivery of the goods. Printed page 18. [Agent port release](https://customs.gov.dm/uploads/DOM_User_Manual_May_2020_db501e9092.pdf#page=19) |

For passenger and crew information, use the separate [CARICOM MDEX TEST guide](CARICOM_MDEX.md). People researching an existing land subdivision can retrieve the [Planning Division decision](SUBDIVISION.md) in Core.

## Operator, access and existing software

The operator signs in to Dominica Customs’ ASYCUDA World client using a login and password (printed page 5). The manual recommends XML integration for large carriers (printed pages 12–13). The official client and publicly readable manual are the existing filing and lookup route. [Login instructions](https://customs.gov.dm/uploads/DOM_User_Manual_May_2020_db501e9092.pdf#page=6) · [Carrier guidance](https://customs.gov.dm/uploads/DOM_User_Manual_May_2020_db501e9092.pdf#page=13)

Eligibility for credentials, filing fees, a public software licence for the deployed client, public UAT access and an outside registration API remain unverified. The manual’s worked example illustrates the user interface. Independent evidence from an actual registered shipment remains outstanding. [Customs service and manual](https://www.customs.gov.dm/asycuda-world)

## Deferred participant check

A carrier's authorized manifest agent with Dominica Customs access can use an existing registered manifest that the agent is entitled to see.

1. Take the customs office, voyage and departure date from the carrier's own manifest. Keep those details private.
2. Check the stored or original carrier document, then locate the registered manifest with its customs office, registration year and registration number. Verify that it matches the same voyage and departure date.
3. If the authorized client offers a dated registration receipt or official export, inspect the exact label and whether the timestamp refers to registration. Distinguish it from the voyage date, any port release and the time the operator performed the lookup. Keep the original message, values and screenshots outside Git.
4. If that evidence can support a reader, provide only the field names, source, operation and meaning of each date for public documentation. A fresh synthetic registration requires a separately authorized Customs test environment and an allocated test voyage.

The public material supports this procedural guide. A status reader or Bell event would require a participant-authorized, correlated registration result or a public registry record.
