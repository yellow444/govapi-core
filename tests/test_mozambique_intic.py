from copy import deepcopy
from importlib.util import find_spec
from unittest import TestCase, skipUnless
from unittest.mock import patch

from adapters.mozambique_intic import (
    CATEGORY, COLUMNS, HEADING, INDEX_URL, LINK_TEXT, SERVICE, SOURCE, STATE,
    CloudRegister, document_path, edition_for, entity_name, verify_table,
)
from adapters.submission_status import SubmissionStatusError


NAME = "Example Cloud, LDA"
PATH = "/wp-content/uploads/2024/03/Lista-de-Provedores-de-Servicos-de-Computacao-Nuvem-Licenciados.pdf"
FOOTER = "Maputo, Fevereiro de 2024\nPublic contact"
ROWS = [COLUMNS, ["1", "Example Regional Cloud, LDA", SERVICE, "Other category"],
        ["2", "Example Cloud,\nLDA", SERVICE, CATEGORY]]


def catalogue(*links):
    return '<div class="event-body">' + "".join(f'<a href="{url}">{LINK_TEXT}</a>' for url in links) + '</div>'


class MozambiqueCloudTests(TestCase):
    def test_exact_row_and_printed_month(self):
        self.assertEqual(entity_name("cloud|" + NAME), NAME)
        self.assertEqual(verify_table(HEADING, FOOTER, ROWS, NAME),
                         ("2024-02", [{"category": CATEGORY, "location": None}]))
        for ref in ("other|" + NAME, "cloud|", "cloud|A|B", "cloud|Name\nSuffix"):
            with self.subTest(reference=ref), self.assertRaises(ValueError):
                entity_name(ref)

    def test_category_service_and_identity_belong_to_one_unambiguous_row(self):
        for mutation in ("wrong-entity", "prefix", "duplicate-entity", "other-service", "broken-number", "shifted-cell"):
            with self.subTest(change=mutation):
                rows = deepcopy(ROWS)
                name = NAME
                if mutation == "wrong-entity":
                    name = "Unlisted Cloud, LDA"
                elif mutation == "prefix":
                    name = NAME.split(",")[0]
                elif mutation == "duplicate-entity":
                    rows[1][1] = NAME
                elif mutation == "other-service":
                    rows[2][2] = "Other service"
                elif mutation == "broken-number":
                    rows[2][0] = "3"
                else:
                    rows[2].pop()
                with self.assertRaises(SubmissionStatusError):
                    verify_table(HEADING, FOOTER, rows, name)

    def test_different_list_or_undated_edition(self):
        for heading, footer, rows in [(HEADING.replace("Nuvem", "Dados"), FOOTER, ROWS),
                                      (HEADING, "October 2024", ROWS), (HEADING, "Maputo, Octember de 2024", ROWS),
                                      (HEADING, FOOTER, [COLUMNS[::-1], *ROWS[1:]])]:
            with self.subTest(heading=heading, footer=footer), self.assertRaises(SubmissionStatusError):
                verify_table(heading, footer, rows, NAME)

    def test_all_locations_and_categories(self):
        rows = [COLUMNS + ["Localização"], ["1", NAME, SERVICE, CATEGORY, "Maputo"],
                ["2", NAME, SERVICE, "Other category", "Beira"]]
        self.assertEqual(verify_table(HEADING, FOOTER, rows, NAME),
                         ("2024-02", [{"category": "Other category", "location": "Beira"},
                                      {"category": CATEGORY, "location": "Maputo"}]))
        rows[2][-1] = "Maputo"
        with self.assertRaises(SubmissionStatusError):
            verify_table(HEADING, FOOTER, rows, NAME)
        path = PATH.replace(".pdf", "_Dezembro.pdf")
        self.assertEqual(document_path(catalogue(path)), path)

    def test_only_the_single_named_same_origin_document_is_followed(self):
        self.assertEqual(document_path(catalogue(PATH)), PATH)
        for page in [catalogue("https://example.test" + PATH), catalogue(PATH+"?next=1"),
                     catalogue(PATH, PATH.replace("/03/", "/04/")), catalogue(PATH).replace("event-body", "footer"),
                     catalogue(PATH).replace(LINK_TEXT, "Data centre register"), catalogue(PATH.replace("/03/", "/13/"))]:
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                document_path(page)

    @skipUnless(find_spec("pdfplumber"), "Optional PDF reader")
    def test_unreadable_pdf_is_a_provider_error(self):
        with self.assertRaises(SubmissionStatusError):
            edition_for(b"not a PDF", NAME)

    def test_response_contains_only_the_printed_outcome_and_source(self):
        with patch("adapters.mozambique_intic.fetch", side_effect=[catalogue(PATH), b"local fixture"]) as fetch, \
             patch("adapters.mozambique_intic.edition_for",
                   return_value=("2024-02", [{"category": CATEGORY, "location": None}])) as read:
            result = CloudRegister().status("cloud|" + NAME)
        self.assertEqual(fetch.call_args_list[1].args[0], PATH)
        read.assert_called_once_with(b"local fixture", NAME)
        self.assertEqual(result, {"state": STATE, "licence_category": CATEGORY, "register_edition": "2024-02",
                                  "licence_rows": [{"category": CATEGORY, "location": None}],
                                  "source": SOURCE, "source_url": INDEX_URL.split("/registo-")[0] + PATH,
                                  "retrieval": "live", "events": []})
