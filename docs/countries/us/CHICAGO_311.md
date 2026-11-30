# Track a Chicago 311 service request

A resident or business with a City of Chicago service request number can look up the city's published status. Chicago's dataset covers requests created since the new 311 system launched on December 18, 2018 and selected earlier records. This connector applies only to Chicago. [City dataset](https://data.cityofchicago.org/Service-Requests/311-Service-Requests/v6vf-nfxy) · [City field definitions and status values](https://data.cityofchicago.org/api/views/v6vf-nfxy)

1. Copy your request number from your 311 confirmation. Create a JSON configuration outside the checkout. Use a neutral alias for the request. Replace the placeholder below with the original number, including the `SR` prefix.

   ```json
   {"us": {"street-repair": "chicago:live:<request-number>"}}
   ```

2. Run `python serve.py --plugin plugins/us.json --status-config /private/path/mapping.json`. In Core, select **United States**, select **street-repair**, then read its status. The read-only MCP tool accepts `get_provider_status(country="us", alias="street-repair")`. A Chicago-only configuration needs no USCIS credentials.

3. Check the city's exact status. The city lists **Open**, **Completed**, **Canceled** and **Closed** separately. Core displays creation time and any modification or closure time the city supplies. These are city calendar values without a UTC offset. Core requests only the number, status and three date fields. The number remains in the operator's configuration and the request to the city.

4. To read a previously downloaded city response, filter the official dataset to the one request, export the matching SODA JSON array and save it as `<request-number>.json` beside the configuration. Change `chicago:live:` to `chicago:saved:` in that file and restart Core. Both modes require exactly one row with the matching number. The saved result is labelled in the UI and MCP. An omitted closure date stays empty. [Socrata API reference for this dataset](https://dev.socrata.com/foundry/data.cityofchicago.org/v6vf-nfxy)

5. To track the live reference for one organization, start Core with `chicago:live:` and run the following command from the Bell checkout. Keep the database and feed outside both repositories. Supply the exported file to Core with `--bell-feed` alongside the original status configuration. Use `list_notifications(country="us", reference="street-repair")` from MCP to read the archive.

   ```sh
   python bell.py --public-case us --reference street-repair --organization local-team --environment prod --db /private/path/chicago.sqlite --output /private/path/chicago-feed.json
   ```

   Bell records when this installation first observed each distinct published state for the selected request. A poll can miss intermediate changes. The observation time comes from Bell. Delivery of a city email, SMS or push notification requires separate evidence from the original filer.

## Filing and evidence

The published SODA resource supports reading. The City documents a separate Open311 write API and a test-key process. During the check the documented test hostname failed certificate verification. The local reader also received HTTP 403 from the city's public data endpoint. The official dataset schema and four status values were independently readable. The Core reader, case and archive binding, saved JSON and mixed USCIS setup were exercised with synthetic records. A successful live lookup of an individual request and a city acknowledgement for a submitted test report remain outstanding. [City Open311 documentation](https://github.com/Chicago/open311-api-docs) · [Applicant sandbox checks](../../project/APPLICANT_SANDBOX_ACCESS.md)

The city makes the dataset available to the public. Developers can also query it with the independent MIT-licensed Python client sodapy. The city's public Open311 repository provides documentation. Source availability for its deployed 311 processing service remains unverified. [sodapy](https://github.com/afeld/sodapy) · [City Open311 repository](https://github.com/Chicago/open311-api-docs)
