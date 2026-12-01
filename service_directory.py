"""Read the bundled public operations matrix. No operator configuration is used."""
from functools import lru_cache
from datetime import date, datetime
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

from madrid_regions import REGIONS, regional_directory

CATALOG = Path(__file__).resolve().parent / "docs/countries"
OPERATION_EVIDENCE = CATALOG / "OPERATION_EVIDENCE.json"
SOURCE_BASE = "https://github.com/yellow444/govapi-core/blob/main/docs/countries/"
COUNTRY = re.compile(r"(.+) \(([A-Z]{3})\)")
LINK = re.compile(r"\[([^\]]+)\]\(([^\s()]+(?:\([^()]*\)[^\s()]*)*)\)")
OPERATIONS = ("submission", "status", "provider_event", "addressed_notice", "receipt", "local_observation")
EVIDENCE_KINDS = {"source_only", "local_fixture", "offline", "operator_saved", "public_read", "provider_test", "human_deferred"}


def table_rows(filename):
    for line in (CATALOG / filename).read_text(encoding="utf-8").splitlines():
        if line.startswith("| "):
            yield [cell.strip() for cell in line.strip("|").split("|")]


def source_links(*cells, base=SOURCE_BASE):
    links = {}
    for cell in cells:
        for label, target in LINK.findall(cell):
            url = urljoin(base, target)
            parts = urlsplit(url)
            if parts.scheme == "https" and parts.hostname and parts.username is None:
                links.setdefault(url, {"label": label, "url": url})
    return list(links.values())


def plain(text):
    return LINK.sub(r"\1", text).replace("`", "").replace("**", "")


def evidence_text(text):
    # Standalone citations are already displayed as links beside the evidence.
    citations = re.search(r"(?<=[.!?])\s+(?=\[)", text)
    if citations and not LINK.sub("", text[citations.end():]).strip(" ·"):
        text = text[:citations.start()]
    return plain(text)


def bind_deferred_check_operations(deferred_check, operation_keys):
    """Associate an existing queue check with explicitly selected operations."""
    if not operation_keys:
        return deferred_check
    return {**deferred_check, "operations": list(operation_keys)}


