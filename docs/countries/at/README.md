# Austria · Read a signed ERV delivery confirmation

A sending authority whose delivery system routed an item through the Austrian electronic legal communications system (ERV) may already have a signed XML proof. For a ZUSEMSG 2.4 `DeliveryNotification` containing `ERVConfirmedDelivery`, Bell can match the proof to that dispatch and record the signed ERV delivery time. This is a sender-side result. Reading it locally does not access the recipient's Mein Postkorb or acknowledge a letter. [Federal Chancellery specification index](https://www.bundeskanzleramt.gv.at/agenda/digitalisierung/elektronische-zustellung/e-zustellung-technische-informationen.html) · [ZUSEMSG 2.4 §§7 and 9.4](https://www.a-sit.at/wp-content/uploads/2026/05/zusemsg_2.4.0.pdf)

## Import one authority's proof

1. Obtain permission to use the original, unmodified XML proof, the dispatch log and the earlier handover acknowledgement. Record the sender GLN, the application's delivery ID, the delivery system's ID and the destination ERV code independently of the proof. Store these records outside Git. An ERV confirmation records delivery through this route. The receipt does not show that a person opened it.
2. Verify the delivery system's message-signing certificate, chain, revocation status and environment through the operator's established independent channel. Store the verified leaf as a private local PEM and its independently confirmed SHA-256 fingerprint in a separate profile. If the signer is shared and you cannot establish which environment issued the proof, leave it unimported. On the Bell machine install `python -m pip install "signxml>=4.2,<5"`. The archival verifier supports enveloped XAdES XML with RSA-SHA256 or ECDSA-SHA256, SHA-256 digests and local references to the complete receipt and signed properties. It checks the pinned leaf and validity at the declared signing time. Other profiles, unsigned XML and PDF-only proofs require a different verifier.

   ```json
   {"country":"at","environment":"test","certificate":"<absolute external PEM path>","sha256":"<verified fingerprint>"}
   ```

3. Create a second private UTF-8 file for the dispatch using a neutral local alias. Use `test` or `prod` consistently in both files, according to the provisioned signer.

   ```json
   {
     "country": "at", "organization": "pilot-office", "environment": "test",
     "references": {"my-letter": {
       "sender_gln": "<original sender GLN>", "app_delivery_id": "<application delivery ID>",
       "zs_delivery_id": "<handover delivery ID>", "erv_code": "<expected ERV recipient code>"
     }}
   }
   ```

4. From Bell, pipe the verified event to the archive. Keep every path outside the checkouts.

   ```powershell
   python receipt_snapshot.py --config "<mapping.json>" --reference my-letter --input "<proof.xml>" --trust-profile "<signer.json>" | python bell.py --input - --db "<archive.sqlite>" --output "<feed.json>"
   ```

5. Run `python serve.py --plugin plugins/at.json --bell-feed "<feed.json>"` from Core. Open Austria's notifications or use `list_notifications(country="at", reference="my-letter")` in MCP. Each result contains the neutral alias, **ERV delivery confirmed** and the signed timestamp converted to UTC. Repeat imports deduplicate the same event. From Bell, run `python -m unittest discover -s tests -p test_austrian_erv.py -v` with SignXML installed to exercise the offline generated signing fixture.

## Recipient access and existing tools

Companies can use Mein Postkorb in USP to receive government mail. An authorized mail recipient activates automatic collection and a USP administrator configures the certificate. USP documents a TEST/demo service. Fetching a specific message can affect pickup records, so the GovAPI importer reads only a proof already held by the sender. [USP automatic collection](https://www.usp.gv.at/en/mein-postkorb/einstellungen/automatische-abholung.html) · [Official setup and operation guide](https://www.usp.gv.at/dam/jcr%3A0909b669-4372-438f-b3fd-c42a37ffc5f4/Mein_Postkorb_AutomatischeAbholung_HowTo.pdf)

The Federal Chancellery lists **MOA-ZS**, existing open-source sender middleware that processes delivery evidence and status information. Its public source is available for teams planning a full sender integration. Service access still depends on the authority's agreement with a delivery system. [Government description](https://www.bundeskanzleramt.gv.at/agenda/digitalisierung/elektronische-zustellung/e-zustellung-technische-informationen.html) · [MOA-ZS source](https://git.egiz.gv.at/moa-zs/)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
