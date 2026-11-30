"""Read published Madrid Monitor office actions for a privately selected registration."""
from collections import defaultdict
from contextlib import contextmanager
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile, ZipFile, is_zipfile

from adapters.submission_status import SubmissionStatusError
from govapi_mcp.contracts import LOCAL_REFERENCE
from madrid_regions import REGIONS


KIND = "WIPO Madrid designation"
SOURCE = "WIPO Madrid Monitor"
SOURCE_URL = "https://www.wipo.int/en/web/madrid-system/monitor/download"
LABELS = {
    "GP18N": "Statement of grant of protection",
    "GPN": "Grant of protection",
    "GPON": "Grant subject to opposition",
    "ISN": "Examination complete, opposition or observations still possible",
    "RFNP": "Partial refusal of protection",
    "RFNT": "Total refusal of protection",
    "R18NP": "Partial grant following a provisional refusal",
    "R18NT": "Confirmation of total refusal",
    "R18NV": "Full grant following a provisional refusal",
    "INNP": "Partial invalidation",
    "INNT": "Total invalidation",
    "FDNP": "Further statement specifying protected goods and services",
    "FDNT": "Further statement refusing protection for all goods and services",
    "FDNV": "Further statement granting protection for all goods and services",
    "FINT": "Final statement refusing protection for all goods and services",
    "FINV": "Final statement granting protection for all goods and services",
    "FINCD": "Final decision confirming a disclaimer",
    "FINO": "Other final decision recorded",
}
# Individual office codes matched in the official export. Regional offices have separate designations.
OFFICES = frozenset("""
ae ag al am at au az ba bg bh bn br bt bw by bz ca ch cl cn co cu cv cy cz de dk dz ee eg es fi fr gb ge gr
hr hu id ie il in ir is it jm jp ke kg kh kp kr kz la li lt lv ma mc md me mg mk mn mu mw mx my mz na no nz
om ph pk pl pt qa ro rs ru rw se sg si sk sm st sy th tj tm tn tr tt ua us uz vn ws zw
""".split())
FILE_LIMIT = 1024 * 1024 * 1024
REGISTRATION = re.compile(r"[0-9]{1,9}[A-Z]?")
LOCAL_ERROR = "The selected Madrid export, registration or published office actions could not be verified."


def digest(*parts):
    return sha256("|".join(parts).encode("ascii")).hexdigest()


def publication_date(value):
    if not re.fullmatch(r"[0-9]{8}", value):
        raise ValueError(LOCAL_ERROR)
    return date(int(value[:4]), int(value[4:6]), int(value[6:])).isoformat()


def office_events(mark, reg, offices, edition):
    by_office = defaultdict(dict)
    invalid = set()
    for action in mark:
        office = action.get("INTOFF", "").lower()
        if office not in offices or action.tag not in LABELS:
            continue
        doc, pub, rec = (action.get(field, "") for field in ("DOCID", "PUBDATE", "REGRDAT"))
        if not doc or not pub or not rec:
            continue
        try:
            published = publication_date(pub)
            recorded = publication_date(rec)
            if published > edition or recorded > edition:
                continue
            if not re.fullmatch(r"[0-9]{1,18}", doc):
                raise ValueError(LOCAL_ERROR)
            row = {"code": action.tag, "published_on": published, "recorded_on": recorded,
                   "key": digest("madrid-event", office.upper(), reg, doc, action.tag)}
            if action.get("NOTDATE"):
                notified = publication_date(action.attrib["NOTDATE"])
                if notified <= edition:
                    row["notified_on"] = notified
            prior = by_office[office].setdefault(doc, row)
            if prior != row:
                invalid.add(office)
        except ValueError:
            invalid.add(office)
    return {office: sorted(rows.values(), key=lambda row: (row["published_on"], row["recorded_on"], row["key"]))
            for office, rows in by_office.items() if office not in invalid}


@contextmanager
def pinned_xml(path, expected):
    # Parse the same bytes whose digest was checked, even if a download replaces the original.
    with path.open("rb") as source, tempfile.TemporaryFile() as copy:
        fingerprint = sha256()
        size = 0
        while chunk := source.read(1024 * 1024):
            size += len(chunk)
            if size > FILE_LIMIT:
                raise ValueError(LOCAL_ERROR)
            fingerprint.update(chunk)
            copy.write(chunk)
        if fingerprint.hexdigest() != expected:
            raise ValueError("The Madrid export differs from the configured SHA-256.")
        copy.seek(0)
        if not is_zipfile(copy):
            copy.seek(0)
            yield copy
            return
        with ZipFile(copy) as archive:
            xml, = [item for item in archive.infolist() if item.filename.lower().endswith(".xml")]
            if xml.file_size > FILE_LIMIT or xml.flag_bits & 1:
                raise ValueError(LOCAL_ERROR)
            with archive.open(xml) as stream:
                yield stream


