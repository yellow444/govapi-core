# Check a licensed cloud provider in Mozambique

A cloud customer or procurement team can check which category the ICT regulator, INTIC, published for a provider. The September 2026 edition lists four organizations under *Avançada*. Its rows give the legal name, service and category. The printed month dates the list. Licence numbers, issuance and expiry dates, application progress and delivery to the applicant are separate evidence. [INTIC licensing publications](https://intic.gov.mz/registo-e-licenciamento/) · [Dated register](https://intic.gov.mz/wp-content/uploads/2026/10/Lista-de-Provedores-de-Servicos-de-Computacao-Nuvem-Licenciados.pdf)

## Check the official publication for free

1. Open **Registo e Licenciamento** and select **Lista de Provedores de Servicos de Computacao Nuvem Licenciados**. The PDF opens without an account or payment. [Official publications](https://intic.gov.mz/registo-e-licenciamento/)
2. Find the complete legal name under **Nome da Entidade**. Read **Tipo de Serviço** and **Categoria** on the same row. The first column numbers the rows.
3. Read the *Maputo* month and year printed **below** the table. The upload directory in the URL can give a different month. A missing row leaves the selected organization’s licensing status unconfirmed.

## Read the same row in Core

1. In the Core Python environment run `python -m pip install beautifulsoup4 pdfplumber`. The plugin follows the regulator’s named publication from its index on every lookup. The organization name stays in the local process.
2. Save this JSON outside the checkout, for example as `../private/mz-status.json`. Replace the placeholder with the name exactly as printed, including punctuation and legal form. Join line-wrapped names with spaces. Choose a neutral local alias.

   ```json
   {"mz": {"my-provider": "cloud|EXAMPLE CLOUD PROVIDER, LDA"}}
   ```

3. From the Core checkout run `python serve.py --plugin plugins/mz.json --status-config ../private/mz-status.json`. Open the local address it prints, select **Mozambique**, choose **my-provider** and click **Check status**.
4. A confirmed match shows the published result, the category *Avançada* and the register edition as `YYYY-MM`. The response also links the actual PDF read. A changed layout, duplicate name, unsupported category or missing match leaves the lookup unconfirmed.
5. Connect the local read-only MCP bridge to the same Core port. Call `get_provider_status` with `{"country":"mz","alias":"my-provider"}`. The bridge from this checkout returns `licence_category`, `register_edition`, `source_url` and `retrieval` along with the result. [MCP setup](../../../MCP.md)

The positive lookup was checked against a real multi-line organization row through Core and the installed MCP bridge. The organization’s name stays outside public Git. INTIC supplies a dated list with no change events, so the public read returns an empty event list. The service has no Bell feed. A provider with its licensing correspondence can separately compare the decision date and delivery channel with its own records. [Deferred human test queue](../../project/HUMAN_TEST_QUEUE.md)

## Available software and reuse

The free alternative is to open INTIC’s PDF and read the row directly. Its site displays an all-rights-reserved notice. The guide links to the original. GovAPI publishes its own reader under Apache-2.0. The independent MIT-licensed pdfplumber library extracts PDF tables. A GitHub repository search for the INTIC licensing URL and for INTIC, Mozambique and cloud did not establish another public, dedicated client for this list. The search covers public repository metadata and READMEs. [INTIC](https://intic.gov.mz/registo-e-licenciamento/) · [GovAPI licence](../../../LICENSE) · [pdfplumber](https://github.com/jsvine/pdfplumber) · [Repository search](https://github.com/search?q=%22intic.gov.mz%2Fregisto-e-licenciamento%22+in%3Areadme&type=repositories)
