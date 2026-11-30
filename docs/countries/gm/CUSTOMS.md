# The Gambia · Customs declarations, duty exemptions and broker access

## Follow an import declaration

1. An importer or a licensed broker acting for the importer prepares a Single Administrative Document (SAD). Match the shipment to its invoice, packing list and transport document. Include any required permit or certificate. The carrier issues the arrival notice. The customs office handles the declaration. [GRA import guide, sections 6–9](https://www.gra.gm/download-file/8d0d6d16-d217-11ed-9b31-029254d29bb1)
2. The authorized declarant files through ASYCUDA. Keep the declaration reference and its office and date if shown. Customs reviews the documents, may inspect the goods, and assesses duties. Keep the assessment and payment receipt for that declaration. [GRA customs FAQs](https://www.gra.gm/custom-faqs)
3. For collection, the importer presents the paid declaration to the officer at the bonded storage area. To establish release for one shipment, match that declaration to the officer's release record. A carrier's arrival notice or a tax payment alone cannot establish when it left customs control. [GRA import guide, section 9](https://www.gra.gm/download-file/8d0d6d16-d217-11ed-9b31-029254d29bb1)

## Follow a duty exemption

1. The broker selects additional code **320**. The customs system produces an exemption form. The importer or agent sends the declaration, form and supporting documents to the ministry responsible for the goods. [GRA exemption procedure](https://www.gra.gm/custom-faqs)
2. A refusal by that ministry triggers a system notification to Customs and the applicant. An approved request goes to the Ministry of Finance and Economic Affairs. The finance ministry communicates its decision to GRA and the applicant or beneficiary. The declaration returns to clearance. The procedure describes an automatic switch to **000** after a finance ministry refusal. [GRA exemption procedure](https://www.gra.gm/custom-faqs)
3. To verify a notice, an authorized recipient needs the original message and its corresponding declaration. The public instructions establish the recipients and the decision stages. They leave the transport, message schema, receipt timestamp and external retrieval API unspecified. [GRA exemption procedure](https://www.gra.gm/custom-faqs)

## Access the broker sandbox and check the directory

GRA’s certification procedure GRA-CB-001 v1.0, effective 15 March 2026, describes applying to the Commissioner of Customs or the Technical Support and Monitoring Unit. The licensing process includes training, assessment, fees and a bond. After licensing, the broker applies for credentials and a digital certificate. Step 5 then calls for a sandbox check and verification of the broker's public listing. The procedure supplies no public sandbox URL or third-party API credentials. [GRA broker certification, steps 2–5](https://www.gra.gm/download-file/f1319dea-3e38-11f1-b086-029254d29bb1)

For the free lookup, open **Services → Find Clearing Agents** and match the agent's code and name together. The public table supplies contact columns and omits the licence issue date, expiry and decision reference. A matching entry tells an importer which agent is listed when checked. A broker requiring its licence terms should use the separately issued licence. The deployed portal’s source licence and an independent open-source Gambian filing client remain unverified. [GRA public services](https://asycuda.gra.gm/asyworld/public/services)

**Deferred operator check.** A certified broker with sandbox access can ask GRA which synthetic declaration and recipient are permitted, then reconcile that single case across filing, assessment and release. An importer or authorized broker who already holds an exemption decision can compare the original notice with the matching declaration and report the issuing ministry, channel and timestamp labels. Keep declaration numbers, taxpayer details, certificates and messages local. Public documentation and the directory were checked on 30 November 2026. A GovAPI customs filing, sandbox transaction and delivered exemption notice await operator evidence.
