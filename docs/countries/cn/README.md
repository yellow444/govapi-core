# China · SAMR merger review

Core reads a named transaction in an official weekly list of unconditional merger clearances. The result includes the date SAMR completed its review and the date the agency published the list. Bell can record when one organization first observed that outcome. [Weekly lists, State Administration for Market Regulation](https://www.samr.gov.cn/fldes/ajgs/wtjjz/index.html)

## Read a transaction

1. In the official index choose a weekly **无条件批准经营者集中案件列表**. Find the full transaction name under **案件名称** and its full list of participating undertakings under **参与集中的经营者**. The public consultation list for simplified cases has a different purpose. Keep the original weekly article URL and its source HTML in a private directory outside Git. [SAMR describes the public search](https://www.samr.gov.cn/fldes/sjdt/gzdt/art/2025/art_68d3c45456e64357ac6f6018592d1123.html)
2. Save the original HTTP response bytes over HTTPS. For example, in PowerShell use the commands below. Substitute your private directory and the article URL copied from the official index. Saving the browser's rendered page can change the metadata or encoding.
3. Create a private UTF-8 JSON file named `cases.json` in that directory. Use the Monday printed at the start of the title, the lower-case file digest and the complete text of both cells, in that order. Replace line breaks within cells with single spaces. For example, `{"cn":{"my-clearance":"<YYYY-MM-DD>|<sha256>|<full transaction name>|<full participating undertakings>"}}`.
4. Install `beautifulsoup4` in the Python environment used by Core. From the Core checkout, run `python serve.py --plugin plugins/cn.json --status-config "$env:GOVAPI_CN_CLEARANCE_DIR/cases.json" --port 8765`. Select **China**, select **my-clearance**, then read the status. A bot connected to Core can call `get_provider_status(country="cn", alias="my-clearance")`.

```powershell
$env:GOVAPI_CN_CLEARANCE_DIR = (Resolve-Path '<existing-private-directory>').Path
$original = Join-Path $env:GOVAPI_CN_CLEARANCE_DIR 'original.html'
Invoke-WebRequest -Uri '<official-weekly-article-HTTPS-URL>' -OutFile $original
$digest = (Get-FileHash -Algorithm SHA256 -LiteralPath $original).Hash.ToLowerInvariant()
Copy-Item -LiteralPath $original -Destination (Join-Path $env:GOVAPI_CN_CLEARANCE_DIR "$digest.html")
$digest
```

Core requires one matching row in the selected week. It reports **review_completed_date** from **审结时间** and **publication_date** from the article's publication metadata. Neither field establishes when the authority served an individual decision. The digest pins the bytes obtained by the operator. Origin depends on obtaining those bytes directly from the official HTTPS page. A subsequent correction is a separate original to select and review.

## Observe the published outcome in Bell

From the Bell checkout run the following with private paths reserved for this organization and alias. Run it again to check for duplicate observations.

```sh
python bell.py --public-case cn --reference my-clearance --organization local-office --environment prod --core-port 8765 --db "<private-directory>/watch.sqlite" --output "<private-directory>/feed.json"
```

Restart Core with the same options and add `--bell-feed "<private-directory>/feed.json"`. In Core or through `list_notifications(country="cn", reference="my-clearance")`, **observed_at** is the first UTC time Bell saw the selected clearance. The archive keeps the alias and outcome. Full transaction titles, undertakings, source file hashes and article identifiers stay with the operator.

## Access and deferred operator check

The official search and the weekly lists are free to read without an account. The government filing guide directs eligible undertakings or their representatives to the filing system or postal channel. This connector covers the published unconditional outcome. A public API for filing, retrieving pending case progress or receiving individual service notifications has yet to be verified. The deployed portal's source license has also yet to be verified. [Filing service](https://zwfw.samr.gov.cn/guideDetail?id=b4902d4b8084452d80f18807e8e58069) · [SAMR online filing system](https://www.samr.gov.cn/fldes/sjdt/gzdt/art/2023/art_363ad03c333d486f87df5100f765b9d1.html)

On 30 November 2026 two original weekly articles were retrieved from SAMR over HTTPS. Core matched four separate transactions against the full transaction and undertakings in their rows. Chromium and an installed read-only MCP bridge displayed both dates for each transaction. Across two Bell polls and a Core restart, each archive kept its one original observation. A human comparison is deferred. A filing undertaking or authorized counsel can open its existing production case, compare the published parties, review date and separately served decision, and retain the actual notice and delivery evidence locally. [Deferred human test queue](../../project/HUMAN_TEST_QUEUE.md)