def load_operation_evidence(path=OPERATION_EVIDENCE):
    """Load and validate the additive, explicitly mapped operation evidence."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or payload.get("schema_version") != 1 or not isinstance(payload.get("services"), list):
        raise ValueError("Unsupported operation-evidence schema")
    mapped = {}
    service_ids = set()
    for record in payload["services"]:
        if not isinstance(record, dict):
            raise ValueError("Operation-evidence service must be an object")
        code, name, service_id = record.get("jurisdiction"), record.get("service_name"), record.get("service_id")
        if not isinstance(code, str) or not re.fullmatch(r"[A-Z]{3}", code) or not isinstance(name, str) or not name:
            raise ValueError(f"Invalid operation-evidence mapping {(code, name)}")
        key = (code, name)
        if key in mapped:
            raise ValueError(f"Duplicate operation-evidence mapping {key}")
        if not isinstance(service_id, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", service_id) or service_id in service_ids:
            raise ValueError(f"Invalid or duplicate service_id for {key}")
        service_ids.add(service_id)
        deferred_check_operations = record.get("deferred_check_operations", [])
        if (not isinstance(deferred_check_operations, list)
                or any(not isinstance(operation, str) or operation not in OPERATIONS
                       for operation in deferred_check_operations)
                or len(deferred_check_operations) != len(set(deferred_check_operations))):
            raise ValueError(f"Invalid deferred-check operation keys for {key}")
        operations = record.get("operations")
        if not isinstance(operations, dict) or set(operations) != set(OPERATIONS):
            raise ValueError(f"Operation list must explicitly cover {OPERATIONS} for {key}")
        for operation, items in operations.items():
            if not isinstance(items, list):
                raise ValueError(f"Evidence for {operation} must be a list for {key}")
            for item in items:
                if not isinstance(item, dict) or set(item) != {"operation", "kind", "environment", "ref", "observed_at", "independent_ref"}:
                    raise ValueError(f"Invalid evidence item for {key} / {operation}")
                if item["operation"] != operation:
                    raise ValueError(f"Evidence operation does not match its list for {key} / {operation}")
                if not isinstance(item["kind"], str) or item["kind"] not in EVIDENCE_KINDS or not isinstance(item["environment"], str) or not item["environment"]:
                    raise ValueError(f"Invalid evidence kind or environment for {key} / {operation}")
                if not isinstance(item["ref"], str) or not item["ref"]:
                    raise ValueError(f"Evidence reference is required for {key} / {operation}")
                independent_ref = item["independent_ref"]
                if independent_ref is not None and (not isinstance(independent_ref, str) or not independent_ref):
                    raise ValueError(f"independent_ref must be a non-empty reference or null for {key} / {operation}")
                for reference in (item["ref"], item["independent_ref"]):
                    if reference is None or reference.startswith(("https://", "http://")):
                        continue
                    target = Path(__file__).resolve().parent / reference.split("#", 1)[0]
                    if not target.is_file():
                        raise ValueError(f"Evidence reference does not exist for {key} / {operation}: {reference}")
                observed_at = item["observed_at"]
                if observed_at is not None:
                    if not isinstance(observed_at, str):
                        raise ValueError(f"observed_at must be an ISO date/time or null for {key} / {operation}")
                    try:
                        date.fromisoformat(observed_at) if len(observed_at) == 10 else datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
                    except ValueError as exc:
                        raise ValueError(f"Invalid observed_at for {key} / {operation}") from exc
                if operation in {"addressed_notice", "receipt"} and item["kind"] in {"local_fixture", "offline"}:
                    raise ValueError(f"Local processing evidence cannot establish {operation} for {key}")
        mapped[key] = {"service_id": service_id, "operations": operations}
        if deferred_check_operations:
            mapped[key]["deferred_check_operations"] = deferred_check_operations
    current_services = set()
    for row in table_rows("OPERATIONS.md"):
        match = COUNTRY.fullmatch(row[0])
        if match:
            current_services.add((match[2], row[1]))
    orphaned = set(mapped) - current_services
    if orphaned:
        raise ValueError(f"Operation-evidence mapping has no current operations row: {sorted(orphaned)}")
    return mapped


@lru_cache(maxsize=1)
def service_directory():
    countries = {}
    checks = {}
    operation_evidence = load_operation_evidence()
    used_evidence_keys = set()
    queue_base = urljoin(SOURCE_BASE, "../project/HUMAN_TEST_QUEUE.md")
    for row in table_rows("../project/HUMAN_TEST_QUEUE.md"):
        match = COUNTRY.fullmatch(row[0])
        if match:
            _, guide, role, task = row
            service, separator, _ = guide.partition(" · [")
            key = match[2], service
            if not separator or key in checks:
                raise ValueError(f"Missing source or duplicate operator check for {key}")
            checks[key] = (role, task, source_links(guide, role, task, base=queue_base))
    for cells in table_rows("OPERATIONS.md"):
        match = COUNTRY.fullmatch(cells[0])
        if not match:
            continue
        country, code = match.groups()
        _, name, submission, status, notification, access, references = cells
        entry = countries.setdefault(code, {"code": code, "country": country, "services": [], "alternatives": []})
        role, task, check_sources = checks.pop((code, name))
        sources = source_links(references)
        service_urls = {link["url"] for link in sources}
        service = {
            "name": name, "submission": plain(submission), "status": plain(status),
            "notification": plain(notification), "access": plain(access), "sources": sources,
            "deferred_check": {
                "role_and_access": plain(role),
                "instructions": evidence_text(task),
                "additional_sources": [link for link in check_sources if link["url"] not in service_urls],
            },
        }
        evidence_key = (code, name)
        if evidence_key in operation_evidence:
            mapped_evidence = operation_evidence[evidence_key]
            service.update({
                "service_id": mapped_evidence["service_id"],
                "operations": mapped_evidence["operations"],
            })
            service["deferred_check"] = bind_deferred_check_operations(
                service["deferred_check"], mapped_evidence.get("deferred_check_operations", [])
            )
            used_evidence_keys.add(evidence_key)
        entry["services"].append(service)
    if checks:
        raise ValueError("The operator queue contains services missing from the operations matrix")
    orphaned = set(operation_evidence) - used_evidence_keys
    if orphaned:
        raise ValueError(f"Operation-evidence mapping has no current operations row: {sorted(orphaned)}")
    for row in table_rows("FREE_ACCESS.md"):
        if row[0] in countries:
            code, reference, route, software, access = row
            countries[code]["alternatives"].append({
                "route": plain(route), "availability": evidence_text(software), "access": evidence_text(access),
                "sources": source_links(reference, route, software, access),
            })
    by_name = {entry["country"]: code for code, entry in countries.items()}
    by_name.update({"Czechia": "CZE", "United Kingdom": "GBR", "Russia": "RUS", "Moldova": "MDA",
                    "Bolivia": "BOL", "United States": "USA", "Tanzania": "TZA"})
    for row in table_rows("PUBLIC_CLIENTS.md"):
        name, separator, route = plain(row[0]).partition(" · ")
        if separator:
            code = by_name[name]
            countries[code]["alternatives"].append({
                "route": route, "availability": evidence_text(row[1]), "access": evidence_text(row[2]), "sources": source_links(*row),
            })
    for office, region in REGIONS.items():
        for code in region["members"]:
            countries[code].setdefault("regional_service_ids", []).append("madrid-" + office)
    return countries


def country_list(directory):
    return {**regional_directory(), "countries": [
        {"code": item["code"], "country": item["country"], "service_count": len(item["services"])}
        for item in sorted(directory.values(), key=lambda item: item["country"])
    ]}
