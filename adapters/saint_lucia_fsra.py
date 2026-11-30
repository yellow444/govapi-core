"""Read the judicial-management annotation in Saint Lucia's July 2025 insurer register."""

import base64
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
import re
from shutil import which
import subprocess
from urllib.request import Request, urlopen

from adapters.submission_status import SubmissionStatusError
from public_case_watch import LC_CLASSES, LC_EDITION, LC_MANAGED, LC_SOURCE, LC_URL


LIMIT = 1024 * 1024
FAIL = "No matching insurer, business class and judicial-management annotation in the selected FSRA row."
ARTICLE = "Below is a list of ALL registered Insurance Companies as at July 31, 2025."
HOST = "https://fsrastlucia.org"
IMAGE_PATH = "/images/Registered_Insurers_as_at_July_31_2025_"
# Column and row boundaries from the three original raster tables. Accept only these exact sheets.
SHEETS = (
    (1, "109701cc96a86f6ff624eeff5b89648d063c31f5eff7dc5a786f259dbb96c65e",
     (1, 44, 197, 302, 435), (37, 127, 216, 288, 378, 454, 544, 616, 723, 795, 867)),
    (11, "40cd403fed1cb6abdd9144e7f8ec12339d0f6690973330bc29e392da1af31874",
     (1, 47, 230, 340, 498), (44, 192, 299, 384, 490, 596, 703, 809, 915, 1021)),
    (20, "32b6dcbe8f373cca29e4bfe59ab469e012432402df534b5bea50dddc90ec0ee1",
     (1, 47, 230, 340, 498), (2, 129, 214, 300, 385, 493, 620)),
)


def selector(reference):
    parts = reference.split("|")
    if len(parts) != 3:
        raise ValueError("Select the printed row number, exact insurer name and business class.")
    row, name, business = parts
    if (not re.fullmatch(r"[1-9]|1[0-9]|2[0-5]", row) or not 1 <= len(name) <= 240
            or not name.isprintable() or " ".join(name.split()) != name or business not in LC_CLASSES):
        raise ValueError("Choose one complete row in the July 2025 FSRA insurer register.")
    return int(row), name, business


def binding(reference):
    selector(reference)
    return sha256(f"lc|{LC_EDITION}|{reference}".encode()).hexdigest()


def fetch(url, media):
    try:
        with urlopen(Request(url, headers={"Accept": media, "User-Agent": "GovAPI public register reader"}), timeout=9) as response:
            if response.status != 200 or response.url != url or response.headers.get_content_type() != media:
                raise SubmissionStatusError("Expected the FSRA register at its official address.")
            raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise SubmissionStatusError("The FSRA register exceeded the read limit.")
        return raw
    except (OSError, HTTPException):
        raise SubmissionStatusError("The FSRA insurer register could not be retrieved.") from None


def image_sources(article_html):
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        raise SubmissionStatusError("Install beautifulsoup4 in the Core environment.") from None
    soup = BeautifulSoup(article_html, "html.parser")
    articles = soup.select("article.item-page")
    if len(articles) != 1:
        raise SubmissionStatusError("Expected one FSRA register article.")
    article = articles[0]
    titles = [h.get_text(" ", strip=True) for h in article.select("h2")]
    body = article.select('[itemprop="articleBody"]')
    if titles != ["Insurance Companies - Regulated Entities"] or len(body) != 1:
        raise SubmissionStatusError("Expected the FSRA insurance companies register.")
    paragraphs = body[0].find_all("p")
    if sum(" ".join(p.stripped_strings) == ARTICLE for p in paragraphs) != 1:
        raise SubmissionStatusError("Expected the FSRA register as at July 31, 2025.")
    pictures = [img.get("src", "") for p in paragraphs if not p.get_text(strip=True) for img in p.find_all("img")]
    if (len(pictures) != 3 or not pictures[0].startswith("data:image/png;base64,")
            or pictures[1:] != [IMAGE_PATH + "21.png", IMAGE_PATH + "31.png"]):
        raise SubmissionStatusError("The July 2025 FSRA register sheets have changed.")
    return pictures


def read_cell(image, bounds, executable):
    from PIL import Image, ImageOps

    crop = image.crop(bounds)
    crop = crop.resize((crop.width * 3, crop.height * 3), Image.Resampling.LANCZOS)
    buf = BytesIO()
    ImageOps.expand(crop, border=20, fill=255).save(buf, format="PNG")
    try:
        result = subprocess.run([executable, "stdin", "stdout", "-l", "eng", "--psm", "6"],
                                input=buf.getvalue(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=5, check=True)
        return " ".join(result.stdout.decode("utf-8").split())
    except (OSError, subprocess.SubprocessError, UnicodeError):
        raise SubmissionStatusError("Tesseract could not read the selected register cell.") from None


def match_cells(cells, row, name, business):
    number, insurer, published_class, representative = cells
    # The first sheet's comma after "Long-term" can appear as a full stop in text recognition.
    if published_class == "Long-term. Industrial Life & Personal Accident":
        published_class = LC_CLASSES["life-industrial-accident"]
    if (number != str(row) or insurer != name or published_class != LC_CLASSES[business]
            or not re.match(r"^Under Judicial Management\s+[-–—]\s+\S", representative)):
        raise SubmissionStatusError(FAIL)


class FsraManagedInsurer:
    def status(self, reference):
        row, name, business = selector(reference)
        executable = which("tesseract")
        if not executable:
            raise SubmissionStatusError("Install Tesseract with English language data and add it to PATH.")
        try:
            from PIL import Image
        except ImportError:
            raise SubmissionStatusError("Install Pillow in the Core environment.") from None
        index = next(i for i in reversed(range(len(SHEETS))) if row >= SHEETS[i][0])
        first, digest, columns, rows = SHEETS[index]
        pictures = image_sources(fetch(LC_URL, "text/html"))
        try:
            if index == 0:
                raw = base64.b64decode(pictures[0].partition(",")[2], validate=True)
            else:
                raw = fetch(HOST + pictures[index], "image/png")
        except ValueError:
            raise SubmissionStatusError("The embedded FSRA sheet could not be read.") from None
        if sha256(raw).hexdigest() != digest:
            raise SubmissionStatusError("The selected original FSRA sheet differs from the verified edition.")
        with Image.open(BytesIO(raw)) as original:
            base = Image.new("RGBA", original.size, "white")
            base.alpha_composite(original.convert("RGBA"))
            image = base.convert("L")
        y1, y2 = rows[row-first:row-first+2]
        cells = [read_cell(image, (left+2, y1+2, right-1, y2-1), executable)
                 for left, right in zip(columns, columns[1:])]
        match_cells(cells, row, name, business)
        return {"state": LC_MANAGED, "business_class": business, "class_of_business": LC_CLASSES[business],
                "register_as_of": LC_EDITION, "source": LC_SOURCE, "source_url": LC_URL,
                "retrieval": "published-edition", "events": []}
