"""Fetch a fixed public register URL with the Windows system HTTPS client."""

import os
from pathlib import Path
import subprocess

from adapters.submission_status import SubmissionStatusError


def system_curl():
    if os.name == "nt" and (root := os.environ.get("SystemRoot")):
        executable = Path(root) / "System32" / "curl.exe"
        if executable.is_absolute() and executable.is_file():
            return executable
    return None


def fetch_official_html(executable, url, limit, label):
    return fetch_official_document(executable, url, limit, label, "text/html")


def fetch_official_document(executable, url, limit, label, media_type):
    # Bound both the HTTP transfer and the expanded bytes arriving over the pipe.
    command = [str(executable), "-q", "--silent", "--fail", "--proto", "=https",
               "--no-location", "--max-redirs", "0", "--compressed", "--max-time", "6",
               "--max-filesize", str(limit), "--write-out", "\n%{http_code} %{content_type}",
               url]
    try:
        for attempt in range(2):
            with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as process:
                try:
                    output = process.stdout.read(limit + 257)
                    if len(output) > limit + 256:
                        raise SubmissionStatusError(f"The {label} register exceeded the read limit.")
                    code = process.wait(timeout=1)
                finally:
                    if process.poll() is None:
                        process.kill()
            if code == 0:
                break
            # curl 28 is a transport timeout. HTTP refusals must end the lookup.
            if code != 28 or attempt:
                raise SubmissionStatusError(f"The public {label} register could not be read.")
    except (OSError, subprocess.TimeoutExpired):
        raise SubmissionStatusError(f"The public {label} register could not be read.") from None
    raw, _, metadata = output.rpartition(b"\n")
    if len(raw) > limit:
        raise SubmissionStatusError(f"The {label} register exceeded the read limit.")
    if metadata.split(b";", 1)[0].lower() != f"200 {media_type}".encode("ascii"):
        raise SubmissionStatusError(f"The {label} document has an unexpected response type.")
    return raw
