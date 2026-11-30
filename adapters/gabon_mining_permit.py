"""Read a selected mining permit grant or annulment in Gabon's official gazette."""

from contextlib import closing
from datetime import date, datetime
from http.client import HTTPException, HTTPSConnection
import re
import unicodedata

from adapters.submission_status import SubmissionStatusError


HOST = "journal-officiel.ga"
SOURCE = "Journal Officiel de la République Gabonaise"
GRANTED = "Published decree granted the mining permit"
ANNULLED = "Published order annulled the mining permit grant"
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
FRENCH_DATE = r"([0-9]{1,2}) ([a-zéû]+) ([0-9]{4})"
LIMIT = 1024 * 1024


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().replace("’", "'").split())


def selector(reference):
    parts = reference.split("|")
    if (len(parts) != 3 or not re.fullmatch(r"[1-9][0-9]{0,7}-[0-9]{3,8}(?:-[a-z]{2,12}){2,8}", parts[0])
            or not re.fullmatch(r"G[1-9][0-9]?-[1-9][0-9]{1,6}", parts[1])
            or not re.fullmatch(r"[\w][\w .&'’()-]{1,119}", parts[2])):
        raise ValueError("Select the Gazette article slug, exploitation permit number and beneficiary company.")
    return parts[0], parts[1].lower(), normalized(parts[2]).rstrip(".")


def one(values):
    if len(values) != 1:
        raise SubmissionStatusError("The Gazette decision is missing or ambiguous.")
    return values[0]


def match(pattern, value):
    found = re.fullmatch(pattern, value)
    if not found:
        raise SubmissionStatusError("The Gazette decision does not match the selected mining permit.")
    return found


def french_day(parts):
    try:
        day, month, year = parts
        return date(int(year), MONTHS.index(month) + 1, int(day))
    except ValueError:
        raise SubmissionStatusError("The Gazette date is invalid.") from None


def download(slug):
    try:
        with closing(HTTPSConnection(HOST, timeout=9)) as conn:
            conn.request("GET", f"/{slug}/", headers={"Accept": "text/html", "User-Agent": "GovAPI-Core/1"})
            with conn.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The Gazette did not return the selected article.")
                raw = response.read(LIMIT + 1)
                if len(raw) > LIMIT:
                    raise SubmissionStatusError("The Gazette article exceeded the read limit.")
                return raw.decode("utf-8-sig")
    except (HTTPException, OSError, UnicodeError):
        raise SubmissionStatusError("The official Gazette article could not be read.") from None


def decision(html, slug, permit, company):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    soup = BeautifulSoup(html, "html.parser")
    title = one(soup.select("section.rechercheAvance h3"))
    section = title.find_parent("section")
    issue = normalized(one(section.select("h2.titleSummary")).get_text(" ", strip=True))
    publication = french_day(match(r"journal officiel n°\s*[1-9][0-9]* du " + FRENCH_DATE, issue).groups())
    heading = normalized(title.get_text(" ", strip=True))
    act, order, numeric_day, subject = match(
        r"(décret|arrêté) n°\s*([0-9]+(?:/[a-z]+)+) du ([0-9]{2}/[0-9]{2}/[0-9]{4}) portant (.+)", heading
    ).groups()
    if slug.partition("-")[2] != order.replace("/", "-"):
        raise SubmissionStatusError("The Gazette page and signed order number differ.")
    lines = [normalized(p.get_text(" ", strip=True)) for p in title.parent.find_all("p", recursive=False)]
    signed = french_day(match(r"fait à libreville, le " + FRENCH_DATE,
                              one([p for p in lines if p.startswith("fait à libreville")])).groups())
    try:
        heading_day = datetime.strptime(numeric_day, "%d/%m/%Y").date()
    except ValueError:
        raise SubmissionStatusError("The order heading contains an invalid date.") from None
    if signed != heading_day or signed > publication:
        raise SubmissionStatusError("The signed date and Gazette dates disagree.")

    start = one([i for i, p in enumerate(lines) if re.match(r"^article 1\s*er\s*:", p)])
    end = one([i for i, p in enumerate(lines) if re.match(r"^article 2\s*:", p)])
    if end <= start:
        raise SubmissionStatusError("The operative articles are out of sequence.")
    scope = "grande" if act == "décret" else "petite"
    award = rf"attribution du permis d'exploitation minière à {scope} échelle"
    target = rf"{award} (?:n°\s*|numéro ){re.escape(permit)} dénommé « ([^»]+?) » au bénéfice de la société {re.escape(company)}\.?"
    result = {"source": SOURCE, "decision_date": signed.isoformat(), "publication_date": publication.isoformat(), "events": []}
    if act == "décret":
        name = match(target, subject).group(1)
        match(r"article 1\s*er\s*: le présent décret, [^:]+, porte " + award +
              r" valable pour [^,]+, au bénéfice de la société " + re.escape(company) + r"\.?", lines[start])
        one([p for p in lines[start + 1:end] if re.fullmatch(
            rf"ledit permis d'exploitation minière à grande échelle dénommé « {re.escape(name)} » porte le numéro {re.escape(permit)} et se situe à .+\.", p)])
        request = one([p for p in lines[:start] if p.startswith("vu la demande d'un permis d'exploitation ")])
        filed = french_day(match(r"vu la demande d'un permis d'exploitation .+ formulée en date du " + FRENCH_DATE +
                                 r" par la société " + re.escape(company) + r"\.?\s*;", request).groups())
        if filed > signed:
            raise SubmissionStatusError("The application date follows the signed decision.")
        return {**result, "state": GRANTED, "application_dated_on": filed.isoformat()}

    cancellation = r"annulation de l'arrêté n°\s*([0-9]+(?:/[a-z]+)+) du " + FRENCH_DATE + " portant " + target
    original_order, day, month, year, _ = match(cancellation, subject).groups()
    if original_order == order or french_day((day, month, year)) >= signed:
        raise SubmissionStatusError("The earlier grant and annulment are inconsistent.")
    match(r"article 1\s*er\s*: le présent arrêté, [^:]+, porte " + re.escape(subject.rstrip(".")) + r"\.?", lines[start])
    return {**result, "state": ANNULLED}


class GabonMiningPermit:
    def status(self, reference):
        slug, permit, company = selector(reference)
        return decision(download(slug), slug, permit, company)
