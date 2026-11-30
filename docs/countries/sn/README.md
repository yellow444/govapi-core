# Senegal · Tax clearance and procurement appeals

A supplier bidding for a public contract in Senegal may need a *quitus fiscal*. The certificate records whether the taxpayer is up to date with filing and paying taxes. The competent local tax office (*Centre des services fiscaux*) and the Treasury (*Trésor*) issue it jointly. [DGID procedure](https://www.dgid.sn/fiches/quitus-fiscal)

## Apply and follow the result

1. Prepare a written request to the head of the competent tax office. Gather the tax returns and payment receipts supporting the request and a fiscal stamp for **CFA 2,000**. DGID describes issuing the certificate as free and lists the stamp separately as an application expense. [Official one-page checklist](https://www.dgid.sn/storage/fiches/quitus-fiscal.pdf)
2. Follow the DGID announcement to **DGID Digitale** and use your own personal or professional account. DGID explicitly lists *quitus fiscal* among the requests that can be made from that account. The application host could not be reached during this review. A taxpayer can use DGID’s list of tax offices to identify the relevant office. [DGID account instructions](https://www.dgid.sn/articles/dgid-digitale-la-nouvelle-plateforme-pour-vos-demandes-de-services-et-de-documents-en-ligne) · [Tax offices](https://www.dgid.sn/contact)
3. Keep the acknowledgement and any reference displayed at submission. DGID says the taxpayer can receive a requested document online or learn the outcome of processing. The announcement gives neither the tracking field nor the progress labels, and does not specify email, SMS or a callback for the quitus. Its linked folder of user guides returned HTTP 404. [DGID account instructions](https://www.dgid.sn/articles/dgid-digitale-la-nouvelle-plateforme-pour-vos-demandes-de-services-et-de-documents-en-ligne)
4. For an existing request, compare the account entry with the issued certificate or decision. Record which authority issued it, whether the same request reference appears on both, what each timestamp records, and where the result arrived. Keep taxpayer and request identifiers, tax returns, receipts, the stamp and any QR code on the taxpayer’s machine.

## Fiscal stamps and access to software

The SenTimbre app supplies a fiscal stamp with a QR code after purchase. Its conditions assign verification and consumption (*oblitération*) to authorized recipient services. Consumption uses up the stamp. The stamp identifies a paid fiscal instrument and provides no evidence that DGID has granted a tax clearance request. [DGID stamp instructions](https://www.dgid.sn/articles/sentimbre-timbre-fiscal-en-ligne) · [SenTimbre conditions, section 6](https://samatimbre.dgid.sn/cgu)

DGID advertises free access to its request platform. Senegal Ouvert also publishes a free, reusable procedural guide and its data collection scripts on GitHub under MIT. Its public repository was last updated in 2021. Use the current DGID checklist for supporting documents and fees. The reviewed materials did not establish a licensed third-party transactional client, a public API contract or a TEST environment for the quitus. [Community guide](https://github.com/senegalouvert/servicepublic/blob/b29994d6ee41337573172bf2aa00f2a5f1f934f6/data/professionnels/activites-de-lentreprise/marches-publics/demander-un-quitus-fiscal.md) · [Source and MIT license](https://github.com/senegalouvert/servicepublic/tree/b29994d6ee41337573172bf2aa00f2a5f1f934f6)

**Deferred operator check.** A taxpayer with a previously filed request can verify step 4. DGID can confirm whether a delegated client may retrieve an individual request, any integration or TEST URL, the response fields and the notification channel. The public GovAPI directory provides the procedure. It takes no taxpayer credentials.

## Follow a supplier’s procurement appeal

A supplier contesting a procurement decision can consult the rulings of the *Comité de Règlement des Différends* (CRD) at the procurement regulator ARCOP. This procedure concerns a challenge to a procurement decision. A bidder’s tax clearance request follows the DGID steps above. [CRD responsibilities](https://arcop.sn/2023/10/31/le-conseil-de-regulation-2/) · [Decision index](https://arcop.sn/category/decisions-crd/)

1. A bidder with an existing appeal can retain the original objection sent to the contracting authority and the subsequent written filing with the CRD. When reviewing the published ruling, locate the passage recording when ARCOP received the letter. Keep the correspondence number separate from the procurement reference and the CRD decision number. [2026 decisions](https://arcop.sn/2026/02/10/decisions-2026/)
2. Read the operative numbered paragraphs at the end of the ruling. The ruling dated 1 April 2026 records an incoming letter and declares the appeal *irrecevable* because it was submitted prematurely. A ruling dated 18 September 2025 also found an appeal inadmissible after the bidder applied directly to the regulator. Each outcome is specific to its case. [Decision index and annual lists](https://arcop.sn/category/decisions-crd/)
3. Check who is named in the notification order. Both rulings instruct ARCOP’s director general to notify named parties. The 2026 ruling also names the central procurement directorate. The order and public posting establish no delivery time or read receipt. A party can compare its separately received notice with the published decision. [2026 decisions](https://arcop.sn/2026/02/10/decisions-2026/) · [CRD decisions](https://arcop.sn/category/decisions-crd/)

## Read the decision in Core and Bell

Core reads an operator-saved original PDF. The supported layout is a three-page, selectable-text CRD decision with a numbered finding that the appeal is inadmissible (*déclare le recours contentieux irrecevable*). The original ruling dated 1 April 2026 was retrieved from the regulator’s website through a browser. Its account of the proceedings records receipt of the letter on 27 March 2026. Other rulings and layouts require manual review.

1. Open the annual decisions page, find the relevant ruling and save its original PDF. Keep that copy, the local configuration, and the Bell database and feed in a private directory outside the repositories. Direct automated requests to the regulator returned HTTP 406 during the check. [Official decisions](https://arcop.sn/2026/02/10/decisions-2026/)
2. Calculate the original file’s SHA-256 with `Get-FileHash -Algorithm SHA256 ./decision.pdf` in PowerShell or `sha256sum decision.pdf` on Linux. Name your copy `<lowercase-sha256>.pdf`. Set `GOVAPI_SN_DECISION_DIR` to the absolute path of its directory in the environment that starts Core. The digest checks that the saved file still matches the copy you selected.
3. Create a private JSON file like the example below. Copy the numeric part of the decision number exactly, preserving leading zeros. From the passage following *Par lettre reçue le*, copy the incoming letter number and full bidder name. Use ISO dates for receipt of the letter and the date in the decision heading. Replace every illustrative value.

   ```json
   {
     "sn": {
       "my-appeal": "<lowercase-sha256>|999|0812|Société Exemple|2099-03-16|2099-04-04"
     }
   }
   ```

4. Install `pypdf` in the Python environment that runs Core. From its checkout run `python serve.py --plugin plugins/sn.json --status-config /absolute/private/cases.json`. In **Senegal** select **my-appeal**. A local MCP client can also call `get_provider_status(country="sn", alias="my-appeal")`. It returns the finding, the two printed dates and the retrieval method.
5. From Bell run the following command for one organization. Repeating the check on the same saved original keeps a single observation.

   ```sh
   python bell.py --public-case sn --environment prod --organization office --reference my-appeal --core-port 8765 --db /absolute/private/sn.sqlite --output /absolute/private/sn-feed.json
   ```

6. Restart Core with the same options and `--bell-feed /absolute/private/sn-feed.json`. Use the Bell panel or `list_notifications(country="sn", reference="my-appeal")`. The two official dates describe the proceedings. Bell’s separate `observed_at` records when this organization first read the saved decision.

**Software and access.** Core and Bell publish their reader code under Apache-2.0. ARCOP provides public access to the rulings. The reviewed materials did not identify a reuse licence for the original documents, a public API for filing or retrieving an appeal, a delivery-event feed, a TEST service or an independent open-source client for CRD appeals. The reader distributes no original decisions. [ARCOP decisions](https://arcop.sn/category/decisions-crd/)
