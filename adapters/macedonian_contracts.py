"""Read a concluded contract in an annual Public Procurement Bureau CSV."""
import csv
from datetime import date
import os
from pathlib import Path
import re

from adapters.submission_status import SubmissionStatusError


STATE = "Concluded contract listed in the selected Bureau file"
COLUMNS = ("ProcessNumber", "ContractNumber", "VendorName", "ContractDate", "DateOfDispatchBJN")
MAX_SIZE = 96 * 1024 * 1024


class MacedonianContract:
    def __init__(self, directory):
        self.directory = Path(directory).expanduser().resolve()
        self.checkout = Path(__file__).resolve().parents[1]
        if self.directory.is_relative_to(self.checkout) or not self.directory.is_dir():
            raise ValueError("Choose a directory outside Core for the Bureau's annual CSV files.")

    def status(self, reference):
        fields = reference.split("|")
        if (len(fields) not in (3, 4) or not all(x and x == x.strip() and x.isprintable() for x in fields)
                or not re.fullmatch(r"20[0-9]{2}", fields[0])
                or not re.fullmatch(r"[0-9]{5}/[0-9]{4}(?:/K[0-9]+)?", fields[1])):
            raise ValueError("Use edition|process number|contract number, optionally followed by |supplier.")
        year, process, contract, *supplier = fields
        path = (self.directory / f"skluceni-dogovori-za-javni-nabavki_esjn_{year}.csv").resolve()
        if path.parent != self.directory or not path.is_file():
            raise SubmissionStatusError("The selected Bureau edition is unavailable.")
        match = None
        try:
            with path.open(encoding="utf-16", newline="") as stream:
                if os.fstat(stream.fileno()).st_size > MAX_SIZE:
                    raise SubmissionStatusError("The selected Bureau edition exceeds the read limit.")
                rows = csv.reader(stream, delimiter=";", strict=True)
                header = next(rows, [])
                if any(header.count(field) != 1 for field in COLUMNS):
                    raise ValueError
                process_col, contract_col, supplier_col, date_col, dispatch_col = map(header.index, COLUMNS)
                for row in rows:
                    if len(row) != len(header):
                        raise ValueError
                    if row[process_col].strip() != process or row[contract_col].strip() != contract:
                        continue
                    if supplier and row[supplier_col].strip() != supplier[0]:
                        continue
                    if match is not None:
                        raise SubmissionStatusError("More than one Bureau entry matches the local reference.")
                    match = (date.fromisoformat(row[date_col].strip()), date.fromisoformat(row[dispatch_col].strip()))
        except (OSError, UnicodeError, ValueError, csv.Error):
            raise SubmissionStatusError("The Bureau file could not be read in its published format.") from None
        if match is None or match[0].year != int(year):
            raise SubmissionStatusError("No matching contract was found in that annual edition.")
        return {"state": STATE, "contract_date": match[0].isoformat(), "bureau_dispatch_date": match[1].isoformat(),
                "source": f"North Macedonia Public Procurement Bureau · {year} concluded-contracts edition (CC0)",
                "events": []}
