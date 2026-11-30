# Dominica · Read a land subdivision decision

A landowner, buyer or surveyor can look up the Planning Division's published result for a particular subdivision application. The district files are historical registers. The heading says “Approved Subdivisions”, but a row in the register can also say **Disapproved**, **Withdrawn** or **Pending**. Use the entry for the application. An unlisted case needs a separate inquiry to the Division. [District registers](https://www.physicalplanning.gov.dm/applications/planning-approved/approved-subdivisions.html)

## Find the application and its result

1. For a new subdivision, consult the Physical Planning Division and follow its checklist for the land and proposed lots. The authority publishes the application forms. The Technical Committee reviews submitted applications and can request changes. [Subdivision procedure and checklist](https://www.physicalplanning.gov.dm/applications/application-types/subdivision-of-lands.html) · [Application review](https://www.physicalplanning.gov.dm/applications/application-review-process.html)
2. For an existing application, open **Planning Approved → Approved Subdivisions**, choose the district and find its reference number. Confirm the full applicant name and location in the same row. The site lists 14 district PDFs. Reading them required no account or fee. [District registers](https://www.physicalplanning.gov.dm/applications/planning-approved/approved-subdivisions.html)
3. Read the **Decision Date** cell. It contains the disposition and sometimes the date. A four-digit year allows Core to normalize a full date to ISO. A two-digit year or a year alone is displayed as printed. An undated pending entry describes the file at publication. The files do not establish current title, later amendments or a delivery date.
4. An applicant receives an approval letter once required corrections are satisfactory. The Division describes a decision notice after a deferred case returns for review, and a reasoned disapproval notice with an appeal option. Ask the applicant to compare their own letter to the public decision when private conditions or service matter. [Official review process](https://www.physicalplanning.gov.dm/applications/application-review-process.html)

## Read from Core or a bot

Install the PDF dependency in the Core environment with `python -m pip install pdfplumber`. Save an alias file outside the repository. Replace the illustrative reference, applicant and location with the complete text from your chosen row. Join wrapped text with a space.

```json
{"dm":{"my-subdivision":"10|10/000/00-EX|Example Owner Ltd|EXAMPLE ESTATE"}}
```

From Core, run the command below and select **Dominica → my-subdivision → Check status**.

```text
python serve.py --plugin plugins/dm.json --status-config ../private/dm-status.json
```

In the matching MCP bridge, call `get_provider_status` with `{"country":"dm","alias":"my-subdivision"}`. Core fetches only the district PDF. It matches the application reference across the complete file, checks the applicant and location and returns the printed decision, the date precision the source supports, and a source link. The local alias, reference, applicant and location are never sent to the government website. [MCP guide](../../../MCP.md)

One record in each of the 14 official district files passed the row, reference and location checks. District 71 contained actual disapproved, withdrawn and pending entries. A separate district supplied an approved entry with a full date. No copy of an applicant's original correspondence was used. The GovAPI reader is Apache-2.0. The Planning Division reserves rights in its website, and a separate public planning client or API licence was unconfirmed. [District 71 original](https://physicalplanning.gov.dm/images/SUBdistrict71.pdf) · [District 10 original](https://physicalplanning.gov.dm/images/SUBdistrict10.pdf) · [GovAPI licence](../../../LICENSE)
