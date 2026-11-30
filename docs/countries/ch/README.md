# Switzerland · a petition before the Federal Assembly

Anyone can petition the Federal Assembly. Parliamentary Services publish the progress of parliamentary business in Curia Vista. Choose a record whose business type is **Petition**. A popular initiative, a motion by a member of parliament and a petition addressed to the Federal Council have separate procedures. [Parliament's petition procedure](https://www.parlament.ch/de/%C3%BCber-das-parlament/Seiten/faktenblatt-eingaben-und-petitionen.aspx) · [Curia Vista search explained](https://www.parlament.ch/en/ratsbetrieb/curia-vista/curia-vista-explained)

1. Start `python serve.py --plugin plugins/ch.json`, open **Switzerland**, select `public-example` and click **Check status**. Core selects the highest published eight-digit business ID returned for the German-language petition type. This example can change.
2. To follow a fixed petition, open its Curia Vista business page and copy the eight-digit business ID from the address. Save `{"ch":{"my-petition":"<eight-digit business ID>"}}` outside the checkout. Restart the same command with `--status-config "<local file>"` and select `my-petition`.
3. A bot can call `get_provider_status(country="ch", alias="my-petition")` using the local MCP. The result includes the original German status, the source and the UTC download date. The lookup requires the exact business ID, German language, and business type `10` / `Petition`. Only fields needed for the status and decision check are requested.

### Reading the dates

During the November 29, 2026 public read, a pending petition showed `Zugewiesen an die behandelnde Kommission` (assigned to the responsible committee). A second petition showed `Erledigt` (closed). Both chambers had recorded `Keine Folge gegeben` for its only bill. The later of those two decisions fell on June 19, 2026. Source for both observations, downloaded November 29, 2026: **Parlamentsdienste der Bundesversammlung, Bern**. [Official web services and reuse conditions](https://www.parlament.ch/de/%C3%BCber-das-parlament/fakten-und-zahlen/open-data-web-services)

Core returns the optional calendar field `decision_date` only for this specific two-chamber outcome. It matches each resolution to the bill and the bill to the petition and checks that the National Council and Council of States each have exactly one explicit decision. With different outcomes, additional resolutions or a pending petition, read the individual proceedings in Curia Vista. `retrieved_on` is the download date. Parliament also records when a status was updated. The public Core read produces no petitioner delivery receipt.

### Access and existing software

The current adapter uses the public OData service at `ws.parlament.ch/odata.svc/Business`. No account is required. The Parliamentary Services schedule its retirement by the end of 2028. The successor Open Data Webservice at `ws.parl.ch` requires an API key issued after email registration. [Transition and source conditions](https://www.parlament.ch/de/%C3%BCber-das-parlament/fakten-und-zahlen/open-data-web-services) · [Successor API guidelines](https://ws.parl.ch/doc/api-guidelines.html)

The free **swissparl** R package already provides general OData queries under the MIT license. Parliament's reuse terms apply separately to the data. Preserve the exact published content, the source attribution and the download date when sharing a result, and identify your own application as an independent service. [swissparl source](https://github.com/zumbov2/swissparl) · [Package license declaration](https://raw.githubusercontent.com/zumbov2/swissparl/master/DESCRIPTION)

For municipal infrastructure reports, read [Follow a Zürich street report](ZURICH_REPORTS.md). This route supports a public status lookup and single-organization Bell observations.
