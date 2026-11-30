# Taiwan · JOIN public policy proposals

Anyone can read an individual public proposal on the National Development Council's JOIN platform. Taiwanese nationals and holders of a Taiwan residence permit may log in and propose policy changes within the Executive Yuan's remit. Qualifying proposals receive a public agency response. The official portal remains the entry point to file or endorse a proposal. [National proposal service](https://join.gov.tw/idea/index) · [Participation rules](https://theme.ndc.gov.tw/lawout/LawContent.aspx?id=GL000215)

## Read a published proposal

1. Open the national JOIN proposal index and select a proposal with an agency response or a closed endorsement period in which the threshold was missed. Copy the lowercase UUID after `/idea/detail/` from its URL. [Public proposal index](https://join.gov.tw/idea/index)
2. Create a JSON file outside the checkout. Replace the placeholder below with the selected UUID and keep the file local.

   ```json
   {"tw":{"my-proposal":"<proposal UUID>"}}
   ```

3. Run `python serve.py --plugin plugins/tw.json --status-config <absolute-local-file>` in the Core checkout. Choose **Taiwan**, choose the alias and click **Check status**. A local MCP client can call `get_provider_status(country="tw", alias="my-proposal")`. The production GET requests the selected public HTML page. It needs no account or API key.
4. Interpret **Agency response published** as the presence of a published response from an agency on this proposal. `latest_response_date` is the most recent date among those responses, using the Taipei calendar and the date shown under the agency heading. Agencies may issue interim replies. Policy adoption or final implementation requires reading the substance on JOIN. **Endorsement threshold not reached** means the endorsement period closed below the required count. Other stages currently report unavailable.

Core matches the proposal's public national record and its response identifiers to the configured UUID. It returns only the supported milestone, source and available response date. Proposal texts, participant and agency staff names, voting records, attachments and upstream identifiers stay out of the result.

## Observe one proposal in Bell

1. Leave Core running. In the Bell checkout, replace the local paths and port in the command below. Use one database per organization and environment.

   ```text
   python bell.py --public-case tw --reference my-proposal --environment prod --organization civic-team --core-port <port> --db <local-database> --output <local-feed.json>
   ```

2. Repeat the command to poll again. Bell records the first time the organization observes each supported milestone for that fixed proposal. Subsequent replies under the same milestone can change the date in Core. The observation timestamp in Bell comes from the local clock.
3. Restart Core with its original arguments and `--bell-feed <local-feed.json>`. Read the local archive with `list_notifications(country="tw", reference="my-proposal")`.

## Free alternatives, data and code

The JOIN portal provides the free public lookup. NDC also lists annual proposal JSON downloads under the Open Government Data License v1.0. The catalogue describes proposal submissions, endorsements and engagement. This reader uses the per-proposal HTML page for its agency responses. A public licence for the current platform implementation remains unconfirmed. [JOIN](https://join.gov.tw/idea/index) · [Official dataset and licence](https://data.gov.tw/dataset/58036)

PDIS publishes an MIT-licensed historical proposal archive tool. Its documentation specifies Node.js 7 and PhantomJS. PDIS also published an analysis interface and archived that repository in 2020. OpenFun maintains public BSD-3-Clause crawler code for JOIN's separate consultation section. These projects establish prior public implementations. [Proposal archive tool](https://github.com/PDIS/join-archive) · [Proposal analysis interface](https://github.com/PDIS/join-analyzer) · [Consultation crawler](https://github.com/openfunltd/jointw-policy)
