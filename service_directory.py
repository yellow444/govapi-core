"""Read the bundled public operations matrix. No operator configuration is used."""
from functools import lru_cache
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

from madrid_regions import REGIONS, regional_directory

CATALOG = Path(__file__).resolve().parent / "docs/countries"
SOURCE_BASE = "https://github.com/yellow444/govapi-core/blob/main/docs/countries/"
COUNTRY = re.compile(r"(.+) \(([A-Z]{3})\)")
LINK = re.compile(r"\[([^\]]+)\]\(([^\s()]+(?:\([^()]*\)[^\s()]*)*)\)")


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


@lru_cache(maxsize=1)
def service_directory():
    countries = {}
    checks = {}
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
        entry["services"].append({
            "name": name, "submission": plain(submission), "status": plain(status),
            "notification": plain(notification), "access": plain(access), "sources": sources,
            "deferred_check": {
                "role_and_access": plain(role),
                "instructions": evidence_text(task),
                "additional_sources": [link for link in check_sources if link["url"] not in service_urls],
            },
        })
    if checks:
        raise ValueError("The operator queue contains services missing from the operations matrix")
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
