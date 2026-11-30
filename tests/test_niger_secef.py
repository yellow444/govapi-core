from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from adapters import niger_secef as ne
from adapters.submission_status import SubmissionStatusError


def frame(data, reply=False, seq=0x2A, command=0x38, state=ne.CLOSE_STATUS):
    fields = bytes([seq, command]) + data + (b"\x04" + state if reply else b"") + b"\x05"
    body = bytes([len(fields) + 0x21]) + fields
    checksum = bytes(0x30 + (int(n, 16)) for n in f"{sum(body):04X}")
    return b"\x01" + body + checksum + b"\x03"


class NigerCloseTests(TestCase):
    def setUp(self):
        self.device, self.issuer = "ZZ" + "0" * 8 + "-1", "SYNTHETIC"
        self.sig = "TEST" * 6
        self.stamp = "20990405123456"
        self.command = frame(b"")
        self.data = f"4,9,FV,{self.stamp},{self.device},{self.issuer},{self.sig}".encode()
        self.response = frame(self.data, True)
        self.printed = {"counters": "4/9 FV", "qr": f"F;{self.device};{self.sig};{self.issuer};{self.stamp}"}

    def test_close_is_bound_to_this_frame_and_printout(self):
        def check(req, res, paper):
            return ne.parse_close(req, res, paper, self.issuer, self.device)
        self.assertEqual(check(self.command, self.response, self.printed), "2099-04-05T12:34:56")
        for req, res, paper in [
                (frame(b"", seq=0x2B), self.response, self.printed),
                (self.command, frame(self.data, True, command=0x35), self.printed),
                (self.command, frame(self.data, True, state=b"\x80" * 6), self.printed),
                (self.command, frame(self.data.replace(b"4,9,FV", b"10,9,FV"), True), self.printed),
                (self.command, frame(self.data.replace(b",FV,", b",FA,"), True), self.printed),
                (self.command, frame(self.data.replace(self.stamp.encode(), b"20990230123456"), True), self.printed),
                (self.command, self.response[:-5] + b"0000\x03", self.printed),
                (self.command, b"\x01\x20" + self.response[2:], self.printed),
                (self.command, self.response, {**self.printed, "counters": "4/10 FV"}),
                (self.command, self.response, {**self.printed, "qr": self.printed["qr"].replace(self.sig, "OTHER" * 5)}),
                (self.command, self.response, {**self.printed, "qr": self.printed["qr"].replace(self.issuer, "OTHER")})]:
            with self.assertRaises(ValueError):
                check(req, res, paper)

    def test_private_digests_and_declared_environment(self):
        with TemporaryDirectory() as loc:
            folder = Path(loc)
            digests = []
            for data, ext in ((self.command, ".bin"), (self.response, ".bin"), (json.dumps(self.printed).encode(), ".json")):
                digest = sha256(data).hexdigest()
                (folder / (digest + ext)).write_bytes(data)
                digests.append(digest)
            ref = "|".join(digests)
            binds = set()
            for env in ("demo", "test", "prod"):
                client = ne.NigerMcf(loc, self.issuer, self.device, env)
                with patch("socket.socket", side_effect=AssertionError("No network on a saved record")):
                    value = client.status(ref)
                self.assertEqual((value["state"], value["environment"]), (ne.STATE, env))
                binds.add(client.binding(ref))
            self.assertEqual(len(binds), 3)
            (folder / (digests[2] + ".json")).write_text("{}")
            with self.assertRaises(SubmissionStatusError):
                client.status(ref)
