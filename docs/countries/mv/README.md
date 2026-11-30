# Maldives · Check a taxpayer appeal in a public Tribunal register

The Tax Appeal Tribunal publishes English lists of cases. A taxpayer or adviser can use a local alias to ask whether the Tribunal lists a particular appeal as **Completed** with a linked decision document, **Ongoing**, or **Returned**. Anyone can read the public lists without an account. The taxpayer's right to file an appeal, supporting documents and procedure are described by the Tribunal. [Tribunal and filing procedure](https://www.tat.gov.mv/en/tribunal/) · [Tribunal rules, including publication of decisions](https://www.tat.gov.mv/wp-content/uploads/2021/01/Tax-Appeal-Tribunal-Regulation-Eng-1.pdf)

1. Copy the complete appeal number from your correspondence or the Tribunal. Select the register you want to ask about. **Completed** includes a Download column. **Ongoing** and **Returned** list the parties and a date. [Completed](https://www.tat.gov.mv/en/status/completed-en/) · [Ongoing](https://www.tat.gov.mv/en/status/ongoing-en/) · [Returned](https://www.tat.gov.mv/en/status/returned-en/)
2. Save a UTF-8 mapping outside the checkout. Replace the placeholder with the Tribunal's exact number, including the tax code and the leading zeros. For another list, change `completed:` to `ongoing:` or `returned:`. A bare appeal number selects Completed.

   ```json
   {"mv":{"my-appeal":"completed:<TAT appeal number>"}}
   ```

3. Start Core with `python serve.py --plugin plugins/mv.json --status-config "<local mapping.json>"`. Choose **Maldives → my-appeal → Check status**. A local MCP client can call `get_provider_status(country="mv", alias="my-appeal")`.
4. For a completed entry, read **Decision document listed in Completed register** and use the Tribunal's link to consult the ruling. For the other two lists, Core returns the register's own category. A missing match leaves the status unknown. Read the actual ruling for the disposition, amount, date of judgment or any appeal rights.

The public lists can overlap. On 30 November 2026 three exact numbers appeared in both Completed and Ongoing. Core reads only the selected public list. It requires the page address, English category heading, table headings and complete appeal number to match. In Completed, the row must also link to a PDF on the Tribunal's own host. A sampled decision PDF returned HTTP 200. Core HTTP confirmed a selected entry in each list and a local MCP stdio client read the completed entry. Core returns the register label and omits names, appeal numbers, amounts, documents and the ambiguously labelled **Date** column.

The Tribunal's free lists and original documents already serve people manually checking a case. The reviewed service and rules did not establish a public release of its backend or a dataset-specific open licence for judgment republication. Apache-2.0 covers GovAPI's reader. [Tribunal registers](https://www.tat.gov.mv/en/status/completed-en/) · [GovAPI licence](../../../LICENSE)

For environmental approvals through OneGov and the Environmental Regulatory Authority, see the [regional evidence and access table](../SOUTH_ASIA_CASES.md).
