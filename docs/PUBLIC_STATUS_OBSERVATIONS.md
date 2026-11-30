# Follow a published case with Bell

A resident or organization can follow one published record from each of four registers without a government account. Bell archives the first time it reads each distinct published status for an alias. The time comes from the observer’s clock. Transitions between reads can be missed, and revisiting a previously seen status preserves the first observation.

| Country | Record and authority | Published vocabulary |
| --- | --- | --- |
| Australia | Development application, New South Wales | NSW planning stage and a recognized decision when determined. [Country guide](countries/au/README.md) |
| New Zealand | Regional resource consent, Environment Canterbury | Council application and consent stages. [Country guide](countries/nz/README.md) |
| Latvia | BIS national construction case list | Construction stage from the national open data portal. [Country guide](countries/lv/README.md) |
| Estonia | Citizens’ initiative, Rahvaalgatus | Initiative phases from draft discussion to conclusion. [Country guide](countries/ee/README.md) |
| Denmark | Parliamentary resolution proposal, Folketinget | Original Danish resolution status. [Country guide](countries/dk/README.md) · [Folketinget case status vocabulary](https://oda.ft.dk/api/Sagsstatus) |

1. Choose a particular published record in the country guide. Create a JSON mapping outside both repositories, using a neutral alias such as `my-case` and the record’s exact provider reference. For example, the shape for New Zealand is `{"nz":{"my-case":"<CRC number from the council>"}}`. Use a separate alias for each record.
2. From the Core checkout run `python serve.py --plugin plugins/nz.json --status-config "<mapping.json>"`. Keep Core running on its default loopback port, 8765.
3. From the Bell checkout run the following command. Use `--public-case au`, `dk`, `ee` or `lv` for a case in the corresponding registry. Each archive belongs to one country, organization and environment.

   ```sh
   python bell.py --public-case nz --reference my-case --organization local-office --environment prod --db "<canterbury.db>" --output "<canterbury.json>"
   ```

4. Restart Core with the same flags and add `--bell-feed "<canterbury.json>"`. Open **New Zealand → Notifications**, or call `list_notifications(country="nz", reference="my-case")` from an MCP client. Run the Bell command again to observe the current status. A temporary provider error leaves the archive intact.

The observation route accepts only fixed aliases in the live public register. The rotating `public-example` is for exploring the current country view. The archive retains a local fingerprint to detect an alias being reassigned, so choose a new alias to follow a different record. Only the alias, approved status and observation time leave Bell in the exported items. A newly introduced status needs review before it can be archived.
