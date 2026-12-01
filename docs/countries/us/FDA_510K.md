# Read a published FDA 510(k) decision

Core can look up one exact K-number in the FDA's public openFDA 510(k) dataset. This is a published-record snapshot: the dataset is updated monthly and does not report active review progress, deliver an FDA decision letter, or confirm that a submitter received a letter. FDA describes an SE decision as a substantial-equivalence clearance; Core does not label it as general FDA approval. [openFDA 510(k) overview](https://open.fda.gov/apis/device/510k/) · [FDA 510(k) process](https://www.fda.gov/medical-devices/premarket-notification-510k/510k-submission-process)

1. Use a K-number from your own FDA submission records or the FDA's public database. Keep it in your local status configuration under a neutral alias. `K123456` below is only a format example, not a verified record:

   ```json
   {"us":{"my-device":"fda510k:K123456"}}
   ```

2. Load `plugins/us.json` and the local status configuration. In the directory select **United States**, select the alias, and read its status. The read-only MCP tool accepts `get_provider_status(country="us", alias="my-device")`. The FDA route needs no API key for occasional reads; openFDA documents a no-key limit of 1,000 requests per IP address per day. [API authentication and limits](https://open.fda.gov/apis/authentication/)

The reader makes one bounded HTTPS query for the exact `k_number`, requests at most two rows to check uniqueness, and returns only a recognized decision code, decision date, received date, dataset update date when available, and Core read time. It discards applicant, contact, device description, and other source fields. An absent record, duplicate/mismatched row, invalid date, or unrecognized decision code is not treated as an active or pending case state. The returned FDA source and CC0 terms links support attribution; the FDA requests credit when reusing openFDA data. [Searchable fields](https://open.fda.gov/apis/device/510k/searchable-fields/) · [openFDA terms](https://open.fda.gov/terms/)

This is a read-only public dataset route. It does not submit a 510(k), retrieve private correspondence, observe notice delivery, or create Bell events. Use the FDA database to inspect the official record and compare the published decision with correspondence held by the authorized submitter. [FDA searchable 510(k) database](https://www.fda.gov/medical-devices/510k-clearances/search-releasable-510k-database)
