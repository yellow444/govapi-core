# Sweden · Read a Mina meddelanden TEST delivery

An enrolled public sender can ask its intermediary whether a previously dispatched digital letter reached the recipient's mailbox operator. Core uses the Message v3 SOAP operation `checkDistributionStatus` for a single-recipient distribution addressed to an organization. The three supported outcomes are pending, delivered to the mailbox operator, and digital delivery failed. A delivered outcome gives no indication that anyone opened the letter. [Digg's explanation of the delivery chain](https://www.digg.se/digitala-tjanster/digital-post/digital-post-for-dig-som-offentlig-aktor/teknisk-beskrivning-av-digital-post) · [Sender contract §3.4.2](https://www.digg.se/download/18.4108354619edc5db0f8f3/1790239037722/SOAP-API-senderdispatcher.pdf) · [Official WSDL/XSD](https://public.minameddelanden.se/wsdl/)

## Check one existing distribution

1. The authorized sender needs a TEST client certificate, a configured sender organization and an existing distribution for one recipient organization. Use the identifier returned for the original dispatch. Digg coordinates onboarding and technical tests with Skatteverket. An organization receiving letters in a digital mailbox does not thereby acquire sender credentials. [TEST onboarding](https://www.digg.se/digitala-tjanster/digital-post/digital-post-for-dig-som-offentlig-aktor/anslut/genomfor-tekniska-tester)
2. In Core's local environment set `GOVAPI_SE_SENDER` to the sender identifier and `GOVAPI_SE_TEST_CERT` and `GOVAPI_SE_TEST_KEY` to absolute paths outside the checkouts for the PEM certificate and key. Set `GOVAPI_SE_TEST_KEY_PASSWORD` locally if the key is encrypted. Both organization identifiers use the WSDL's 12-digit organization format beginning with `16`.
3. Outside the repositories, write a private UTF-8 mapping such as `{"se":{"my-letter":"<distribution ID>|<recipient organization ID>"}}`. Reserve the neutral alias for that dispatch. From Core run `python serve.py --plugin plugins/se.json --status-config "<mapping.json>"`. In the Sweden view select `my-letter` to read its current distribution status. An attached MCP client can use `get_provider_status(country="se", alias="my-letter")`.
4. To retain the first local observation of each outcome, leave Core running and run the following command from Bell. The archive is scoped to one organization and TEST.

   ```powershell
   python bell.py --provider-events se --reference my-letter --environment test --organization pilot-office --db "<archive.sqlite>" --output "<feed.json>"
   ```

5. Restart Core with the same options plus `--bell-feed "<feed.json>"`. The Sweden notifications pane and `list_notifications(country="se", reference="my-letter")` now read the archive. Repeating a status lookup retains the first observation timestamp. The provider does not supply an event time in this response.

The adapter uses the exact published TEST address `https://notarealhost.skatteverket.se/webservice/mmacc/Message/v3`. Its name is literal. It posts only the SOAP status operation and discards response data after checking the recipient. A SOAP fault can mean the original distribution has not entered processing yet. Retry later. Multiple recipients, paper routing and unrecognized results produce no Bell entry. Local tests use a synthetic transport fixture. A live TEST result requires the sender's certificate and an existing distribution. [Digg TEST endpoints](https://www.digg.se/digitala-tjanster/digital-post/digital-post-for-dig-som-offentlig-aktor/sa-har-funkar-det/teknisk-beskrivning-av-digital-post/testmiljoer-for-digital-post)

## Free and open alternatives

For an eligible company wanting to read its mail, the official business portal lists free mailbox choices, including Min myndighetspost. For integration teams, Sundsvall municipality publishes its Digital Mail Sender under MIT as part of its Messaging system. That code and Digg's public contracts can be studied independently of sender enrollment. [Mailbox options](https://verksamt.se/en/about-verksamt/contact/digital-mailbox) · [Sundsvall's MIT source](https://github.com/Sundsvallskommun/api-service-digital-mail-sender)

## Cross-border VAT registration

A supplier can check a customer through the Commission’s VIES service in Core or MCP. The guide includes a free hosted TEST example and setup for the supplier’s own transaction. [Check a counterparty’s VAT registration](../VIES.md)
