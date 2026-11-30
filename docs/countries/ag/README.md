# Antigua and Barbuda · Match house bills to their cargo manifest

A carrier can compare a degroupage file with the original cargo manifest before using ASYCUDA World. The original manifest identifies a voyage and lists transport documents. The degroupage file picks one of those documents as the **master bill**, then lists the **house bills** for cargo carried under it. The Antigua and Barbuda Customs and Excise Division publishes both XML layouts in its 11-page *Cargo Manifest XML Message Description*. Pages 4–6 describe the manifest and bill identifiers. Pages 10–11 specify the master reference and the degroupage procedure. [Customs XML description](https://customs.gov.ag/docs/manifest/XML%20manifest%20structure%20-%20ANTIGUA.pdf)

## Try the local check

1. Start Core with `python serve.py --plugin plugins/ag.json`. Open the displayed localhost address and choose **Antigua and Barbuda**.
2. In **Match house bills to a manifest**, choose the [synthetic source manifest](EXAMPLE_MANIFEST.xml) in the first field and the [synthetic house bills](EXAMPLE_HOUSE_BILLS.xml) in the second. Both are small extracts for this check. Keep operational files outside Git.
3. Select **Match master and house bills**. The example yields one master bill and two house bills. The browser checks these relationships without uploading either file. It displays only the number of matching house bills or an explanation of the field to review.
4. In a private copy, change `Reference_number` in the degroupage file and repeat. The selected master must appear exactly once as a bill in the source manifest. Restoring the reference restores the match.

| Source manifest (`Awmds`) | Degroupage (`Awbolds`) | Local check |
| --- | --- | --- |
| `General_segment/General_segment_id` | `Master_bol` | Exact customs office, voyage number and calendar date of departure |
| `Bol_segment/Bol_id/Bol_reference` | `Master_bol/Reference_number` | The selected master matches a single source bill |
| Selected master | Each `Bol_segment/Bol_id` | Distinct house references and line numbers within this file, the published bill nature values and type code format. When a house specifies `Master_bol_ref_number`, it must agree with the selected master |

Use one UTF-8 file of up to 1 MiB in each field. The local reader supports unqualified XML tags and the identifier subset described above. Customs allows degroupage in multiple files with the same master. Core checks one pair at a time. The specification names `asyfci.xsd` in the ASYFCI client. The published PDF inspected here contained zero file attachments. Full-schema validation, carrier authorization, cargo processing and notification require separate evidence.

## Carrier access and deferred acceptance

The published workflow uses **ASYFCI**, the ASYCUDA World client for importing manifest and degroupage XML. Customs specifies that the source manifest must already be **stored or registered** before degroupage. The two local XML inputs document what the carrier prepared. To establish the actual Customs state, an authorized carrier operator must check that same voyage in the Customs client. [Customs message description, pp. 3 and 11](https://customs.gov.ag/docs/manifest/XML%20manifest%20structure%20-%20ANTIGUA.pdf) · [Notice for carrier agents](https://customs.gov.ag/notice/carrier-agents-notice)

The Customs carrier notice directs existing ASYCUDA users to its user acceptance testing server. The notice says that the operator uses their existing account there. Ask Customs to confirm that the account can manage the selected test voyage before using it. [Carrier UAT notice](https://customs.gov.ag/notice/carrier-agents-notice)

**Deferred operator check.** A carrier or carrier agent with Customs authorization for degroupage can request a designated test voyage. In the approved environment, confirm the same customs office, voyage, departure date and master on the stored or registered manifest. Compare the local check with validation in the official client, retain the actual reply privately, then verify whether the client can retrieve the same master or house bill by an authority-assigned reference. Record a provider timestamp or notification only if it appears in that response. GovAPI provides no Customs submission, case status or Bell event for this file check.

**Access and code.** The Customs specification is openly readable and identifies ASYFCI as the official carrier client. Guest access to that client, participant fees, an independent free hosted checker for this national workflow, and an open-source licence for the deployed client remain unverified. GovAPI’s local checker ships under Apache-2.0. [Customs publication](https://customs.gov.ag/docs/manifest/XML%20manifest%20structure%20-%20ANTIGUA.pdf) · [GovAPI licence](../../../LICENSE)

**Verification.** On 30 November 2026 the published PDF was retrieved through a browser. In Chromium the synthetic pair passed, 15 altered inputs were rejected, and restoring the valid pair succeeded. The form made zero HTTP requests during these checks. Switching country cleared both file selections.
