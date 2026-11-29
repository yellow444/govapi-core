"""Redacted local records of human-confirmed KSeF TEST sends."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


def timestamp(value):
    stamp = datetime.fromisoformat(value)
    if stamp.utcoffset() is None:
        raise ValueError("Expected a timestamp with a timezone.")
    return stamp.astimezone(timezone.utc).isoformat()


class KsefTestStore:
    def __init__(self, state_path: Path, core_path: Path):
        self.path = state_path.resolve()
        self.core_path = core_path.resolve()
        if self.path.is_relative_to(self.core_path):
            raise ValueError("Keep KSeF TEST state outside the Core checkout.")
        self.path.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _record(directory):
        metadata = json.loads((directory / "operation.json").read_text(encoding="utf-8-sig"))
        alias = metadata["operation"]
        if not isinstance(alias, str) or not re.fullmatch(r"local-(?:[0-9a-f]{12}|[0-9a-f]{24})", alias):
            raise ValueError("Invalid local alias.")
        record = {"environment": "TEST", "form": "FA(3)", "operation": alias, "state": "pending",
                  "completed_utc": timestamp(metadata["created_utc"])}
        if (directory / "uncertain").exists():
            record["state"] = "uncertain"
        summary_path = directory / "summary.json"
        if summary_path.is_file():
            # The CLI reserves this path before the send and fills it at completion.
            try:
                summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
            except (UnicodeError, json.JSONDecodeError):
                return record
            if (summary.get("environment") != "TEST" or summary.get("host") != "https://api-test.ksef.mf.gov.pl"
                    or summary.get("form") != "FA(3)" or summary.get("identifiers_redacted") is not True):
                raise ValueError("Invalid KSeF TEST summary.")
            record["completed_utc"] = timestamp(summary["completed_utc"])
            flags = ("authenticated", "submitted", "post_send_status_observed", "session_closed",
                     "invoice_listed", "upo_retrieved", "raw_upo_saved", "correlation_verified", "acknowledged")
            if all(summary.get(key) is True for key in flags):
                record["state"] = "acknowledged"
            elif summary.get("submitted") is True:
                record["state"] = "submitted"
        return record

    def list(self):
        records = []
        for metadata in self.path.glob("*/operation.json"):
            try:
                records.append(self._record(metadata.parent))
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                continue
        return sorted(records, key=lambda item: item["completed_utc"], reverse=True)

    def send(self, attempt):
        if not isinstance(attempt, str) or not re.fullmatch(r"[a-f0-9]{32}", attempt):
            raise ValueError("Invalid KSeF TEST attempt.")
        directory = self.path / attempt
        try:
            # Inherit the operator directory's Windows ACL so the native SDK can use it.
            directory.mkdir(mode=0o777 if os.name == "nt" else 0o700)
        except FileExistsError:
            # The directory reserves this attempt across requests, restarts and processes.
            try:
                return self._record(directory)
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                raise RuntimeError("This attempt is already reserved. Check its local record.") from None
        except OSError:
            raise RuntimeError("The operator state directory is unavailable.") from None
        try:
            metadata = {"operation": "local-" + attempt[:24], "created_utc": datetime.now(timezone.utc).isoformat()}
            pending = directory / "operation.tmp"
            pending.write_text(json.dumps(metadata), encoding="utf-8")
            pending.replace(directory / "operation.json")
            powershell = shutil.which("pwsh") or shutil.which("powershell")
            script = self.core_path / "adapters" / "ksef-test" / "run.ps1"
            if not powershell or not script.is_file():
                raise OSError
            with (directory / "operator.log").open("xb") as log:
                subprocess.run([powershell, "-NoProfile", "-File", str(script), "send",
                                "-LocalSummary", str(directory / "summary.json")],
                               cwd=self.core_path, stdout=log, stderr=subprocess.STDOUT, timeout=420, check=True)
            if not (directory / "summary.json").is_file():
                raise ValueError
            return self._record(directory)
        except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError):
            try:
                (directory / "uncertain").touch()
            except OSError:
                pass
            raise RuntimeError("Outcome uncertain. Inspect this attempt locally before starting another.") from None
