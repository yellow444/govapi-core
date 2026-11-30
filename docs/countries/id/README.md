# Indonesia · Track a public complaint in Central Java

Central Java’s provincial government provides LaporGub for public-service complaints. A resident can use the provincial tracking code to check the case. Anyone can open a publicly listed complaint without an account or fee. Filing through the provincial website requires login. Indonesia’s national SP4N-LAPOR! uses its own reporting system. [Province and filing options](https://laporgub.jatengprov.go.id/) · [Public directory](https://laporgub.jatengprov.go.id/jelajah) · [National reporter FAQ](https://layanan.lapor.go.id/faq)

## Read one public case

1. Use **Jelajah Aduan** to open a publicly listed complaint. Check the tracking code in **Rincian Aduan** and the **Public** badge beside its current status. Keep the code locally. The reader supports **Verifikasi** (verification) and **Selesai** (closed). Closure records the portal’s disposition. Establishing whether a repair actually took place requires other evidence.
2. Save the following UTF-8 JSON outside the Core and Bell checkouts. Replace the placeholder with the full provincial code. Choose a neutral alias.

   ```json
   {"id":{"my-report":"<full public provincial tracking code>"}}
   ```

3. Install the parser in the Python environment that runs Core with `python -m pip install "beautifulsoup4>=4.12,<5"`. Start Core with `python serve.py --plugin plugins/id.json --status-config "<absolute mapping path>"`. Open the printed local address, select **Indonesia** and confirm the **Central Java · LaporGub public complaints** heading, choose **my-report** and click **Check status**. A connected MCP client can use `get_provider_status(country="id", alias="my-report")`.
4. Core retrieves one HTTPS page from the official provincial host at `/detail/<code>.html`. It requires the same full code in the page title and in the complaint card. Only the current badge paired with **Public** in the same card header qualifies. The **Proses** timeline can contain earlier steps and separate agency responses. Core returns the status and provincial source. It omits tracking codes, dates of past steps, author details, descriptions, photos and response text.

## Observe it in Bell

Keep Core running. From the Bell checkout use the port printed by Core and private paths for the organization.

```sh
python bell.py --public-case id --reference my-report --organization local-office --environment prod --core-port 8765 --db "<private-directory>/laporgub.db" --output "<private-directory>/laporgub.json"
```

Restart Core with the same options plus `--bell-feed "<private-directory>/laporgub.json"`. Open Bell or call `list_notifications(country="id", reference="my-report")`. An unchanged repeat adds zero observations. The first observation of a supported status carries the local observation time. The public status supplies no private notice or delivery timestamp.

## Evidence, alternatives and deferred check

Two existing public provincial complaints returned **Verifikasi** and **Selesai** through Core’s browser interface and the installed read-only MCP. Bell added one observation per case and zero on each unchanged repeat. The free directory and the province’s **Lacak Aduan** search are alternatives for residents. A published applicant API, developer TEST, repository for the deployed portal and general licence to republish the complaint corpus were not established. [Provincial service](https://laporgub.jatengprov.go.id/tentang) · [Provincial directory](https://laporgub.jatengprov.go.id/jelajah)

A Central Java resident with an existing public complaint can compare the code in their acknowledgement with the code, badge and visibility on its detail page. Check any actual message in the resident’s own channel and record its time independently. That comparison is deferred. The national service's public story feed redirected a selected detail link to its homepage in a separate check. Its generic process diagram does not establish an individual case status. [National public stories](https://layanan.lapor.go.id/kisah-sukses)
