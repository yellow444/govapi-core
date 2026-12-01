# Bulgaria · Secure Electronic Delivery TEST

An approved institutional sender can look up a previously sent TEST message or send one synthetic message to a controlled institution and follow its opening. The test service uses SOAP 1.1, MTOM and an X.509 message credential over HTTPS. Core uses Windows Communication Foundation for this binding. [Government integration manual](https://iaieu.web.egov.bg/upload/140/30d8ee8fa96af426a3ecddbb2a88235db350fd67/EDelivery%2Bintegration%2B-%2Buser%2Bmanual-v5.6.pdf) · [TEST service metadata](https://edelivery-test-v2.egov.bg/Services/EDeliveryIntegrationService.svc?singleWsdl)

## Look up an existing message

1. Register your institution with eDelivery and arrange approval for its integration certificate in TEST. Use a certificate authorized for sender queries without an individual operator identifier. Install the certificate and its private key in the **Current User → Personal** Windows certificate store. [Agency onboarding](https://iaieu.web.egov.bg/agency-iaieu/horizontalni-sistemi/edelivery/regix.common.info)
2. On Windows with the .NET SDK and .NET Framework 4.8 targeting pack, run `dotnet build adapters/bg-edelivery/GovApi.EDelivery.csproj -c Release` from the Core checkout. Set `GOVAPI_BG_CERT_THUMBPRINT` to the local certificate's SHA-1 thumbprint without spaces. The helper uses the installed private key in place.
3. Outside Git, put `{"bg":{"sample-message":"<existing-sent-test-message-id>"}}` in the local status configuration, substituting the ID from your institution's own sent synthetic message. Start `python serve.py --plugin plugins/bg.json --status-config <absolute-path-to-local-file>`.
4. Select **Bulgaria**, the configured alias and **Check status**. The sender-side query reports **Sent** or **Opened by recipient** based on the service's receipt date. It queries one message and discards recipient identities, titles and contents. Bots can call `get_provider_status` with the same country and alias.

The government’s integration-test client repository is GPL-3.0. That license applies to the client repository, not automatically to the eDelivery service or a separately listed government implementation. The developer portal's record reports the state-commissioned eDelivery project as active with status date 26 May 2022 and version label “eDelivery”; its source link points to a separate government GitLab project. This dated record does not establish that the linked source is the current deployed production or TEST version, nor its license. GovAPI Core's Apache-2.0 license covers its own reader only; it does not license the government service or its implementation. [GPL-3.0 test client](https://github.com/governmentbg/EDelivery.IntegrationClientTest/blob/master/LICENSE) · [Government project record](https://dev.egov.bg/PDev/softwareDevWebConsole.jsf?identSD=134&identVR=53) · [Listed government source](https://git.egov.bg/daeu/edelivery2022/69_04.09.2020)

The official portal currently describes individual registration through a qualified electronic signature or electronic identity. A legal-entity profile requires an already registered individual representative to submit the signed form and wait for administrator activation; the portal says a representative, not a proxy, must currently submit the request. This human portal account is separate from institutional machine integration, which requires the authority to register and authorize its client certificate. No official fee schedule for this messaging service was identified in the checked portal, terms or developer listing; do not infer that the service is free from the public test client or WSDL. [Current portal registration instructions](https://edelivery.egov.bg/) · [Integration-client access prerequisites](https://github.com/governmentbg/EDelivery.IntegrationClientTest#достъп-до-услугата)

The TEST WSDL and local status handling were checked. A provider lookup needs a registered institutional certificate and the sender's own test message.

## Send and follow one controlled TEST message

1. Have the sender’s integration administrator confirm that the approved TEST certificate can send on behalf of the sender institution without an individual `operatorEGN`. Arrange one controlled TEST recipient institution and an authorized recipient employee who can open the synthetic message. Obtain its BULSTAT and electronic subject UUID from the recipient’s TEST profile or the authorized directory. Use the 9- or 13-digit BULSTAT and a lower-case canonical UUID for this pilot. [Agency integration client and onboarding](https://github.com/governmentbg/EDelivery.IntegrationClientTest) · [Manual v5.6, SendMessage and GetSubjectInfo](https://unifiedmodel.egov.bg/wps/wcm/connect/unifiedmodel.egov.bg-1196/14d37c86-dc6e-45ad-8b79-5f778b0b5367/EDelivery%2Bintegration%2B-%2Buser%2Bmanual-v5.6.pdf?CVID=o04lL3-&MOD=AJPERES)
2. Build the WCF helper as above. In the same local process environment set `GOVAPI_BG_CERT_THUMBPRINT`, `GOVAPI_BG_TEST_RECIPIENT_BULSTAT` and `GOVAPI_BG_TEST_RECIPIENT_SUBJECT`. Create a private directory outside Git for this one message. From Core run:

   ```sh
   python serve.py --plugin plugins/bg.json --ssev-test-dir "<private-directory>" --port 8765
   ```

   Add `--status-config "<private-path>/cases.json"` to keep using existing sent-message aliases in this session. The pilot reserves the alias `my-ssev-test`.

3. In **Bulgaria**, choose **Send one TEST message** and confirm. Core calls `GetSubjectInfo` for the configured UUID and checks that the active institutional profile has the expected BULSTAT. It reserves an attempt in the local journal before calling `SendMessage`. The message has a generated test title and fixed synthetic text. Phone, email, service OID and operator EGN are omitted as values. The private journal holds the positive integer assigned by SSeV.
4. Choose **my-ssev-test → Check status**. Core calls `GetSentMessageStatus` with the assigned ID. It matches the ID, recipient profile, generated title and fixed message text. **Sent** means the response contains a send date but no `DateReceived`. After the controlled recipient opens the message, **Opened by recipient** includes the provider's `DateReceived`. An opening time with an explicit offset is displayed in UTC. A time supplied without an offset remains unqualified. [Government manual v5.6, DcMessage and DcMessageDetails](https://iaieu.web.egov.bg/upload/140/30d8ee8fa96af426a3ecddbb2a88235db350fd67/EDelivery%2Bintegration%2B-%2Buser%2Bmanual-v5.6.pdf)
5. Repeated confirmations and restarts reuse the same journal. If the service fails to return an ID, ask the sender's administrator to reconcile the attempt in the TEST mailbox before taking further action. Use a separate journal for a genuinely different operation.

## Record the opening in Bell

Run this command in the Bell checkout while Core is running:

```sh
python bell.py --provider-events bg --reference my-ssev-test --organization local-office --environment test --core-port 8765 --db "<private-directory>/bell.sqlite" --output "<private-directory>/feed.json"
```

Before opening, a successful poll adds zero observations. After opening, Bell saves the provider’s `opened_at` and the UTC time of its own first observation. Repeat the poll and restart Core with the same journal and `--bell-feed "<private-directory>/feed.json"`. Bots can call `get_provider_status(country="bg", alias="my-ssev-test")` and `list_notifications(country="bg", reference="my-ssev-test")`. The certificate, official ID, recipient UUID, BULSTAT, title and message body stay local.

**Verification.** On 30 November 2026 the official TEST single WSDL returned HTTP 200. The .NET Framework 4.8 client compiled, and a local WCF/MTOM exchange exercised the official operation names, parameter order, synthetic send, and sender-side lookup. Chromium confirmed one send. Successive Bell polls added zero, one and zero observations, and the installed MCP returned the same opening after a restart. Credentialed provider acceptance remains open. The sender’s administrator and the controlled recipient can repeat steps 1–5 and compare the provider timestamp with the recipient’s actual opening. [Official TEST WSDL](https://edelivery-test-v2.egov.bg/Services/EDeliveryIntegrationService.svc?singleWsdl)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
