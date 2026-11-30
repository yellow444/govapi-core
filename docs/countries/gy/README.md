# Guyana · Follow an environmental screening notice

An affected person can challenge the Environmental Protection Agency's decision to exempt a proposed project from an environmental impact assessment (EIA). The EPA publishes the screening notice and reasons. Section 11(3) of the Environmental Protection Act provides for an appeal to the Environmental Assessment Board within 30 days of publication of the Agency's decision. For a specific project, use the notice and verify its publication and filing arrangements with the Board. The web posting date may differ from publication in a newspaper. [Environmental Protection Act, section 11](https://mola.gov.gy/laws/Volume%206%20Cap.%2018.01%20-%2023.011696964321.pdf#page=21) · [EPA's process guide](https://epaguyana.org/wp-content/uploads/2025/10/The-Environmental-Authorisation-process-1.pdf)

1. Open EPA's **Public Notices**. Find the project, follow **View More**, then **Download**. Read the PDF to identify the project, the reasons for exempting it and the Board's instructions for lodging an appeal. A notice can cover several proposed activities. Use the Board's contact information in that notice if you intend to participate. There is no fee or account for reading the published notices. The authority's website is a free alternative to GovAPI. [Public Notices](https://epaguyana.org/downloads/public-notices/) · [Project summaries](https://epaguyana.org/downloads/project-summary/)
2. From the official download link, copy the numeric `wpdmdl` value and the complete URL segment immediately after `/download/`. This reader supports the `30-days-public-notice-` series. Save both under a local alias outside the checkout, for example `{"gy":{"my-environment":"<download ID>|<complete notice slug>"}}`.
3. In the Python environment used to run Core, install the project's optional PDF reader with `python -m pip install pypdf==6.13.1`. From Core run `python serve.py --plugin plugins/gy.json --status-config "<private-mapping.json>"`. Select **Guyana → Check status**, or call `get_provider_status(country="gy", alias="my-environment")`.
4. **EIA exemption notice published** means the official JSON record identifies the selected notice, and the downloadable PDF states the exemption, the affected person's appeal route and the 30-day provision. `publication_date` is the EPA website record's UTC publication date. Core returns no project title, identifier, PDF, contact information or calculated deadline. The notice says nothing about whether a permit was subsequently issued, anyone lodged an appeal, or the Board ruled on it. Confirm those questions with the relevant authority. [EPA public notices API collection](https://epaguyana.org/wp-json/wp/v2/wpdmpro?wpdmcategory=15)

### Bell for one organization

With Core running, execute this command from the Bell checkout:

```sh
python bell.py --db "<guyana.db>" --public-case gy --core-port 8765 --reference my-environment --organization my-office --environment prod --output "<guyana-feed.json>"
```

Restart Core with the same plugin and mapping plus `--bell-feed "<guyana-feed.json>"`. Open **Notifications** or call `list_notifications(country="gy", reference="my-environment")`. Bell records when your organization first observed the published notice. Repeated reads preserve one observation for that alias. The feature reads public records on demand and sends no appeals or messages.

### Source and verification

The EPA uses a public WordPress API and publishes its own notices. WordPress Download Manager is open-source software. We did not establish an open license for EPA's full deployment or the notice PDFs. GovAPI reads the public source and retains the local observation. [EPA public collection](https://epaguyana.org/downloads/public-notices/) · [Download Manager source](https://wordpress.org/plugins/download-manager/)

On 30 November 2026, the official collection reported 421 publications. Five recent original PDFs contained the exemption and appeal language. Three independent end-to-end adapter reads returned portal publication dates of 19 or 23 November. Two Bell imports of the same notice produced one observation. Both Core HTTP and a separately installed MCP wheel returned the expected publication date, and MCP returned the archived notification. No application or appeal was submitted.
