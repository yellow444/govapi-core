# Brunei Darussalam · Court of Appeal judgments

The Judiciary publishes selected judgments and links to the original documents. Core reads the date explicitly labelled **Date of Judgment** for a Court of Appeal publication. This is a public record, with no account required. A pending appeal or a decision the Judiciary has yet to publish is outside the register. [Judiciary register](https://www.judiciary.gov.bn/judgments/) · [Court of Appeal publications](https://www.judiciary.gov.bn/category/court-of-appeal-bn/)

1. From Core run `python serve.py --plugin plugins/bn.json`. Open the printed URL, choose **Brunei Darussalam**, select **public-example** and click **Check status**. The example uses the most recently posted entry for this court.
2. To follow a specific judgment, open its publication page on the court website. Copy the final path segment from the page URL. Put it under an alias in an external JSON file, for example `{"bn":{"my-appeal":"<judgment-page-slug>"}}`. The article URL can contain a case number or party name, so use the alias when sharing a status.
3. Restart Core with `--status-config "<absolute-path-to-file>"`. Select the alias in the interface or call `get_provider_status(country="bn", alias="my-appeal")` through MCP. Core checks the court category and publication identity, then reads the decision date and verifies the linked PDF. The output includes the page count (`pdf_pages`) and SHA-256 digest of the original bytes (`pdf_sha256`). [MCP setup](../../../MCP.md)

Core accepts one distinct court PDF per article, up to 8 MiB and 100 pages. It checks the structure of the unencrypted document in memory with pypdf. The digest identifies the bytes. Consult the original for the wording and signature.

4. For Bell, set `my-appeal` to `civil-appeal-no-1-of-2026-2` and use the [public case command](https://github.com/yellow444/govapi-bell#brunei-court-of-appeal). The first check records a baseline. Later checks record changes to the decision date or digest, including replacement at the same URL. Use a fixed alias because `public-example` changes with new publications. [Court example](https://www.judiciary.gov.bn/civil-appeal-no-1-of-2026-2/)
