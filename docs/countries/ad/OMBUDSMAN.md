# Andorra · Follow a complaint to the Ombudsman

A person who has complained to Andorra’s Raonador del Ciutadà can use their assigned dossier number to read the outcome recorded in the 2022 and 2023 annual reports. The same number can appear in both editions. Core returns the report year and the disposition. Bell can keep the first local reading for each year. [Official reports](https://www.raonadordelciutada.ad/es/documentos/)

## Filing and personal notices

1. **Check eligibility.** An individual or a legal entity with a legitimate interest may complain, regardless of nationality or residence. A sufficiently authorized representative may act for them. The service is free. [Law 16/2024, Articles 10 and 12](https://portaljuridicandorra.ad/L2024016)
2. **File with the Ombudsman.** The office accepts written, identified complaints through its published contact channels and web form. Describe the facts and grounds and supply any supporting documentation. The form handles real complaints. The sources reviewed do not identify a public TEST environment or a documented filing API. [Ombudsman FAQ and form](https://www.raonadordelciutada.ad/en/frequent-asked-questions/)
3. **Keep the individual correspondence.** Under the current law the office must acknowledge receipt within 13 working days and inform the interested party of the course given to the complaint. An inadmissibility or rejection requires reasons and communication to the interested party. An investigation, if opened, should generally take no longer than three months. These are current procedural rules. The two reports below describe earlier cases. [Law 16/2024, Articles 12 and 15](https://portaljuridicandorra.ad/L2024016)

The Ombudsman can investigate and recommend changes. A resolution favouring the complainant does not by itself establish that the administration changed its decision, implemented a recommendation, or paid a benefit. The individual notice and any implementation evidence remain with their holders. [Ombudsman powers](https://www.raonadordelciutada.ad/en/frequent-asked-questions/)

## Read your published complaint by number

1. Download one or both original PDFs into a private directory outside the checkout. Name them `report-2022.pdf` and `report-2023.pdf`. Find the dossier number from your correspondence in the six-column case tables. Use an edition only if it includes the number. The table’s last cell supplies the outcome. [2022 report, PDF pages 33–49](https://www.raonadordelciutada.ad/wp-content/uploads/2024/09/Informe-anual-2022.pdf) · [2023 report, PDF pages 32–51](https://www.raonadordelciutada.ad/wp-content/uploads/2024/09/Informe-anual-2023.pdf)
2. Install `pdfplumber` and `pypdf` in the Python environment that runs Core. Compute the lowercase SHA-256 of each original, for example with `sha256sum report-2022.pdf report-2023.pdf` or PowerShell’s `Get-FileHash`. Set `GOVAPI_AD_REPORT_DIR` to the directory containing the reports. The hashes pin the files you obtained from the publisher.
3. Save a private configuration file outside Git. Each entry takes the assigned dossier number followed by one or two `year:digest` pairs in ascending order. Replace all placeholders below locally.

   ```json
   {"ad":{"my-complaint":"<assigned-number/year>|2022:<report-sha256>|2023:<report-sha256>"}}
   ```

4. Run `python serve.py --plugin plugins/ad.json --status-config /private/cases.json`. Open **Andorra**, choose the alias and click **Check status**. From an MCP client, call `get_provider_status(country="ad", alias="my-complaint")`. Each entry in `published_history` contains the report year and its English outcome. The latest selected edition supplies the top-level status.
5. To archive one case, run Bell with `--public-case ad --reference my-complaint --organization local-office --environment prod --db /private/complaint.sqlite --output /private/complaint-feed.json`. Poll again after adding the second original to the configuration and restarting Core. Each edition appears once. Load the output using Core’s `--bell-feed` and read `list_notifications(country="ad", reference="my-complaint")`. The time is the local observation time. [Bell guide](https://github.com/yellow444/govapi-bell/blob/main/SINGLE_ORGANIZATION.md#andorra-ombudsman-complaints)

## What the public reports establish

Two complaints concerning the social security fund were individually listed as pending on PDF pages 42 and 44 in 2022. On PDF page 32 in 2023, one of those same dossiers had a resolution in favour of the complainant and the other had a resolution in favour of the administration. Core checks the assigned number, the complaint category, the party-initiated origin and the disposition from the same table row. When comparing editions it also checks that the public body matches. The UI, MCP output and Bell export omit the dossier number, subject and names. [2022 original](https://www.raonadordelciutada.ad/wp-content/uploads/2024/09/Informe-anual-2022.pdf) · [2023 original](https://www.raonadordelciutada.ad/wp-content/uploads/2024/09/Informe-anual-2023.pdf)

Supported outcomes are under examination, resolution in favour of the complainant and resolution in favour of the administration. A missing row, information request, office-initiated investigation, ambiguous match or unfamiliar disposition produces no status. These historical editions cannot answer whether a newer complaint has been received or a letter delivered. The 2024 report includes aggregate outcomes and is outside this reader’s supported editions. [2024 original](https://www.raonadordelciutada.ad/wp-content/uploads/2025/05/Informe-anual-2024.pdf)

## Free alternatives and remaining access

Anyone can read the original reports without an account and search the PDFs in a browser. The official FAQ also provides direct ways to contact the office about an existing complaint. We found no published source for its filing service, independent open-source complaint-status client, or public case-status and notice-delivery API in the reviewed sources. GovAPI’s Core and Bell readers are available under Apache-2.0. [Official FAQ](https://www.raonadordelciutada.ad/en/frequent-asked-questions/) · [Ombudsman documents](https://www.raonadordelciutada.ad/es/documentos/)

An eligible complainant or their authorized representative can compare one existing acknowledgement with the individual decision, any delivery evidence and the matching report entry. The human test queue records this separately. [Deferred applicant check](../../project/HUMAN_TEST_QUEUE.md)
