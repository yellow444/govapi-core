# Grenada · Read an insurance broker notice

A client checking an insurance broker can read what the Grenada Authority for the Regulation of Financial Institutions (GARFIN) said about that broker’s registration. The public notice describes a particular event. For the regulator’s separate list of currently registered firms, use the insurance sector page. [Public notices](https://www.garfin.gd/index.php/publications/warnings) · [Insurance sector](https://www.garfin.gd/index.php/regulated-sectors/insurance)

## Read the notice for free

1. On GARFIN’s **Notices** page, open the relevant **Cancellation of Registration** PDF. Older notices can appear on the next page. Copy the full legal name and the publication key, the path segment immediately before `/download`. [GARFIN notices](https://www.garfin.gd/index.php/publications/warnings)
2. Read the operative sentence. One supported form says the insurance broker’s certificate expired and was not renewed. The other says the broker requested cancellation from a specified date and the broker is no longer authorized. Take the registration event date from that sentence.
3. At the bottom, read the date below the Executive Director’s signature. In the two checked originals, the catalogue labels were dated 6 March 2025 and both signed notices were dated **7 March 2025**. One certificate expired **31 December 2024**. The other broker’s cancellation took effect **27 November 2024**. A public notice does not establish when the broker or a policyholder was contacted. [Official notices](https://www.garfin.gd/index.php/publications/warnings)

## Configure Core

1. Install the PDF reader in Core’s Python environment with `python -m pip install pypdf`.
2. Save `gd-status.json` outside the repositories. Replace the illustrative fields with data from one selected notice. Keep the publication key, the full broker name including punctuation, and the two ISO dates local. Use `expired` for expiry without renewal or `cancelled` for cancellation at the broker’s request.

   ```json
   {"gd":{"my-broker":"02-02-2096-notice-cancellation-of-registration-example|Example Broker Ltd.|expired|2096-01-19|2096-02-03"}}
   ```

3. From Core run `python serve.py --plugin plugins/gd.json --status-config ../private/gd-status.json`. Open the URL printed by the server, select **Grenada → my-broker → Check status**.
4. Use the bridge from the same checkout for the Grenada fields. To install it into a dedicated bridge environment, run `python -m pip install .` from Core. In a connected MCP client call `get_provider_status` with `{"country":"gd","alias":"my-broker"}`. The output gives `notice_dated_on` and either `registration_expired_on` or `cancellation_effective_on`. Core fetches the original public PDF over HTTPS and checks the named broker, the disposition and both dates. A missing or mismatched notice produces an error. [MCP guide](../../../MCP.md)

## Read the first local observation in Bell

1. Leave Core running. In the Bell checkout, run the command below for one organization. Set the Core port to the port shown by Core. Keep the SQLite database and export outside Git.

   ```text
   python bell.py --public-case gd --reference my-broker --organization my-office --environment prod --core-port 8765 --db ../private/gd-bell.sqlite --output ../private/gd-feed.json
   ```

2. Repeat the command with the same paths. Bell preserves the first observation time and adds zero duplicate items. Give a different broker its own archive.
3. Restart Core with the same manifest and configuration, adding `--bell-feed ../private/gd-feed.json`. Call `list_notifications` with `{"country":"gd","reference":"my-broker"}`. The notice date, registration event date and Bell’s local `observed_at` remain distinct. The exported subject uses the local alias.

## Access and source code

The regulator’s notices and insurance register can be read without signing in or paying. GARFIN’s application FAQ separately describes a prescribed form and payment of a registration fee. No applicant-facing API or public TEST account for this insurance workflow was verified. The two public GovAPI components are Apache-2.0. A repository search for GARFIN’s domain and broker notices did not identify another dedicated open-source reader. The original authority notices are linked on GARFIN’s site. An open-data reuse licence was unconfirmed. [GARFIN FAQ](https://www.garfin.gd/index.php/faq) · [Open-source PDF reader and licence](https://github.com/py-pdf/pypdf/blob/main/LICENSE) · [Repository search](https://github.com/search?q=%22garfin.gd%22+%22broker%22+in%3Areadme&type=repositories)

## Track a customs manifest as a carrier

Grenada Customs documents a separate ASYCUDA World client workflow. The indexed pages of the official manual describe the carrier or authorized agent’s actions and illustrate a registry response. The document server reset the connection during this check. Current operator access and any production or TEST integration still require confirmation. [Customs manual](https://asycuda.customs.gov.gd/pdf/Manifest_user_manual_new%20-%20Grenada.pdf)

1. Use the authorized customs client to prepare the manifest and bills of lading or use the XML integration workflow. Storing or importing a document precedes registration. [Manifest preparation](https://asycuda.customs.gov.gd/pdf/Manifest_user_manual_new%20-%20Grenada.pdf#page=9)
2. Open **Cargo Manifest → Manifest → Find**. The manual uses the customs office, voyage number and departure date to retrieve one generated manifest. The finder also offers document status and registration fields. [Finder](https://asycuda.customs.gov.gd/pdf/Manifest_user_manual_new%20-%20Grenada.pdf#page=12) · [Lookup by voyage](https://asycuda.customs.gov.gd/pdf/Manifest_user_manual_new%20-%20Grenada.pdf#page=25)
3. For an authorized filing, **Direct Register** or the register action in the open manifest completes registration. The illustrated confirmation displays the office and a manifest year/number. It offers condensed printing and an email option. The example establishes an on-screen acknowledgement. The screenshot leaves recipient delivery, subsequent customs clearance and release unverified. [Registration and confirmation](https://asycuda.customs.gov.gd/pdf/Manifest_user_manual_new%20-%20Grenada.pdf#page=13)
4. A registered carrier with an existing transaction can compare its finder entry to its local registration acknowledgement. Keep the voyage, transport references, contacts and any printed output local. A supported external status API, public TEST endpoint and independently licensed national filing client were unconfirmed. [Deferred operator check](../../project/HUMAN_TEST_QUEUE.md)

A registered voyage operator can prepare one synthetic MDEX maritime arrival and read its retained TEST receipt in Core, Bell and MCP. [Step-by-step TEST pilot](../dm/MDEX_VOYAGE_TEST.md)
