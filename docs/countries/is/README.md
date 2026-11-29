# Iceland · Digital Mailbox document registration receipt

An approved public document provider registers a reference with `POST /api/v1/documentindexes`. Its synchronous response identifies the owner and document and indicates whether registration succeeded. A document with a future publication date becomes visible later. Recipient access is a separate action. [Skjalatilkynning contract](https://docs.devland.is/products/postholf/postholf-02-interface-skjalatilkynning.md)

1. From your institution's existing integration, obtain the original JSON registration response for one document and one recipient. Use an approved test record first. Verify that it came from the registration operation. Bell accepts a one-entry array with the registration-specific `wantsPaper` field. [Official integration guide](https://docs.devland.is/products/postholf.md)
2. In a file outside both repositories, map the record to a local alias, for example `{"country":"is","organization":"sample-office","environment":"test","references":{"sample-document":{"document_id":"<sender-document-id>","owner_kennitala":"<ten-digit-owner-kennitala>"}}}`. Use a lasting alias independent of both identifiers. Keep this mapping and original response local.
3. From Bell, substitute absolute external paths for the files below. Only the matched document's alias, registration result and local observation time enter the archive.

   ```shell
   python receipt_snapshot.py --config "<mapping.json>" --reference sample-document --input "<registration.json>" | python bell.py --input - --db "<iceland.db>" --output "<iceland.json>"
   ```

4. Start Core with `python serve.py --plugin plugins/is.json --bell-feed "<iceland.json>"` and select **Iceland**. The read-only tool accepts `list_notifications(country="is", reference="sample-document")`. The result is `reference-registered` or `registration-rejected`. Its `observed_at` comes from the first successful Bell import of that state. The original response contains no provider event timestamp.

The publisher's `POST /api/v1/documentindexes/read` marks a document as read after it was opened elsewhere. The Skjalaveita callback serves document content when the mailbox requests it. The published sender contract does not specify a single-document GET for recipient delivery or opening. Digital Iceland publishes a working sample for provider integrations. [Publisher methods](https://docs.devland.is/products/postholf/postholf-02-interface-skjalatilkynning.md) · [Document provider callback](https://docs.devland.is/products/postholf/postholf-03-interface-skjalaveita.md) · [Public provider sample](https://github.com/digitaliceland/postholf-demo)
