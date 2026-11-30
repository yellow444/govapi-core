# Mongolia · Parliamentary petitions

A citizen who has filed a petition with the State Great Khural can use Core to check whether the public page says it reached its signature threshold. Anyone can read the same page free of charge. Bell records when one organization first observed that milestone. Parliament describes different support thresholds for a working group, a standing committee inspection and a legislative proposal. Its subsequent consideration of a petition has a separate progress tab. [Public petitions](https://petition.parliament.mn/Index) · [Parliament's explanation](https://www.parliament.mn/nn/41042/)

## Read one petition

1. In the public register choose **Амжилттай** (successful), then open the petition. Copy the UUID after `/Detail?id=` in its address and the complete number labelled **Өргөдлийн дугаар**. Keep both outside Git. [Successful petitions](https://petition.parliament.mn/?searchtype=Completed)
2. In a private directory, create `cases.json` with the following structure. Use the lower-case UUID, a vertical bar and the displayed petition number. The alias is your own local label.

   ```json
   {"mn": {"my-petition": "<page-uuid>|<public-petition-number>"}}
   ```

3. Install `beautifulsoup4` in Core's Python environment. From the Core checkout run `python serve.py --plugin plugins/mn.json --status-config "<private-path>/cases.json" --port 8765`. Open the interface, choose **Mongolia** and **my-petition**, then click **Check status**.
4. Core reads one public detail page over HTTPS. It checks the page address and displayed number, then verifies that the mobile and desktop versions both show **Дэмжигчдийн тоо хүрсэн** and consistent signature totals at or above the displayed threshold. A matching petition returns **Petition reached its signature threshold**. An open petition, an unsupported status or an identity mismatch yields no confirmed milestone. The read-only MCP operation is `get_provider_status(country="mn", alias="my-petition")`.

## Record the first observation in Bell

Run this command from the Bell checkout. Choose a separate database for the selected organization and petition.

```sh
python bell.py --public-case mn --reference my-petition --organization local-office --environment prod --core-port 8765 --db "<private-path>/petition.sqlite" --output "<private-path>/petition-feed.json"
```

Repeat the poll, then restart Core with the same alias file and add `--bell-feed "<private-path>/petition-feed.json"`. The interface and `list_notifications(country="mn", reference="my-petition")` return one local observation. `observed_at` is when Bell first saw the confirmed state. The public page's collection deadline does not establish when the threshold was reached. A changed page UUID or petition number requires a separate archive.

## Filing, access and evidence

The official service accepts citizen petitions. Its new-petition form and signing controls direct the participant to government identity verification. A citizen who initiated a petition can compare the public support milestone to their own reference and look under **Шийдвэрлэлтийн явц** for a subsequent parliamentary action. An individual notice or delivery date needs separate evidence from the petitioner's account or correspondence. GovAPI only reads the public page. Public source and a reuse licence for the deployed portal have yet to be established. [Official form](https://petition.parliament.mn/New) · [Government service directory](https://www.gov.mn/foreigner/home)

On 30 November 2026, three distinct successful petitions returned matching numbers, explicit support labels and consistent totals from the live parliamentary site. All three went through Chromium, two Bell polls and the installed read-only MCP after restarting Core. Each archive retained one observation at its original UTC time. An authorized petitioner can still compare their own case without disclosing its text, signatories or private notices.

The fiscal receipt service has separate merchant and operator access requirements. [eBarimt POS API 3.0 research](EBARIMT.md)
