"""Read a single published imported-product authorization from the FDD public dashboard."""

from contextlib import closing
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import re
from urllib.parse import urlencode

from adapters.submission_status import SubmissionStatusError
from public_case_watch import LAOREG_LISTED, LAOREG_SOURCE, laoreg_dates


HOST = "laoreg.online"
PATH = "/dash/index.php"
LIMIT = 512 * 1024
KEYS = ("Registration Number", "Product Name", "Owner name")
DAYS = ("Autorization date", "Expiry date")  # The public detail page spells the first field this way.


def selector(reference):
    parts = reference.split("|")
    if (len(parts) != 3 or not re.fullmatch(r"[0-9]{2}-IM-[0-9]{4,7}-[0-9]{2}", parts[0])
            or any(not text or len(text) > 350 or not text.isprintable() or " ".join(text.split()) != text
                   for text in parts[1:])):
        raise ValueError("Select one imported registration number, product name and licence owner.")
    return parts


def registration_binding(reference):
    selector(reference)
    return sha256(f"la|{reference}".encode()).hexdigest()


def fetch(number):
    # These are the public dashboard's View button fields. It uses POST to display an existing record.
    body = urlencode({"numsol": number, "opcion": "product_information", "edita": "editar",
                      "nomprod": "", "regno": "", "forma": "", "owner": "", "manuf": "", "country": ""})
    try:
        with closing(HTTPSConnection(HOST, timeout=12)) as conn:
            conn.request("POST", PATH, body=body,
                         headers={"Content-Type": "application/x-www-form-urlencoded",
                                  "Accept": "text/html", "User-Agent": "GovAPI/1.0"})
            with conn.getresponse() as response:
                if response.status != 200 or response.headers.get_content_type() != "text/html":
                    raise SubmissionStatusError("The public LAOREG dashboard did not return a product card.")
                raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("LAOREG returned an oversized public record.")
        return raw.decode("utf-8-sig")
    except (OSError, HTTPException, UnicodeError):
        raise SubmissionStatusError("Could not read the LAOREG public product information page.") from None


def read_card(page, selected):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    soup = BeautifulSoup(page, "html.parser")
    try:
        form, = soup.select("form#form_standar")
        headings = [n.get_text(" ", strip=True) for n in form.select("td.form_standar_cap2")]
        if soup.title is None or soup.title.get_text(strip=True) != "LAOREG APPLICANTS" or headings.count("PRODUCT INFORMATION") != 1:
            raise ValueError
        fields = {}
        for label in form.select("td.form_standar_cap"):
            key = label.get_text(" ", strip=True)
            if key not in (*KEYS, *DAYS):
                continue
            cells = label.parent.find_all("td", recursive=False)
            if key in fields or len(cells) != 2 or cells[0] is not label:
                raise ValueError
            control, = cells[1].find_all(["input", "textarea"], recursive=False)
            value = control.get("value") if control.name == "input" else control.get_text()
            if not value:
                raise ValueError
            fields[key] = " ".join(value.split())
        if [fields[key] for key in KEYS] != list(selected):
            raise ValueError
        dates = laoreg_dates(f"{fields[DAYS[0]]}.{fields[DAYS[1]]}")
    except (KeyError, ValueError):
        raise SubmissionStatusError("No unique matching LAOREG authorization with both printed dates.") from None
    return {"state": LAOREG_LISTED, "source": LAOREG_SOURCE, **dates, "events": []}


class LaoRegisteredProduct:
    def status(self, reference):
        fields = selector(reference)
        return read_card(fetch(fields[0]), fields)
