"""Build the release MCPB and its official registry metadata with Python 3.11+."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import tomllib
import zipfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BRIDGE_FILES = ("mcp_server.py", "govapi_mcp/__init__.py", "govapi_mcp/contracts.py", "LICENSE")


def json_bytes(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def build(output):
    version_source = (ROOT / "govapi_mcp/__init__.py").read_text(encoding="utf-8")
    version = re.search(r'^__version__ = "([0-9]+\.[0-9]+\.[0-9]+)"$', version_source, re.MULTILINE)
    if not version:
        raise ValueError("The bridge must declare a three-part release version.")
    version = version.group(1)
    package = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    runtime = tomllib.loads((HERE / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    for field in ("requires-python", "dependencies"):
        if package[field] != runtime[field]:
            raise ValueError(f"Update the MCPB runtime {field} and its uv.lock to match the wheel.")

    manifest = json.loads((HERE / "manifest.template.json").read_text(encoding="utf-8"))
    manifest["version"] = version
    files = {name: (ROOT / name).read_text(encoding="utf-8").encode("utf-8") for name in BRIDGE_FILES}
    for name in ("pyproject.toml", "uv.lock"):
        files[name] = (HERE / name).read_text(encoding="utf-8").encode("utf-8")
    files["manifest.json"] = json_bytes(manifest)

    output.mkdir(parents=True, exist_ok=True)
    bundle = output / f"govapi-mcp-{version}.mcpb"
    with zipfile.ZipFile(bundle, "w") as archive:
        for name in sorted(files):
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, files[name])

    registry = json.loads((HERE / "server.template.json").read_text(encoding="utf-8"))
    registry["version"] = version
    digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
    registry["packages"][0].update(
        identifier=f"{registry['repository']['url']}/releases/download/v{version}/{bundle.name}",
        fileSha256=digest,
    )
    (output / "server.json").write_bytes(json_bytes(registry))
    print(f"{bundle.name}  sha256:{digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "mcpb")
    build(parser.parse_args().output)
