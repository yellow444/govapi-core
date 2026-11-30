# Uzbekistan · Check a reissued crypto-exchange licence

A licensed exchange can use Core to look up its own published NAPP reissue order following a reorganization or change of address. Both the licence and the regulator’s order have a date. For the two public records checked, one order and licence shared a date. In the other case the licence issue date followed the order by three days. A later suspension or cancellation requires its own evidence. [NAPP public licence register](https://napp.uz/en/pages/erlsp)

## Read one licence

1. Open the English register and find **CRYPTO-EXCHANGE** in the first table. In the same row read the legal name and organizational form, **Licence index and number**, **License issue date**, and the Director’s order in **Grounds and dates for re-issuance, suspension, renewal, termination, cancellation of license**. The separate inactive register is historical. The reader only accepts an explicit order for reorganization or a change of address. [English register](https://napp.uz/en/pages/erlsp)
2. Create a private UTF-8 case map outside Git. Copy the **name** and **organizational form** as separate values exactly as printed. Copy the `CE #` number including the space, then convert the printed issue date from `DD.MM.YYYY` to `YYYY-MM-DD`. The following example is fictional.

   ```json
   {"uz":{"my-exchange":"CE #9999|Fictional Example Exchange|Limited Liability Company|2024-04-12"}}
   ```

3. Install `beautifulsoup4` in the Python environment running Core. From the Core checkout, run the command below, then select **Uzbekistan → my-exchange → Check status**. Core requests a fixed HTTPS address without sending the licence number, name or alias to NAPP. It matches the row locally and returns the published reason, `order_date`, `licence_issue_date` and `retrieval=live`.

   ```console
   python serve.py --plugin plugins/uz.json --status-config "<private cases.json>"
   ```

4. To preserve the evidence behind an observation, save the original English HTML response outside Git, compute its SHA-256 and store it as `<digest>.html` in a private directory. Set `GOVAPI_UZ_NAPP_DIR` to that directory and append `|<digest>` to the same selector. Core verifies the original bytes before parsing and reports `retrieval=operator-saved`. The digest checks local integrity. Record the source URL and retrieval time locally. A saved edition allows the same licence observation to be reopened after the online register changes.
5. From the Bell checkout, run the following command against the local Core. A repeat keeps the first UTC observation. Restart Core with the same private mapping and `--bell-feed "<private feed.json>"`. A connected MCP client can read `get_provider_status(country="uz", alias="my-exchange")` and `list_notifications(country="uz", reference="my-exchange")`. Bell’s `observed_at` describes when this organization read the register. The register does not document when a decision reached the applicant.

   ```console
   python bell.py --public-case uz --reference my-exchange --organization local-office --environment prod --db "<private office.sqlite>" --output "<private feed.json>"
   ```

## Submit and check as the licence holder

Only legal entities resident in Uzbekistan may apply to provide these crypto-asset services. NAPP’s Licensing and Permissive Procedures Department receives applications and maintains the licence register. The head of the applicant confirms the documents. NAPP lists email, postal delivery and presentation in person for an application or reissue with the supporting documents. No fee is charged to consider the application. Separate state licence fees apply. For the decision to issue or refuse a licence, the agency specifies 20 working days. The published row records a past decision. Application progress and delivery to a company require evidence associated with its own filing. [NAPP licensing procedure, application forms and fees](https://napp.uz/en/pages/service-providers)

An authorized employee of a resident exchange can compare their own reissue decision and licence with the same row and with both dates in Core and MCP. They can separately check the receipt or message actually delivered to the company and note the recipient role, reference and delivery time, if present. Keep original orders, contacts, references and documents local. This operator check is deferred.

## Other ways to check

- Anyone can read the English NAPP register in a browser without signing in. The agency also links licence images. A public source-code repository or reusable software/data licence for this register was not identified in the reviewed sources. The read-only status lookup uses the same free public page. [NAPP register](https://napp.uz/en/pages/erlsp)
- The government’s electronic licensing portal supports filing and tracking for individuals and legal entities where a service is offered. MyGov also publishes applicant tracking instructions and lists its and Adliya Plus mobile services. The interagency platform describes government data exchange. Those publications establish neither third-party access to an exchange’s private NAPP case nor a licence-specific notification API. [Electronic licensing](https://gov.uz/en/pages/Elektron_litsenziyalash_tizimi) · [MyGov applicant tracker](https://my.gov.uz/ru/page/checking-status-application) · [MyGov mobile services](https://my.gov.uz/ru/page/mobile-apps) · [Interagency platform](https://dgov.uz/en/solution/detail/16/)
