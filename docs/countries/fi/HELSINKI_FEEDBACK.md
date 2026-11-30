# Track published Helsinki feedback

Anyone can read the processing status of a published municipal feedback request in Helsinki. Residents use this service to report maintenance problems, ask questions or suggest improvements. The city reviews feedback before publishing it and requires permission to publish. Residents who need a personal reply can use the city portal. [Resident guide](https://palautteet.hel.fi/en/tietoa-palautepalvelusta) · [City Open311 contract, pp. 3 and 7–9](https://www.hel.fi/static/avoindata/kanslia/Open311_API_description_011025.pdf)

## Read a request

1. Select an existing published request. The city's Open311 `GET /requests.json` collection contains its decimal `service_request_id`. The public collection covers up to 90 days and returns at most 200 results. [City Open311 contract](https://www.hel.fi/static/avoindata/kanslia/Open311_API_description_011025.pdf)
2. Create a local JSON file outside the checkout. Replace the placeholder with the selected decimal ID. Keep identifiers in that file.

   ```json
   {"fi":{"my-request":"helsinki:<public request ID>"}}
   ```

3. From the Core checkout run `python serve.py --plugin plugins/fi.json --status-config <absolute-local-file>`. Select **Finland**, choose **my-request** and click **Check status**. A bot using the local MCP server can call `get_provider_status(country="fi", alias="my-request")`. Core reads one published record with `GET /requests/{id}.json`. A Helsinki-only configuration needs no credentials.
4. Read `PROCESSING` or `READY` as the city's processing status. The `updated_datetime` field is the latest city record update, normalized to UTC. The API provides no reply-delivery time in that field. Core returns the status, update time and source. The response omits descriptions, replies, locations, authors, attachments and the upstream identifier. [City field definitions](https://www.hel.fi/static/avoindata/kanslia/Open311_API_description_011025.pdf)

## Follow one request in Bell

1. Start the configured Core instance. Run the following from the Bell checkout, replacing paths and the port with your local values. Choose an organization alias and keep its database and export outside both repositories.

   ```text
   python bell.py --public-case fi --reference my-request --environment prod --organization civic-team --core-port <port> --db <local-database> --output <local-feed.json>
   ```

2. Repeat the command to poll again. Bell records when it first observed each distinct city status for the alias, using its own clock. An unchanged status adds no notification. This feed represents observations made on the organization's machine.
3. Restart Core with the same arguments and `--bell-feed <local-feed.json>`. A bot can call `list_notifications(country="fi", reference="my-request")` to read the organization's observations.

Existing Suomi.fi QA aliases keep their numeric message IDs and sender credentials. Both types of record can share one local status configuration. Use `--provider-events fi --environment test` for QA milestones and separate database and export paths for each environment. Core attaches one Bell export per country per running instance. [Suomi.fi QA setup](README.md)

## Submission, licensing and existing tools

The city offers an online feedback form. Applications that submit feedback via Open311 need a confidential key. The city gives developers separate QA access for sender testing and can issue annually renewed production credentials after validating the application in QA. This Core reader performs public GET requests. [City portal](https://palautteet.hel.fi/en/tietoa-palautepalvelusta) · [City Open311 authentication and testing](https://www.hel.fi/static/avoindata/kanslia/Open311_API_description_011025.pdf)

The City of Helsinki publishes the feedback data under CC BY 4.0. The city portal provides a free search and map. The independent rOpenGov r311 package publishes an MIT-licensed R client and lists this Helsinki endpoint. We have verified those public client sources. The licence for the city's deployed backend remains unconfirmed. [Helsinki Region Infoshare data and licence](https://hri.fi/data/en_GB/dataset/helsingin-kaupungin-palauterajapinta) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [r311 source and licence](https://github.com/rOpenGov/r311/blob/main/DESCRIPTION) · [r311 supported endpoints](https://github.com/rOpenGov/r311/blob/main/inst/endpoints.json)

Existing open-source tools cover several parts of this workflow. City Feedback Hub is a Helsinki feedback interface built in an Aalto project. Mark-a-Spot publishes an MCP server for Open311-compatible installations. BetaNYC's MIT-licensed MCP supports New York City 311 lookups. Operators can inspect each project's code before choosing a client. [City Feedback Hub](https://github.com/hep7agon/city-feedback-hub) · [Mark-a-Spot MCP](https://github.com/markaspot/markaspot-mcp) · [BetaNYC 311 MCP](https://github.com/BetaNYC/nyc-311-mcp)
