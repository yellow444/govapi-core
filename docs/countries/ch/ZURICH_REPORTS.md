# Follow a Zürich street report

Residents use **Züri wie neu** to report damage to public infrastructure. A person or organization can read an already published report through the City of Zürich's daily Web Feature Service (WFS). The catalogue also links the public reporting form and an Open311 service. GovAPI uses the WFS for this operation. [City catalogue, data dictionary and CC0 terms](https://data.stadt-zuerich.ch/dataset/geo_zueri_wie_neu)

1. Find the report in the city service. In a GIS client, open the WFS linked in the catalogue and select the same record in the `zwn_meldungen_p` layer. Copy its `service_request_id` and the numeric suffix of the WFS feature ID `zwn_meldungen_p.<number>`. The city documents the report ID as unique and the system object ID as unstable. Keep both in a file outside the checkout:

   ```json
   {"ch":{"my-report":"zuerich:<service-request-id>|<wfs-feature-number>"}}
   ```

2. Run `python serve.py --plugin plugins/ch.json --status-config "<absolute local file>"`. In Switzerland, select `my-report` and choose **Check status**. Core asks the WFS for that one feature and compares its report ID with your mapping. If the city reindexes its features, look up the original report ID again and replace the feature number.
3. Read the same status through `get_provider_status(country="ch", alias="my-report")`. Core returns the city’s original status, source and UTC download date. On November 30, 2026, a fixed report returned `fixed - council`. Other rows in the public layer included `external`, `confirmed`, `not contactable` and `jurisdiction unk`. Core reports an error for an unfamiliar value.
4. In Bell, run `python bell.py --public-case ch --reference my-report --environment prod --organization my-office --db "<local database>" --output "<local feed>"` against that Core. Start Core with the same mapping and `--bell-feed "<local feed>"` to read `list_notifications(country="ch", reference="my-report")`. Bell timestamps the first local observation of each published state. The city issues its own replies through its reporting service.

The city provides free downloads and WFS access. An existing free and open-source option for running a municipal reporting platform is mySociety's FixMyStreet. The Swiss federal petition reader has its own source and access guide. [City data](https://data.stadt-zuerich.ch/dataset/geo_zueri_wie_neu) · [FixMyStreet source and license](https://github.com/mysociety/fixmystreet) · [Federal Assembly petitions](README.md)
