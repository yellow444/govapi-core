"""Report typed operation evidence from the local Core catalogue, without network access."""

import argparse
import json
from pathlib import Path
import re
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
GENERIC_QUEUE_TEXT = {
    "unknown", "unknown unconfirmed", "unconfirmed", "tbd", "tbc",
    "to be determined", "not known", "not applicable", "na", "n a", "none",
}
CATALOG_GAP_FIELDS = ("submission", "status", "notification")
CATALOG_FIELD_LABELS = {
    "submission": "submission",
    "status": "status",
    "notification": "notification or receipt",
}


def documentation_gap_rows(directory):
    """List only exact legacy catalog markers for unknown or out-of-scope fields."""
    rows = []
    for code, country in directory.items():
        for service in country["services"]:
            for field in CATALOG_GAP_FIELDS:
                value = service.get(field, "")
                marker = " ".join(value.split()) if isinstance(value, str) else ""
                if marker in {"", "?"}:
                    state = "unconfirmed"
                elif marker == "—":
                    state = "different_purpose"
                else:
                    continue
                deferred = service.get("deferred_check", {})
                rows.append({
                    "code": code,
                    "country": country["country"],
                    "service": service["name"],
                    "field": field,
                    "state": state,
                    "role": deferred.get("role_and_access", ""),
                    "task": deferred.get("instructions", ""),
                    "sources": service.get("sources", []),
                })
    return sorted(rows, key=lambda row: (row["code"], row["service"], row["field"]))


def _record_key(item):
    """Return stable evidence-item identity within one service."""
    return json.dumps(item, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _has_specific_text(value):
    if not isinstance(value, str) or not value.strip():
        return False
    normalized = re.sub(r"[.,;:!?\-/]+", " ", value.casefold()).strip()
    normalized = " ".join(normalized.split())
    return normalized not in GENERIC_QUEUE_TEXT


def human_queue_rows(directory):
    """Return sorted queue entries with both role and task text recorded."""
    rows = []
    for code, country in directory.items():
        for service in country["services"]:
            deferred = service.get("deferred_check", {})
            role = deferred.get("role_and_access", "")
            task = deferred.get("instructions", "")
            if not (_has_specific_text(role) and _has_specific_text(task)):
                continue
            rows.append({
                "code": code,
                "country": country["country"],
                "service": service["name"],
                "role": role.strip(),
                "task": task.strip(),
            })
    return sorted(rows, key=lambda row: (row["code"], row["service"]))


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
            service_id = mapped.get("service_id", service["name"])
            for record_id, item in unique_items.items():
                kind = item["kind"]
                if kind not in EVIDENCE_KINDS:
                    raise ValueError(f"Unknown evidence kind: {kind}")
                by_kind_services[kind].add(key)
                by_kind_records[kind].add(((code, service_id), record_id))
        summary["operations"][operation] = {
            "evidence_pairs": evidence_pairs,
            "unclassified_pairs": len(services) - len(evidence_pairs),
            "kind_services": by_kind_services,
            "kind_records": by_kind_records,
        }
    return summary


def render(directory, operation_evidence, show_queue=False, show_gaps=False):
    summary = summarize(directory, operation_evidence)
    queue_rows = human_queue_rows(directory)
    gap_rows = documentation_gap_rows(directory)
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

    lines.extend([
        "",
        f"Human queue rows with role and non-generic task text recorded: **{len(queue_rows)} / {summary['service_count']}**.",
        "Blank or generic placeholder fields are excluded. Use `--show-queue` to print the complete sorted role/task rows; this report does not imply completion.",
        "",
        "Legacy catalog gap markers (exact values; documentation labels, not observed evidence):",
        "",
        "| Catalog field | Unconfirmed (`?` or blank) | Different purpose (`—`) |",
        "| --- | ---: | ---: |",
    ])
    for field in CATALOG_GAP_FIELDS:
        lines.append(
            f"| {CATALOG_FIELD_LABELS[field]} | "
            f"{sum(row['field'] == field and row['state'] == 'unconfirmed' for row in gap_rows)} | "
            f"{sum(row['field'] == field and row['state'] == 'different_purpose' for row in gap_rows)} |"
        )
    lines.append("The catalog's notification or receipt column does not establish addressed notice, delivery or recipient opening. Use `--show-gaps` for exact marked rows and their recorded operator step.")
    if show_queue:
        lines.extend(["", "## Human queue details", ""])
        for row in queue_rows:
            role = row["role"].replace("—", "-").replace("–", "-").replace(" · ", ": ")
            task = row["task"].replace("—", "-").replace("–", "-")
            lines.append(f"- **{row['country']} ({row['code']}) - {row['service']}.** {role}: {task}")
    if show_gaps:
        lines.extend(["", "## Legacy catalog gap markers", ""])
        lines.append("The notification or receipt group retains the legacy column's mixed meaning; none of these markers proves a recipient notice or delivery.")
        for field in CATALOG_GAP_FIELDS:
            field_rows = [row for row in gap_rows if row["field"] == field]
            lines.extend(["", f"### {CATALOG_FIELD_LABELS[field]}", ""])
            if not field_rows:
                lines.append("No exact gap marker is recorded.")
                continue
            for row in field_rows:
                label = "unconfirmed" if row["state"] == "unconfirmed" else "different purpose"
                recorded_step = row["task"].strip() or "No operator task is recorded."
                role = row["role"].strip()
                if role:
                    recorded_step = f"{role}: {recorded_step}"
                source_links = " ".join(f"[{source['label']}]({source['url']})" for source in row["sources"])
                source_suffix = f" {source_links}" if source_links else ""
                lines.append(
                    f"- **{row['country']} ({row['code']}) - {row['service']}: {label}.** "
                    f"{recorded_step}{source_suffix}"
                )
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Report typed operation evidence from the local Core catalogue.")
    parser.add_argument("--show-queue", action="store_true", help="print all complete, non-generic human-queue role/task rows")
    parser.add_argument("--show-gaps", action="store_true", help="list exact legacy catalog ?/blank and em-dash markers with the recorded operator step")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(render(service_directory(), load_operation_evidence(), show_queue=args.show_queue, show_gaps=args.show_gaps), end="")


if __name__ == "__main__":
    main()
