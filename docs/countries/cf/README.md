# Central African Republic · preliminary import validation

The [Finance Ministry's eDouanes instructions](https://finances.gouv.cf/projet/16/e-douanes) describe electronic submission and validation of commercial import and export declarations (DIC and DEC) and preliminary import declarations (DPIV). Since April 2020 a validated DPIV is required for customs declarations with a free-on-board value of at least XAF 1 million, except exempt goods.

## Search and export

The [eDouanes user guide](https://edouanes.cf/assets/downloads/Guide%20soumission%20DIC%20DEC%20DPI.pdf#page=26) (pp. 25–28) describes basic and advanced searches for an operator's existing files. The results show the DVT reference and DPI number after submission, the DPI status and the DPIV number after issuance. Operators can export the results as CSV, Excel or PDF. The issued DPIV is also printable from the DVT authorizations tab.

The DPI states are `Stocké`, `Rejeté`, `Requête – réponse requise`, `En cours de finalisation` and `DPIV émise`. The clarification step refers to an email. The DVT has its own states: `Stocké`, `En attente d’autorisation`, `En suspens`, `Validé` (DIVC or DEC issued) and `Annulé`.

The [process diagram](https://edouanes.cf/assets/downloads/Processus%20DVT-DPI%20-D%C3%A9claration%20en%20RCA.pdf) describes an emailed DPIV PDF for the declarant and separate customs clearance in Sydonia++. Its threshold labels differ. Check the [customs notice](https://edouanes.cf/assets/Note%20de%20service%20DGDDI%20sur%20DPIV%20obligatoire%20au%201er%20juillet%202020.pdf) and the ministry instructions for applicability. Ask Customs which field links the DPIV to the registered customs declaration.

## Evidence needed for a local import

The public guide shows screen labels. The CSV headers and layout remain unverified. Ask an authorized operator for two redacted CSV exports of the same submitted DPI at different stages. Preserve the header row, delimiter, encoding, quoting and status values. Replace the DPI number with the same pseudonym in both files and remove personal, commercial and other identifying details.

For Core, verify that the DPI number identifies the same row across exports and that an empty DPIV number is valid before issuance. For Bell, compare the DPI status across imports and record the time the change was first observed locally. Reimporting the same file should produce no new change. The provider's transition time and email delivery require separate evidence.
