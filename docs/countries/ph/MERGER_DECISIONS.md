# Philippines · Read a published merger decision

The Philippine Competition Commission publishes decisions on notified mergers and acquisitions. Anyone can read the public index. A notifying party's submission, confidential case file and delivery of the decision to the parties are separate operations. The portal describes its content as public domain unless a specific item says otherwise. [Commission decisions](https://www.phcc.gov.ph/resource-category/commission-decisions) · [Merger notification procedures](https://www.phcc.gov.ph/mergers-and-acquisitions/merger-notification)

1. Search the Commission Decisions index for a known merger case number. The supported entry explicitly identifies the PCC **case number**, a **Commission Decision** numbered in the merger series, and the **decision date**. Check the attached official PDF for the actual disposition. A title containing only company names is insufficient for this reader.
2. Add the case to the Philippines section of the local status configuration. Use `{"ph":{"my-merger":"merger:<PCC merger case number>"}}` and replace the placeholder with the full number, including the initial `M-`. Keep the mapping outside the checkout. Start Core with the Philippines plugin and the local status configuration.
3. Select **Philippines**, choose the status lookup and enter `my-merger`. A connected MCP client can call `get_provider_status(country="ph", alias="my-merger")`. The reader uses the official index's keyword search and verifies the category, the exact case number, the merger-series decision number, the calendar date and the presence of a link to a PDF on the Commission's site.
4. **Commission decision published** means the index contains that dated decision. `decision_date` is the date printed in the decision title. The result omits party names, numbers and attachments. To determine whether a transaction was cleared, prohibited or approved with conditions, read the decision itself. The reader declines missing, ambiguous or paginated results.

## Reading a saved search result

If the index is intermittent, you can select a specific snapshot for Core and MCP. Using the Commission's keyword search, download the original HTML response for the full case number while it is available. Keep the original links to the Commission's PDFs. In an external directory, store the response as `<UTC download date>/<case number>.html`, using the date you actually retrieved it. Set `GOVAPI_PH_PCC_SNAPSHOT_DIR` to that directory's absolute path and configure a separate alias with `merger:<case number>|snapshot:YYYY-MM-DD`. Use the same date in the mapping and the directory name.

The snapshot lookup stays local. It repeats the case, attachment and decision-date checks on the saved page. The response identifies the saved source and returns the operator-recorded `retrieved_on` separately from `decision_date`. This mode reflects what the original index listed on the recorded retrieval date. A missing, edited or unverifiable file can prevent a match. Keep a trusted original because HTML alone cannot authenticate its source.

For a current observation, keep the live alias without the snapshot suffix. Core allows one retry on a transient network failure during the read-only lookup. Access refusals and rate limits are returned without a retry.

On 30 November 2026 the Commission returned a single matching row for a privately configured public merger case. Its decision was dated 11 June 2026. Three consecutive live lookups and an independent read of the saved index returned that date. The read required no account, and a search for a nonexistent case returned no matching row.

[Other Philippine agency decisions and applicant access](AGENCY_ACCESS.md)
