# Nigeria · NAFDAC Greenbook drug registration

A certificate holder can check how the National Agency for Food and Drug Administration and Control (NAFDAC) lists a particular approved drug registration. Core displays the status **Drug registration marked Active in Greenbook** and the provider’s **Approval Date**. The same public lookup is available to anyone without an account or fee. [NAFDAC Greenbook](https://greenbook.nafdac.gov.ng/)

## Match your registration

1. On the Greenbook homepage, enter the NAFDAC registration number (NRN) from the certificate. Select the matching number in the results. Compare the applicant, product and approval date with the certificate. Note the numeric record identifier at the end of the website’s `/products/details/` link. NAFDAC assigns each NRN to one approved product. The date on the certificate pins this lookup to the dated approval shown in the register. The NRN alone cannot identify a particular renewal application. [Certificate terms, paragraph 11](https://nafdac.gov.ng/wp-content/uploads/Files/Resources/Note_To_Industry_2024/TERMS-OF-USE-OF-NAFDAC-CERTIFICATE-OF-PRODUCT-REGISTRATION.pdf)
2. Create a JSON file outside the checkout with `{"ng":{"my-registration":"<record-id>|<NRN>|<YYYY-MM-DD>"}}`. Keep the identifiers, certificates and any applicant correspondence in your private files.
3. From Core, run `python serve.py --plugin plugins/ng.json --status-config "<private-path>/cases.json" --port 8765`. Open the loopback interface, choose **Nigeria**, select **my-registration**, and check the status. An installed MCP client can call `get_provider_status(country="ng", alias="my-registration")`.
4. Compare the returned approval date with the one on the certificate. Core uses the Greenbook website’s own filtered JSON lookup. It requires a single search result, the same record identifier, NRN and date, the **Drugs** category, and the literal published **Active** status. A changed date, unknown state or ambiguous result requires reviewing the card again. This lookup describes the agency’s record of registration. A physical pack’s authenticity, a later renewal application and receipt of a certificate each need their own evidence. [NAFDAC verification portal](https://services.nafdac.gov.ng/) · [Applicant registration and renewal portal](https://registration.nafdac.gov.ng/Home/)

## Follow one registration in Bell

With Core running, execute the following in the Bell checkout. Store the organization’s database and feed outside both repositories.

```sh
python bell.py --public-case ng --reference my-registration --organization local-office --environment prod --core-port 8765 --db "<private-path>/registration.sqlite" --output "<private-path>/registration-feed.json"
```

Repeat the command to poll again. Restart Core with the original configuration and add `--bell-feed "<private-path>/registration-feed.json"`. Use the interface or `list_notifications(country="ng", reference="my-registration")`. Bell reports the UTC time it first observed the selected public status. Core returns the registration’s approval day separately. A new approval date needs a new archive.

## Applicant access and alternatives

To submit or track a pending application, the applicant signs in to NAPAMS, completes the registration form and pays the applicable fee. In **Applications → Submitted Applications**, the applicant can check processing status. NAFDAC also provides a public product lookup. For acceptance on a holder’s own case, the holder or authorized representative should compare the issued certificate and corresponding NAPAMS entry with the displayed Greenbook result. [NAPAMS instructions and free lookup](https://registration.nafdac.gov.ng/Home/) · [Registration directorate](https://nafdac.gov.ng/about-nafdac/nafdac-organisation/directorates/drug-regulations-registration-drr-directorate/)

VerifyNG, an independent consumer verification project, publishes source code that includes a simulated product list. Its repository had no identified reuse licence at the time of review. Public source for the deployed Greenbook backend was not established. The official website reserves copyright. GovAPI’s Apache-2.0 licence applies to its reader and Bell integration. [VerifyNG repository](https://github.com/NANA-hq/VerifyNG) · [VerifyNG server implementation](https://github.com/NANA-hq/VerifyNG/blob/main/server.ts) · [Greenbook and copyright notice](https://greenbook.nafdac.gov.ng/) · [GovAPI licence](../../../LICENSE)


On 30 November 2026, anonymous reads matched three distinct official product cards to three separately filtered JSON results. Each record marked the registration Active. Two showed approval on 17 December 2021 and the third showed 2 December 2021. All three went through Chromium, two Bell polls and the installed read-only MCP bridge after restart. Each archive kept one observation and its original UTC timestamp. A regression check also rejected an archived observation when its configured alias pointed at a different approval date.
