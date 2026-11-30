# Benin · one synthetic e-MECeF TEST sale

A taxpayer or software supplier developing a *Système de Facturation d’Entreprise* (SFE) can create one draft sale and obtain its fiscal security elements after a separate confirmation. Core uses the DGI developer host. An approved developer account, a TEST bearer token and the assigned issuer IFU and device NIM are required. The DGI describes its online e-SFE service as free. Its registration and software approval procedures still apply. [DGI portal and onboarding](https://e-mecef.impots.bj/) · [Developer account request](https://developper.impots.bj/sygmef-emcf/registration) · [DGI information leaflet](https://api.impots.bj/media/616853eb7b6c7_Plaquette%20emecef.pdf)

## Create, check and confirm

1. The authorized SFE integrator creates a private directory outside Git. Set `GOVAPI_BJ_TEST_IFU`, `GOVAPI_BJ_TEST_NIM` and `GOVAPI_BJ_TEST_TOKEN` in the Core process environment from local protected settings. Start Core from its checkout with `python serve.py --plugin plugins/bj.json --emecef-test-dir PRIVATE_DIRECTORY`. Open the displayed loopback address and choose **Benin**.
2. Choose **Create one TEST sale** and confirm. Core first checks the issuer and device on `GET /api/invoice`. It submits a single synthetic FV sale of 100 XOF in tax group A to `POST /api/invoice`, with one locally generated item code. The returned UID and total bind the creation response to this attempt.
3. Select **my-emecef-test → Check status**. Core checks the issuer, device and exact UID in the pending list and reads the sale at `GET /api/invoice/{uid}`. It compares the unique item code, name, quantity, price, tax group and operator. A missing or ambiguous pending entry does not demonstrate cancellation or fiscal confirmation.
4. Choose **Confirm the TEST sale** and confirm the dialog separately. After a fresh check, Core sends one bodyless `PUT /api/invoice/{uid}/confirm`. The response must contain the selected NIM, the grouped DGI fiscal code, QR content, FV counters and the printed date/time. Core checks the code format, counter order and calendar time. Independent QR or cryptographic verification remains with the operator. A returned UID must match. The older published Python SDK model omits that optional UID. Core can also bind that response by its synchronous call to the exact confirmed path and the matching NIM. Keep all raw values private. The separate provider cancellation operation is available in the official SDK. [DGI SDK and wire examples](https://developper.impots.bj/sygmef-emcf/authorized/Sdk.html)

Core reserves creation and confirmation separately before either write. Repeated clicks, restarts and uncertain responses cannot resend a reserved mutation. An unknown outcome calls for reconciliation in the developer account. Keep the original journal. For a read-only restart, keep the same local issuer, device and journal and omit the token. Confirmed security elements can then be read from the saved journal. The transport sends no customer contact or personal purchase details.

## Bell and read-only MCP

From the Bell checkout, with Core running, use the command below. Choose a local organization alias and private database and export paths. Bell can observe a confirmed sale after Core has matched the original gateway response. Repeating the import keeps its initial local observation time.

```sh
python bell.py --provider-events bj --environment test --reference my-emecef-test --organization my-office --core-port CORE_PORT --db PRIVATE_DB --output PRIVATE_FEED
```

Restart Core with the same settings and `--bell-feed PRIVATE_FEED`. A bot uses `get_provider_status(country="bj", alias="my-emecef-test")` and `list_notifications(country="bj", reference="my-emecef-test")`. The latter returns Bell’s first observation time. DGI’s printed fiscal time is retained privately in the journal. The gateway receipt does not establish delivery to a customer or payment.

## Access, alternatives and deferred acceptance

The official SDK page and Python ZIP were publicly readable without registration. DGI publishes source downloads and examples for Java, C#, JavaScript, Python and PHP, and the page reserves rights. The Python package includes licenses for bundled dependencies. A separate permissive license for DGI’s generated client was not established. An independent Node.js invoice API also publishes its source for message creation, validation, cancellation and tracking. Its repository did not declare a license in GitHub’s license metadata. Hosted pricing was not established. [Official SDKs](https://developper.impots.bj/sygmef-emcf/authorized/Sdk.html) · [DGI Python SDK source](https://developper.impots.bj/sygmef-emcf/authorized/python-sdk.zip) · [Independent StandardizedInvoice project](https://github.com/ZaidMazou/standardizedInvoice)

The automated check uses a local replay of the public formats. For a credentialed TEST check, the DGI-approved integration operator uses their developer account’s IFU, NIM and token and confirms the two permitted steps once each. Compare the created UID and 100 XOF total, the selected pending sale, the DGI code, timestamp, counters, QR content and NIM with the original response and developer portal. Check any customer receipt independently. Keep the private journal, token, reference, raw receipts and screenshots outside Git. [DGI developer registration](https://developper.impots.bj/sygmef-emcf/registration) · [DGI standardized invoicing guide](https://api.impots.bj/media/62b9ccd77489a_GUIDE%20DE%20FACTURATION%20NORMALIS%C3%89E.pdf)
