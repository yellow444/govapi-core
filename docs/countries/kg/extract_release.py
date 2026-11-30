"""Copy the first full raw JSONL record for a known Kyrgyz procurement from an operator's local archive."""

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Original 2022.jsonl.gz")
    parser.add_argument("directory", type=Path, help="Existing private output directory outside Core")
    args = parser.parse_args()
    directory = args.directory.resolve()
    if not directory.is_dir() or directory.is_relative_to(Path(__file__).resolve().parents[3]):
        parser.error("Select a private output directory outside the repository.")
    ocid = input("Procurement OCID: ").strip()
    if not re.fullmatch(r"ocds-h7i0z4-[1-9][0-9]{0,17}", ocid):
        parser.error("Enter the procurement's complete archive OCID.")

    with gzip.open(args.archive, "rb") as stream:
        while line := stream.readline(8 * 1024 * 1024 + 1):
            if len(line) > 8 * 1024 * 1024:
                # Skip the rest of this line in bounded chunks.
                while line and not line.endswith(b"\n"):
                    line = stream.readline(8 * 1024 * 1024)
                continue
            record = json.loads(line)
            if not isinstance(record, dict) or record.get("ocid") != ocid:
                continue
            if record.get("tag") != ["compiled"]:
                continue
            digest = hashlib.sha256(line).hexdigest()
            output = directory / f"{digest}.json"
            with NamedTemporaryFile(dir=directory, delete=False) as temp:
                temporary = Path(temp.name)
            try:
                temporary.write_bytes(line)
                try:
                    os.link(temporary, output)
                except FileExistsError:
                    if output.is_symlink() or output.stat().st_size != len(line) or output.read_bytes() != line:
                        parser.error("A different file exists at the selected digest path.")
            finally:
                temporary.unlink(missing_ok=True)
            print("Saved or verified one compiled release. Inspect the private directory for its digest and contents.")
            return
    parser.exit(1, "No supported compiled release for that OCID was found in this file.\n")


if __name__ == "__main__":
    main()
