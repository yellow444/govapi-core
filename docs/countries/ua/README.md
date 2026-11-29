# Ukraine · Follow a public procurement complaint

An organization or its bot can follow a formal complaint about a tender or award in Prozorro. A public GET returns the published stage. When the record includes a submission, decision or cancellation date, Bell can archive that milestone for the same complaint. The public register and its API implementation are available to other integrators. [Tender complaint API](https://prozorro-api-docs.readthedocs.io/uk/latest/tendering/basic-actions/complaints-tender.html) · [Award complaint API](https://prozorro-api-docs.readthedocs.io/uk/latest/tendering/basic-actions/complaints-award.html) · [Prozorro source, Apache-2.0](https://github.com/ProzorroUKR/openprocurement.api)

1. From a published complaint record, obtain the internal tender ID and complaint ID. For a challenge to an award, also take its award ID. Each is a 32-character lowercase hexadecimal ID. The public-facing tender number beginning with `UA-` is a different field. Choose a fixed local alias for this complaint.
2. Outside both repositories, save a UTF-8 JSON mapping such as `{"ua":{"my-complaint":"<tender-id>/<complaint-id>"}}`. For an award complaint use `<tender-id>/<award-id>/<complaint-id>`. Keep the alias assigned to the same record for the life of its archive.
3. From Core run `python serve.py --plugin plugins/ua.json --status-config "<mapping.json>"`. Choose **Ukraine → my-complaint → Check status**. A connected bot can call `get_provider_status(country="ua", alias="my-complaint")`. Core reads the matching published complaint and discards names, contact details and documents.
4. With Core running, use Bell to archive the dates present on that record. Use local paths for the database and feed.

   ```powershell
   python bell.py --provider-events ua --reference my-complaint --environment prod --organization pilot-office --db "<archive.sqlite>" --output "<feed.json>"
   ```

5. Restart Core with its original options and `--bell-feed "<feed.json>"`. Open the Ukraine notifications pane or call `list_notifications(country="ua", reference="my-complaint")`. Re-importing the same dated milestone leaves one entry. An empty event list means that the API response contained none of the three supported dates. [Official complaint fields](https://prozorro-api-docs.readthedocs.io/en/master/standard/complaint.html)

The adapter supports published formal complaints. Initial filing goes through the participant's authorized procurement platform. The read and archive paths were exercised with synthetic replies. A live read from this host remains pending access to the public endpoint and a published record. Diia document sharing is a separate partner program. [Prozorro](https://prozorro.gov.ua/en) · [Diia partner integration](https://integration.diia.gov.ua/en/home.html)
