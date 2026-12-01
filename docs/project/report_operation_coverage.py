"""Report typed operation evidence from the local Core catalogue, without network access."""

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from service_directory import EVIDENCE_KINDS, OPERATIONS, load_operation_evidence, service_directory  # noqa: E402


KIND_ORDER = (
    "source_only",
    "local_fixture",
    "offline",
    "operator_saved",
    "public_read",
    "provider_test",
    "human_deferred",
)
KNOWN_HUMAN_STEPS = {
    "MWI": "MRA EIS electronic invoices",
}


def _record_key(item):
    """Return a stable identity so a repeated sidecar item does not increase totals."""
    return json.dumps(item, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def summarize(directory, operation_evidence):
    """Count unique services and service-operation pairs with explicitly typed evidence."""
    services = [
        (code, service)
        for code, country in directory.items()
        for service in country["services"]
    ]
    summary = {
        "service_count": len(services),
        "jurisdiction_count": len(directory),
        "services_with_evidence": set(),
        "operations": {},
    }
    for operation in OPERATIONS:
        by_kind_services = {kind: set() for kind in KIND_ORDER}
        by_kind_records = {kind: set() for kind in KIND_ORDER}
        evidence_pairs = set()
        for code, service in services:
            key = (code, service["name"])
            mapped = operation_evidence.get(key, {})
            items = mapped.get("operations", {}).get(operation, [])
            unique_items = {_record_key(item): item for item in items}
            if not unique_items:
                continue
            evidence_pairs.add(key)
            summary["services_with_evidence"].add(key)
            for record_id, item in unique_items.items():
                kind = item["kind"]
                if kind not in EVIDENCE_KINDS:
                    raise ValueError(f"Unknown evidence kind: {kind}")
                by_kind_services[kind].add(key)
                by_kind_records[kind].add(record_id)
        summary["operations"][operation] = {
            "evidence_pairs": evidence_pairs,
            "unclassified_pairs": len(services) - len(evidence_pairs),
            "kind_services": by_kind_services,
            "kind_records": by_kind_records,
        }
    return summary


def render(directory, operation_evidence):
    summary = summarize(directory, operation_evidence)
    columns = ["Operation", "Services with evidence", "Unique evidence records", "Unclassified service-operation pairs"]
    columns.extend(f"{kind} services / records" for kind in KIND_ORDER)
    lines = [
        "# Operation evidence coverage",
        "",
        f"Catalogue: **{summary['service_count']} services** across **{summary['jurisdiction_count']} jurisdictions**.",
        f"Services with at least one explicit evidence item: **{len(summary['services_with_evidence'])}**.",
        "Counts are from `OPERATION_EVIDENCE.json`; service counts are distinct, exact duplicate evidence items are collapsed, and kinds can overlap.",
        "An empty or omitted mapping is **unclassified**, not evidence of absence. Directory capability text and guide prose do not add typed evidence.",
        "",
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for operation in OPERATIONS:
        data = summary["operations"][operation]
        record_total = sum(len(records) for records in data["kind_records"].values())
        cells = [
            operation,
            str(len(data["evidence_pairs"])),
            str(record_total),
            str(data["unclassified_pairs"]),
        ]
        cells.extend(
            f"{len(data['kind_services'][kind])} / {len(data['kind_records'][kind])}"
            for kind in KIND_ORDER
        )
        lines.append("| " + " | ".join(cells) + " |")

    lines.extend(["", "## Known human-deferred steps", ""])
    for code, service_name in KNOWN_HUMAN_STEPS.items():
        country = directory.get(code)
        if not country:
            continue
        for service in country["services"]:
            if service["name"] != service_name:
                continue
            deferred = service["deferred_check"]
            role = deferred["role_and_access"].replace("—", "-").replace("–", "-").replace(" · ", ": ")
            instruction = deferred["instructions"].replace("—", "-").replace("–", "-")
            lines.append(f"- **{country['country']} - {service_name}.** {role}: {instruction}")
    lines.extend([
        "",
        "These operator checks come from the existing human test queue; the report does not imply they have been completed.",
    ])
    return "\n".join(lines) + "\n"


def main():
    print(render(service_directory(), load_operation_evidence()), end="")


if __name__ == "__main__":
    main()