def read_export(path, expected, requested):
    try:
        from defusedxml.ElementTree import iterparse
        from defusedxml.common import DefusedXmlException
    except ImportError:
        raise ValueError("Install defusedxml in the Core environment to read a Madrid export.") from None
    results = {}
    seen = set()
    try:
        with pinned_xml(path, expected) as stream:
            tree = iterparse(stream, events=("start", "end"))
            _, root = next(tree)
            if root.tag != "ROMARIN":
                raise ValueError(LOCAL_ERROR)
            edition = publication_date(root.get("EXTRDATE", ""))
            depth = 1
            for phase, mark in tree:
                if phase == "start":
                    depth += 1
                    if depth == 2 and mark.tag != "MARKGR":
                        raise ValueError(LOCAL_ERROR)
                    continue
                if depth == 2:
                    reg = mark.get("INTREGN")
                    if reg in requested:
                        if reg in seen:
                            results.pop(reg, None)
                        else:
                            seen.add(reg)
                            results[reg] = office_events(mark, reg, requested[reg], edition)
                    root.remove(mark)
                depth -= 1
    except (OSError, EOFError, BadZipFile, DefusedXmlException, ParseError, StopIteration, NotImplementedError, RuntimeError):
        raise ValueError(LOCAL_ERROR) from None
    return edition, results


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Use unique keys in the Madrid configuration.")
    return result


class MadridDesignations:
    def __init__(self, path, plugins):
        path = path.resolve()
        checkout = Path(__file__).resolve().parents[1]
        if path.is_relative_to(checkout):
            raise ValueError("Keep the Madrid configuration outside Core.")
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
            if (not isinstance(data, dict) or set(data) != {"exports", "cases"}
                    or not isinstance(data["cases"], dict) or not data["cases"]
                    or not isinstance(data["exports"], dict)):
                raise ValueError(LOCAL_ERROR)
            self.cases = {}
            requested = defaultdict(lambda: defaultdict(set))
            for office, aliases in data["cases"].items():
                if (office not in REGIONS and (office not in OFFICES or office not in plugins)
                        or not isinstance(aliases, dict) or not aliases):
                    raise ValueError("Select a supported regional office or a loaded national office.")
                self.cases[office] = {}
                for alias, item in aliases.items():
                    if not LOCAL_REFERENCE.fullmatch(alias) or not isinstance(item, dict) or set(item) != {"export", "registration"}:
                        raise ValueError(LOCAL_ERROR)
                    name, reg = item["export"], item["registration"]
                    if not isinstance(name, str) or not isinstance(reg, str) or not REGISTRATION.fullmatch(reg) or alias == reg.lower():
                        raise ValueError(LOCAL_ERROR)
                    self.cases[office][alias] = (name, reg)
                    requested[name][reg].add(office)
            if set(requested) != set(data["exports"]):
                raise ValueError("Reference each named Madrid export in a configured case.")
            self.exports = {}
            for name, item in data["exports"].items():
                if not isinstance(item, dict) or set(item) != {"file", "sha256"} or not re.fullmatch("[0-9a-f]{64}", item["sha256"]):
                    raise ValueError(LOCAL_ERROR)
                source = (path.parent / item["file"]).resolve()
                if source.is_relative_to(checkout) or not source.is_file():
                    raise ValueError("Keep each original Madrid export in an existing file outside Core.")
                self.exports[name] = read_export(source, item["sha256"], requested[name])
        except (OSError, KeyError, TypeError, RecursionError):
            raise ValueError(LOCAL_ERROR) from None

    def aliases(self, office):
        return list(self.cases.get(office, {}))

    def archive_binding(self, office, alias):
        _, reg = self.cases[office][alias]
        return digest("madrid", office.upper(), reg)

    def status(self, office, alias, watch=False):
        name, reg = self.cases[office][alias]
        edition, marks = self.exports[name]
        rows = marks.get(reg, {}).get(office)
        if not rows:
            raise SubmissionStatusError(LOCAL_ERROR)
        if watch:
            return {"country": office, "environment": "prod", "source": "madrid", "extract_date": edition,
                    "binding": self.archive_binding(office, alias), "events": rows}
        actions = [{"status": LABELS[row["code"]], **{k: row[k] for k in ("recorded_on", "published_on", "notified_on") if k in row}}
                   for row in rows]
        latest = {item["status"] for item in actions if item["published_on"] == actions[-1]["published_on"]}
        state = "Latest tracked publication · " + next(iter(latest)) if len(latest) == 1 else "Multiple tracked actions on the latest publication date"
        return {"kind": KIND, "state": state, "actions": actions, "extract_date": edition, "source": SOURCE,
                "source_url": SOURCE_URL, "retrieval": "operator-saved", "environment": "prod", "events": []}
