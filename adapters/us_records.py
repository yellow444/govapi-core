"""Route local US aliases to the selected read-only source."""

from pathlib import Path

from adapters import chicago_311
from adapters.fda_510k import parse_reference


class USRecords:
    def __init__(self, uscis, config_dir, references, fda=None):
        self.uscis = uscis
        self.fda = fda
        self.directory = config_dir
        for alias, value in references.items():
            ref = value.strip()
            if ref.startswith("chicago:"):
                _, number = chicago_311.selector(ref)
                if number.lower() in alias:
                    raise ValueError("Keep the Chicago request number out of its public-facing alias.")
            elif ref.startswith("fda510k:"):
                k_number = parse_reference(ref)
                if k_number.lower() in alias:
                    raise ValueError("Keep the FDA K-number out of its public-facing alias.")

    def status(self, reference):
        if reference.startswith("fda510k:"):
            if self.fda is None:
                raise ValueError("Configure the FDA 510(k) public reader for this alias.")
            return self.fda.status(reference)
        if not reference.startswith("chicago:"):
            if self.uscis is None:
                raise ValueError("Configure the USCIS Sandbox reader for this alias.")
            return self.uscis.status(reference)
        mode, number = chicago_311.selector(reference)
        if mode == "live":
            raw = chicago_311.live_row(number)
        else:
            path = Path(self.directory) / f"{number}.json"
            try:
                with path.open("rb") as stream:
                    raw = stream.read(chicago_311.MAX_BYTES + 1)
            except OSError:
                raise chicago_311.ChicagoError("Place the selected Chicago JSON export beside the local configuration.") from None
        return chicago_311.project(raw, number, mode)
