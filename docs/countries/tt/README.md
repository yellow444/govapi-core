# Trinidad and Tobago · Follow an environmental clearance application

The Environmental Management Authority (EMA) publishes dated decisions and correspondence on applications for a Certificate of Environmental Clearance (CEC). A project proponent or a member of the public can read a published case without an account or fee. The free alternative to GovAPI is the EMA's own searchable register. DevelopTT's public planning search also links to that register. [EMA CEC Summary](https://www.ema.co.tt/esummary/) · [DevelopTT public search](https://www.developtt.gov.tt/ttacps_appl/api/eservices/acpsPublicService.tcpdPortalPublicViewSearch/)

## Read a case with Core

1. Open **CEC Summary** and select a case's details. Copy the final numeric segment after `/details/1/` and the complete CEC number shown on the case, including leading zeros and the year. [EMA public register](https://www.ema.co.tt/esummary/)
2. Create a JSON file outside the checkout. Use a stable alias for one application. Replace the two placeholders with the values from the same case.

   ```json
   {"tt":{"my-permit":"<numeric row>|<CEC number/year>"}}
   ```

3. From the Core checkout run `python serve.py --plugin plugins/tt.json --status-config "<private-mapping.json>"`. Open the local address printed by Core and select **Trinidad and Tobago → Check status**. A connected MCP client can call `get_provider_status(country="tt", alias="my-permit")`.
4. Read the state and `status_date`. Core verifies both identifiers against the case page. The date comes from the register's status field. Applications can have a different receipt date.

| Core state | EMA entry |
| --- | --- |
| CEC issued | EMA records issuance of the certificate on the displayed date. Consult the certificate for its conditions. |
| Ack/RFI letter recorded | EMA lists an acknowledgement or request-for-information letter. The label alone does not distinguish the two. |
| Clarification letter recorded | EMA lists a clarification letter and its date. |

The reader accepts a single dated entry in one of these forms. Unrecognized, undated or combined entries remain unavailable. Core returns the state, date and source. The register also publishes names, locations and activity descriptions. Keep provider identifiers, correspondence and case documents outside Git.

## Collect Bell notifications for one organization

With Core running, run the following from the Bell checkout. Keep the database and feed in a private directory and set the port to the one printed by Core.

```sh
python bell.py --public-case tt --reference my-permit --organization my-office --environment prod --core-port 8765 --db "<private-directory>/clearance.db" --output "<private-directory>/clearance-feed.json"
```

Restart Core with the same plugin, mapping and `--bell-feed "<private-directory>/clearance-feed.json"`. Open **Notifications** or call `list_notifications(country="tt", reference="my-permit")`. Bell records when the organization first observes each distinct supported state. Further letters carrying the same state share that first observation. For the current letter or issuance date, read Core's `status_date`.

## Filing and access

The project proponent applies through the EMA Customer Service Portal and pays the published TT$500 application fee. Its filing guidance covers receipts and required supporting material. The reviewed guidance documents portal filing. A public submission API, TEST environment and API for private applicant notices remain unconfirmed. An eligible proponent with an existing case can later compare their portal correspondence with the public entry. That manual check is deferred. [EMA application instructions and fees](https://www.ema.co.tt/our-environment/cec/) · [Portal launch and filing arrangements](https://www.ema.co.tt/2024/10/01/media-release-the-new-customer-portal-for-certificates-of-environmental-clearance-cec/)

The register exposes public HTML using Fabrik form markup. Fabrik's upstream Joomla component has public source. We found no published source for EMA's configured service or open-data license for its case documents. [Upstream Fabrik source](https://github.com/Fabrik/fabrik) · [EMA register](https://www.ema.co.tt/esummary/)

## Machine evidence

On 30 November 2026, four official case pages matched their configured row and CEC number. They included issuance, an Ack/RFI letter and a clarification letter. For one issued case, Core HTTP and the installed stdio MCP bridge returned the same state and status date. Two Bell imports yielded a single observation, also readable through MCP. All requests to EMA were public, read-only lookups.
