# Qatar · Track a .qa domain dispute

A business that filed a complaint about a .qa domain can read WIPO's public case summary without an account or fee. Core returns the panel's transfer order and decision date, or the published termination of the proceeding. The transfer order concerns the dispute. The registry implements it separately, and court proceedings can affect implementation. [WIPO's Qatar service](https://www.wipo.int/en/web/amc/domain-name-disputes/cctld/qa/index)

## Read an existing case

1. Open **View Case Details** and enter the assigned WIPO case number. Confirm the full complainant name and the single ASCII .qa domain, including any suffix such as .com.qa. Supported case numbers start with DQA. [WIPO case search](https://www.wipo.int/en/web/amc/domain-name-disputes/search/index)
2. Save the three values under an alias in a JSON file outside the repositories. Replace the illustrative placeholders with the values from the same public case summary.

   ```json
   {"qa":{"my-domain-case":"<DQA case number>|<lowercase domain>|<full complainant>"}}
   ```

3. Install `beautifulsoup4` in the Python environment running Core. From the Core checkout run `python serve.py --plugin plugins/qa.json --status-config /private/cases.json`. Open **Qatar**, select the alias and click **Check status**. A bot connected to the same local Core can call `get_provider_status(country="qa", alias="my-domain-case")`. Core sends the case number to WIPO's public search form, then checks the domain and complainant locally. Only the alias, outcome, available date and source information are needed in downstream tools. [MCP setup](../../../MCP.md)
4. Read **Transfer ordered** as the panel's remedy. **Proceeding terminated** records the end of the proceeding. The two verified termination summaries gave neither a reason nor a decision date. Cases with different or ambiguous layouts, outcomes or multiple domains require manual review. [WIPO's published case lists](https://www.wipo.int/amc/en/domains/decisionsx/index-cctld.html)
5. To retain a result for one organization, use Bell's public-case reader for `qa` with that alias. Bell records when the organization observed the public result. The decision date, where available, comes from WIPO. [Single-organization setup](https://github.com/yellow444/govapi-bell/blob/main/SINGLE_ORGANIZATION.md)

## Filing and personal notices

An eligible complainant or representative prepares the electronic complaint with the Qatar model form and pays the applicable filing fee. Section 16 of the rules requires the provider to send the decision to the parties, registrar and registry. A party can compare that communication to its public case number. Party delivery and subsequent registry implementation require the holder's records. An external filing API, notification subscription and developer TEST were unconfirmed in this review. [Qatar rules](https://www.wipo.int/documents/d/amc/docs-en-qarules.pdf) · [WIPO model pleadings](https://www.wipo.int/en/web/amc/domain-name-disputes/cctld/qa/index) · [WIPO fees](https://www.wipo.int/en/web/amc/domain-name-disputes/fees/cctlds/index)

## Free tools and public source code

WIPO provides the free search used in step 1. For historical research, the MIT-licensed UDRP research project publishes code, notebooks and data-processing tools. A separate public repository contains scripts for downloading and parsing WIPO decisions. Its repository tree showed no license file at review. Neither project's documentation demonstrated a live, single-case status reader for Qatar that checks the case number, domain and party. GovAPI's reader is available under Apache-2.0. [UDRP research code](https://github.com/boladjivinny/udrp-artifacts) · [WIPO decision scripts](https://github.com/roccivic/wipo-udrp) · [GovAPI license](../../../LICENSE)
