"""Check the deferred human queue against the country index without network access."""

from collections import Counter
from pathlib import Path
import re
import sys


PROJECT = Path(__file__).resolve().parent
INDEX = PROJECT.parent / "countries" / "OPERATIONS.md"
QUEUE = PROJECT / "HUMAN_TEST_QUEUE.md"


def services(markdown, queue=False):
    result = Counter()
    for number, line in enumerate(markdown.splitlines(), 1):
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        country = re.search(r"\(([A-Z]{3})\)$", cells[0])
        if not country:
            continue
        if len(cells) != (4 if queue else 7):
            raise ValueError(f"Malformed service row on line {number}")
        service = cells[1]
        if queue:
            service, separator, _ = service.partition(" · [")
            if not separator or not cells[2] or not cells[3]:
                raise ValueError(f"Missing service source, role or task on queue line {number}")
        result[country[1], service] += 1
    return result


def main():
    body = QUEUE.read_text(encoding="utf-8")
    matrix = INDEX.read_text(encoding="utf-8")
    expected = services(matrix)
    actual = services(body, queue=True)
    problems = []
    for label, different in (("Missing", expected - actual), ("Extra", actual - expected)):
        problems.extend(f"{label} service: {code} / {name}" for code, name in different)
    count = len({code for code, _ in expected})
    total = expected.total()
    for (code, name), copies in expected.items():
        if copies > 1:
            problems.append(f"Duplicate service in the index: {code} / {name}")
    if f"This table covers {total} services across {count} jurisdictions." not in matrix:
        problems.append("Refresh the visible coverage count in the operations index.")
    if f"**{count} jurisdictions and {total} indexed service rows**" not in body:
        problems.append("Refresh the visible coverage count in the queue.")
    for target in set(re.findall(r"\]\(([^)\s]+)\)", body)):
        if target.startswith(("https://", "http://", "#")):
            continue
        if not (PROJECT / target.split("#", 1)[0]).is_file():
            problems.append(f"Missing local document: {target}")
    if problems:
        sys.exit("\n".join(sorted(problems)))
    print(f"{count} jurisdictions, {total} indexed service rows, all local guide paths present.")


if __name__ == "__main__":
    main()
