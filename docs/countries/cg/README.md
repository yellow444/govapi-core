# Republic of the Congo · SFEC

The SFEC online ERP API lets an authorized business retrieve its certified invoices. Core reads the provider's fiscal certification field for one existing synthetic invoice in the sandbox. SFEC also publishes sample clients. [API and sandbox](https://docs.sfec.gouv.cg/api) · [Client examples](https://docs.sfec.gouv.cg/api/examples)

## Connect one invoice

1. Use an ERP integration approved by DGID for your business. Obtain the API key for the sandbox and the SFEC UUID of an invoice your ERP has already certified there. SFEC restricts the key to the business that owns it. [Credential procedure](https://docs.sfec.gouv.cg/api/authentication)
2. Set `GOVAPI_CG_STATUS_KEY` in the environment of the Core process. In the status configuration file outside the checkout, set `cg` to an object such as `{"pilot-invoice": "<sandbox invoice UUID>"}`. Replace the placeholder locally.
3. Run `python serve.py --plugin plugins/cg.json --status-config <private-file>` from the Core checkout. Select **Republic of the Congo**, select your alias and choose **Check status**. A bot can call `get_provider_status` with country `cg` and the same alias.
4. Read the **fiscal certification** result. Core checks the response UUID and the explicit `certification_status` field before reporting `certified`. A missing invoice, wrong UUID, missing certification field or unfamiliar state yields a lookup error. A successful HTTP response alone cannot establish certification. [Invoice detail contract](https://docs.sfec.gouv.cg/api/invoices)

The single-invoice response also contains tax, buyer, amount, signature and QR data. The adapter discards these fields and exposes just the certification result. It uses the documented sandbox host and the detail endpoint. The operator's sandbox key and a certified synthetic invoice are required for provider verification.

## Certify one synthetic sales invoice for your organization

1. Obtain a sandbox ERP key for the business. A registered Congolese taxpayer with an NIU requests ERP access in e-Facture, and DGID approves the integration. The key limits access to that business's invoices. The public free portal is an alternative for organizations that enter invoices by hand. SFEC states that the portal, registration and approval procedure have no fee. It publishes source examples in six languages and an OpenAPI reference. A maintained, officially licensed open-source ERP SDK and a per-API-call price were not established in this review. [Access](https://docs.sfec.gouv.cg/api/authentication) · [Portal and fees](https://sfec.gouv.cg/faq) · [Examples](https://docs.sfec.gouv.cg/api/examples) · [API reference](https://docs.sfec.gouv.cg/api/reference)

2. Create a private directory outside Git. Set `GOVAPI_CG_SANDBOX_KEY` to the sandbox key and `GOVAPI_CG_SANDBOX_NIU` to its seller NIU. Generate a fresh synthetic ERP number locally and persist it as `GOVAPI_CG_TEST_INVOICE_NUMBER` in your private settings. The number starts with `GOVAPI-TEST-` followed by 32 lowercase hexadecimal characters. Keep the same number and journal on every restart.

   ```sh
   python -c "import uuid; print('GOVAPI-TEST-' + uuid.uuid4().hex)"
   python serve.py --plugin plugins/cg.json --sfec-sandbox-dir "/absolute/private/sfec"
   ```

3. In **Republic of the Congo → SFEC sandbox certification**, review the fixed 1,000 XAF sales invoice. It has one zero-tax synthetic service line and an anonymous individual recipient. Select **Certify one sandbox invoice** and confirm the browser prompt. Core sends one POST to the sandbox. A 201 receipt must echo the ERP invoice number and supply the fiscal signature, its aliases, the QR field and the certification timestamp. [POST contract](https://docs.sfec.gouv.cg/api/certify)

4. Select **my-sfec-test → Check status**. The POST receipt identifies the invoice by ERP number. Core first reads that number, checks the seller NIU, type, currency, line, totals, certification signature, provider time and explicit `certification_status`, and retains the matching UUID locally. Later reads use that UUID. An invoice with a different identifier, seller, line, amount, time or signature fails the match. The event records fiscal certification by SFEC. Delivery to a buyer requires separate evidence. [GET by number or UUID](https://docs.sfec.gouv.cg/api/invoices)

5. From the Bell checkout, archive the certification twice for the same organization. The first read adds the event with SFEC's timestamp. The second returns the same entry. Keep the database and export outside Git.

   ```sh
   python bell.py --provider-events cg --reference my-sfec-test --environment test --organization local-team --db "/absolute/private/sfec/bell.sqlite" --output "/absolute/private/sfec/feed.json"
   ```

6. Restart Core with the same private settings and `--bell-feed "/absolute/private/sfec/feed.json"`. Open **Republic of the Congo → Notifications**, or call the read-only MCP tools `get_provider_status(country="cg", alias="my-sfec-test")` and `list_notifications(country="cg", reference="my-sfec-test")`. The read-only tools expose the status and the provider's certification time. The ERP number, UUID, NIU, signature and key stay in the operator's environment.

**If an attempt is interrupted.** Core reserves the single attempt in SQLite before contacting SFEC. Restarting or confirming again checks the same operation. A timeout or unusable success response leaves **Outcome unknown**. An explicit client refusal keeps its HTTP code. For HTTP 409, a duplicate number may already exist. Look up the original ERP number in the sandbox account and compare the original document and receipt. Preserve the journal during reconciliation. A new number would identify a separate invoice.

**Verification and deferred taxpayer check.** The sandbox returned HTTP 401 to an anonymous GET. A local transport exercise ran the fixed provider contract through Chromium, Core, Bell and an installed read-only MCP wheel, using a synthetic key and local responses. For provider acceptance, the tax-registered business's authorized ERP operator needs the approved sandbox key, its seller NIU and an unused synthetic invoice number. Complete steps 2–6, compare the receipt with the same sandbox invoice in e-Facture and retain the signature and UUID privately. Expected evidence is one provider-certified invoice, one matching certification time, and one unchanged Bell entry after a repeat. [Sandbox and endpoint overview](https://docs.sfec.gouv.cg/api)
