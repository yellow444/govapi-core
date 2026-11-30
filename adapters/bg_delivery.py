"""Read one TEST sender message with the Bulgarian eDelivery WCF binding."""

import os
from pathlib import Path
import re
import subprocess


class BulgarianDeliveryError(Exception):
    """The TEST helper could not read the configured message."""


class BulgarianDelivery:
    def __init__(self, thumbprint):
        self.helper = Path(__file__).parent / "bg-edelivery/bin/Release/net48/GovApi.EDelivery.exe"
        if os.name != "nt" or not self.helper.is_file() or not re.fullmatch(r"[0-9a-fA-F]{40}", thumbprint):
            raise ValueError("Build the Windows sender helper and configure its TEST certificate thumbprint.")
        self.thumbprint = thumbprint

    def status(self, reference):
        if not re.fullmatch(r"[1-9][0-9]{0,9}", reference) or int(reference) > 2147483647:
            raise ValueError("Use the ID of an existing, authorized sent TEST message.")
        state = self.call(reference)
        if state not in ("Sent", "Opened by recipient"):
            raise BulgarianDeliveryError("The TEST helper returned an invalid delivery state.")
        return {"state": state, "events": []}

    def call(self, *fields):
        try:
            env = {name: value for name, value in os.environ.items() if not name.startswith("GOVAPI_")}
            env["GOVAPI_BG_CERT_THUMBPRINT"] = self.thumbprint
            result = subprocess.run([str(self.helper)], input="\n".join(fields) + "\n", capture_output=True, env=env,
                                    text=True, check=True, timeout=32, creationflags=subprocess.CREATE_NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            raise BulgarianDeliveryError("The TEST delivery service could not confirm the operation.") from None
        return result.stdout.strip()
