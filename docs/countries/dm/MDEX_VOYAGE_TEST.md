# Submit one synthetic CARICOM voyage in MDEX TEST

A registered **voyage operator** can prepare one Maritime Notice v4 arrival from Bridgetown, Barbados, for Roseau (Dominica), Saint George’s (Grenada) or Castries (Saint Lucia). Select the destination’s country profile in Core. The pilot makes a TEST notice-ID request and a TEST manifest upload after one confirmation. The operator’s retained response can then be read by a person or a read-only MCP client. [Operator onboarding](https://info.carimdex.org/) · [OpenAPI](https://api.carimdex.org/openapi/v1.json) · [Official seaport lookup](https://carimdex.org/CARICOM_MDEX_Reference_Seaport_Lookup.xlsx)

## Prepare a controlled voyage

1. Use the voyage operator’s own approved synthetic TEST scenario, assigned voyage-operator ID and MDEX API key. Confirm the operator controls the account’s receipt mailbox, any configured forwarding destinations and the mailbox entered below. The operator and its TEST vessel must be authorized for the chosen journey. Flight submissions, agents acting for other operators and production filings are outside this pilot. The portal’s TEST admission procedure asks operators to complete two valid submissions before requesting approval for live operation. Core handles one voyage and makes no approval request. [Account and approval guide](https://info.carimdex.org/)
2. In a private directory **outside every Git checkout**, create `synthetic-voyage.json`. Set the fields below using the operator’s sanctioned test data. Synthetic registration and voyage identifiers start with `TEST` and contain upper-case letters or digits. Use UTC with seconds for all times. Keep account identifiers, mailbox and API key on the operator’s machine. Sample placeholders below must be replaced.

   ```json
   {
     "destination": "dm",
     "voyage_number": "<synthetic voyage number>",
     "vessel_registration": "<synthetic registration>",
     "created_utc": "<YYYY-MM-DDThh:mm:ssZ>",
     "departure_utc": "<YYYY-MM-DDThh:mm:ssZ>",
     "arrival_utc": "<YYYY-MM-DDThh:mm:ssZ>",
     "receipt_mailbox": "<operator-controlled mailbox>",
     "voyage_operator_id": 0,
     "synthetic_only": true,
     "operator_controls_all_recipients": true
   }
   ```

   Replace `0` with the assigned positive integer. Choose `dm`, `gd` or `lc`. Core creates a fixed XML notice with one fictitious crew member, a synthetic document, zero passengers and no cargo. Both XML contact addresses use the same controlled mailbox. The template accepts no person names, document numbers, rosters, attachments, free-form XML or additional email addresses. The published v4 rules require a notice ID for every REST upload. [Original business rules, CMDE-0002/0003](https://carimdex.org/CARICOM_MARITIME_Maritime_Business_Rules_v4.0.0.xlsx) · [Original XML schema](https://carimdex.org/CARICOM_Maritime_Notice_Schema_v4_0_0.xsd)

3. Set `GOVAPI_MDEX_TEST_KEY` in the process environment through your local secret manager. Start Core with the country matching the template, for example `python serve.py --plugin plugins/dm.json --mdex-test-dir /private/caricom`. Use `plugins/gd.json` or `plugins/lc.json` for the other arrivals. Select **my-mdex-test** to see `Prepared`. A status read sends no data to CARICOM.
4. In the country interface select **Submit one TEST arrival**. Confirm the prepared voyage and controlled mailbox. The transport constructs both destination URLs and sets `sandbox=true` on each. A shared MDEX key also works on the production route, where this flag defaults to false. The pilot offers no host override, redirect, automatic retry or choice of environment. [Published request parameters](https://api.carimdex.org/openapi/v1.json)
5. The notice-ID request carries the original synthetic voyage number, vessel and schedule. Core embeds the returned notice ID in the XML and binds the exact uploaded bytes to the operator and voyage. It accepts a receipt only for `VOYAGE`, `sandbox=true`, the configured voyage operator, an exact `referenceId` match to this notice and a nonzero transaction UUID. OpenAPI defines `referenceId` as a string without guaranteeing an echo. The holder must verify its value on their own first response. A different value leaves the result unconfirmed. Keep the private `mdex-test.sqlite3` journal with the travel template. It retains the upload bytes and the original parsed JSON response if received.
6. Read **my-mdex-test** again. The retained upload status can be `SUCCESS`, `INCOMPLETE` or `FAILED`. `receiptEmailSuccessful` reports MDEX’s own sending result. Only the recipient’s mailbox can establish receipt. The reviewed public API publishes no later transaction-status GET or webhook. MCP uses `get_provider_status` with the same destination and alias. The local reader also works after restarting without the key. [Response fields and operations](https://api.carimdex.org/openapi/v1.json)

## Read one receipt with Bell

From the Bell checkout, run `python bell.py --mdex dm --reference my-mdex-test --environment test --organization test-operator --db /private/caricom/bell.sqlite3 --output /private/caricom/bell.json` against the running local Core. Select the same destination in both commands. Use the CLI’s `--core-port` when Core is on another port. Bell records the time your organization first observed the correlated receipt. Synchronizing it again preserves that time. A journal without a confirmed receipt has no Bell event. [Bell](https://github.com/yellow444/govapi-bell)

Restart Core with the same `--mdex-test-dir` and add `--bell-feed /private/caricom/bell.json`. Select the alias or call `list_notifications` with `country=dm` and `reference=my-mdex-test`. When a national service and MDEX both have archives, the alias selects the MDEX receipt. The operator can reopen the journal and Bell export without an API key or another network request to MDEX.

## Recover an interrupted attempt

Each POST is preceded by a committed journal entry. Concurrent confirmations, later clicks and process restarts cannot repeat either POST in the same journal. If `Notice ID request outcome unknown` or `Manifest upload outcome unknown` appears, preserve the directory. The authorized operator should reconcile the original voyage, notice and transaction in the MDEX portal or with its support. Replacing the journal to repeat an uncertain voyage risks a duplicate. [MDEX portal](https://carimdex.org/) · [Holder checks](../../project/HUMAN_TEST_QUEUE.md)

## Evidence and reuse

Local provider replay tested both requests, the retained receipt, rejection of a wrong environment, operator, notice or transaction, repeated confirmations and restart. The operator-facing port selections come from the official seaport workbook. On the same generated synthetic XML and unmodified published XSD, .NET’s XML schema validator reported zero errors. libxml2 rejected the version, vessel identifier and two email elements because the published patterns use `^` and `$`. Provider acceptance, the returned reference format and actual email delivery await the voyage operator’s TEST. [XML schema](https://carimdex.org/CARICOM_Maritime_Notice_Schema_v4_0_0.xsd) · [Human test queue](../../project/HUMAN_TEST_QUEUE.md)

GovAPI Core and Bell publish their code under Apache-2.0. CARICOM makes its API description, business rules and XSD publicly readable. The OpenAPI metadata specifies no software licence. The earlier search for public repositories mentioning `carimdex.org` or CARICOM MDEX found no dedicated public SDK. Carrier pricing and provider-document redistribution rights remain unconfirmed. [Core licence](../../../LICENSE) · [Bell licence](https://github.com/yellow444/govapi-bell/blob/main/LICENSE) · [CARICOM resources](https://info.carimdex.org/)
