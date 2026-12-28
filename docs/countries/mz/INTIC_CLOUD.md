# Check a licensed cloud provider in Mozambique

INTIC publishes a cloud provider register. The September 2026 edition lists four organizations and gives no locations. The December edition includes 11 rows with locations. A provider can appear in several rows. [INTIC licensing publications](https://intic.gov.mz/registo-e-licenciamento/) · [September PDF](https://intic.gov.mz/wp-content/uploads/2026/10/Lista-de-Provedores-de-Servicos-de-Computacao-Nuvem-Licenciados.pdf) · [December PDF](https://intic.gov.mz/wp-content/uploads/2026/12/Lista-de-Provedores-de-Servicos-de-Computacao-Nuvem-Licenciados_Dezembro.pdf)

## Check the official publication for free

1. Open **Registo e Licenciamento** and select **Lista de Provedores de Servicos de Computacao Nuvem Licenciados**. The PDF opens without an account or payment. [Official publications](https://intic.gov.mz/registo-e-licenciamento/)
2. Find every row with the complete legal name under **Nome da Entidade**. Read **Tipo de Serviço**, **Categoria** and, when present, **Localização** on each row.
3. Read the *Maputo* month and year printed **below** the table. The upload directory in the URL can give a different month. A missing row leaves the selected organization’s licensing status unconfirmed.

## Read the same row in Core

1. In the Core Python environment run `python -m pip install beautifulsoup4 pdfplumber`. The plugin follows the regulator’s named publication from its index on every lookup. The organization name stays in the local process.
2. Save this JSON outside the checkout, for example as `../private/mz-status.json`. Replace the placeholder with the name exactly as printed, including punctuation and legal form. Join line-wrapped names with spaces. Choose a neutral local alias.

   ```json
   {"mz": {"my-provider": "cloud|EXAMPLE CLOUD PROVIDER, LDA"}}
   ```

3. From the Core checkout run `python serve.py --plugin plugins/mz.json --status-config ../private/mz-status.json`. Open the local address it prints, select **Mozambique**, choose **my-provider** and click **Check status**.
4. Core returns the printed month as `register_edition`, the PDF link and a sorted `licence_rows` list. Each row has a `category` and a `location`. The September location is null. The existing `licence_category` field holds the common category or null when categories differ.
5. Connect the local read-only MCP bridge to the same Core port. Call `get_provider_status` with `{"country":"mz","alias":"my-provider"}`. [MCP setup](../../../MCP.md)

## Follow changes with Bell

Run this command from the Bell checkout with Core running. Use one private archive per provider.

```sh
python bell.py --public-case mz --reference my-provider --organization office --environment prod --db /private/cloud.sqlite --output /private/cloud.json
```

The first successful read establishes a baseline. Bell records a new observation when a category or location changes, including a return to a previous set of rows. A new printed month or a different row order alone adds nothing. An unavailable or ambiguous record leaves the archive intact. A missing provider alone does not establish revocation.

Restart Core with the same configuration and `--bell-feed /private/cloud.json`. Call `list_notifications(country="mz", reference="my-provider")` to see the observed rows, the publication month and the local observation time. INTIC publishes no delivery events. [Deferred human test queue](../../project/HUMAN_TEST_QUEUE.md)

## Available software and reuse

The free alternative is to open INTIC’s PDF and read the row directly. Its site displays an all-rights-reserved notice. The guide links to the original. GovAPI publishes its own reader under Apache-2.0. The independent MIT-licensed pdfplumber library extracts PDF tables. A GitHub repository search for the INTIC licensing URL and for INTIC, Mozambique and cloud did not establish another public, dedicated client for this list. The search covers public repository metadata and READMEs. [INTIC](https://intic.gov.mz/registo-e-licenciamento/) · [GovAPI licence](../../../LICENSE) · [pdfplumber](https://github.com/jsvine/pdfplumber) · [Repository search](https://github.com/search?q=%22intic.gov.mz%2Fregisto-e-licenciamento%22+in%3Areadme&type=repositories)
