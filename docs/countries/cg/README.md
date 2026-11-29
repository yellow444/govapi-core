# Republic of the Congo · SFEC

The SFEC online ERP API lets an authorized business retrieve its certified invoices. Core reads the provider's fiscal certification field for one existing synthetic invoice in the sandbox. SFEC also publishes sample clients. [API and sandbox](https://docs.sfec.gouv.cg/api) · [Client examples](https://docs.sfec.gouv.cg/api/examples)

## Connect one invoice

1. Use an ERP integration approved by DGID for your business. Obtain the API key for the sandbox and the SFEC UUID of an invoice your ERP has already certified there. SFEC restricts the key to the business that owns it. [Credential procedure](https://docs.sfec.gouv.cg/api/authentication)
2. Set `GOVAPI_CG_STATUS_KEY` in the environment of the Core process. In the status configuration file outside the checkout, set `cg` to an object such as `{"pilot-invoice": "<sandbox invoice UUID>"}`. Replace the placeholder locally.
3. Run `python serve.py --plugin plugins/cg.json --status-config <private-file>` from the Core checkout. Select **Republic of the Congo**, select your alias and choose **Check status**. A bot can call `get_provider_status` with country `cg` and the same alias.
4. Read the **fiscal certification** result. Core checks the response UUID and the explicit `certification_status` field before reporting `certified`. A missing invoice, wrong UUID, missing certification field or unfamiliar state yields a lookup error. A successful HTTP response alone cannot establish certification. [Invoice detail contract](https://docs.sfec.gouv.cg/api/invoices)

The single-invoice response also contains tax, buyer, amount, signature and QR data. The adapter discards these fields and exposes just the certification result. It uses the documented sandbox host and the detail endpoint. The operator's sandbox key and a certified synthetic invoice are required for provider verification.
