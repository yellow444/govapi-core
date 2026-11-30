# Check a regulated provider with a local MCP client

Suppose your organization is checking an e-money provider in Kuwait. You want to know which service class the Central Bank currently lists and when your team first saw that class. You can try the first part in a browser before installing anything.

1. Open the Central Bank's English register. Find the company's full heading and read **Service Type** in that same card. The bank distinguishes large and small e-money providers. [CBK register](https://www.cbk.gov.kw/en/supervision/regulated-entities/e-payment-of-funds-companies/emoney-services-providers)
2. Map the company name in the heading to a private alias such as `my-provider`. Leave out the list number printed before the name. Start Core and check the result. Connect Bell for one organization, poll once, then reconnect Core with the saved feed. [Kuwait setup](kw/README.md)
3. Connect a local MCP client. Ask it to call `get_provider_status(country="kw", alias="my-provider")` and report the class it reads. Then call `list_notifications(country="kw", reference="my-provider")` and report the first observation time. Polling the same class again keeps that time. The register supplies the class. Your Bell archive supplies the timestamp. [MCP setup](../../MCP.md)

**Need the date of a licensing decision?** Uzbekistan’s NAPP register publishes an order date for certain exchange licence reissues. Follow the Uzbekistan setup and use `get_provider_status(country="uz", alias="my-exchange")`. For a checked address change, the order was dated 9 October 2026 and the reissued licence 12 October. An exchange that needs proof of when the order reached it can check its own correspondence. [Uzbekistan setup](uz/README.md) · [NAPP register](https://napp.uz/en/pages/erlsp)
