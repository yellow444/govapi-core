# Guinea-Bissau · follow a detailed import declaration

The [Customs import manual](https://alfandegas.mef.gw/manual-de-importacao/1-2-2-2-declaracao-em-detalhe/) describes the detailed declaration (DD). The [inspection procedure](https://alfandegas.mef.gw/manual-de-importacao/verificacao-fisica/) explains how a declarant can follow a request for clarification or supporting documents.

1. The examiner sends a message through the SYDONIA World mailbox. The declarant sees an alert on the dashboard. Processing pauses until the request is satisfied.
2. The examiner records the inspection report (*Boletim de Visita*). The manual requires this step for the DD to move from *Em Verificação* to *Liquidada*.
3. For an existing case, compare the reference on the message with the declaration and inspection report. Confirm the account role and whether the same DD can be read again.

Bell could record the first local observation of a changed stage with permitted repeat access. The inbox alert is a documented provider message. Delivery outside the portal, the exact lookup key and an external API remain unverified.

The [external user rules](https://alfandegas.mef.gw/legislacao/habilitacao-usuarios-externos/) require institutions and users with a legitimate interest to apply to the customs authority (DGA) for prior approval. Confirm the scope of access to the declaration and inbox before any repeated reads.

## DGCP procurement registers

The public [2025 awards PDF](https://dgcp.mef.gw/concursos/concursos-lancados/64-lista-dos-concursos-janeiro-a-dezembro-de-2025/file) and [2025 contracts PDF](https://dgcp.mef.gw/concursos/contratos-lancados/62-contratos-janeiro-a-dezembro-de-2025/file) use the same process number under `Numero de Processo` and `Número de Concurso`. Match the full number, including leading zeros. Core requires one award and accepts at most one matching contract. A null contract means the annual report contains no matching entry. Check other editions separately.

Install `pdfplumber` in Core's Python environment. Put `{"gw":{"my-tender":"0999/EXAMPLE/FINEX/2025"}}` in a private status file outside the checkout. Replace the fictional number with your process number.

```sh
python serve.py --plugin plugins/gw.json --status-config /private/status.json
curl 'http://127.0.0.1:8765/api/provider-status?country=gw&reference=my-tender'
```

Core returns the supplier, award amount in FCFA, opening and registration dates, and any matching contract number, amount, date and DGCP visa date. Bell compares these fields using a supplier digest. Run this command from the Bell checkout with one database per process.

```sh
python bell.py --db /private/tender.sqlite --public-case gw --reference my-tender --organization office --environment prod --output /private/tender.json
```

Repeat the command to detect changes. An incomplete report, conflicting records or an ambiguous match leaves the last observation intact. Add `--bell-feed /private/tender.json` to Core to read the archive. Confirm access terms before scheduling checks.
