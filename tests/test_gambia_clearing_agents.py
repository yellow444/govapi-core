from unittest import TestCase
from unittest.mock import patch

from adapters import gambia_clearing_agents as gm
from adapters.submission_status import SubmissionStatusError


COLUMNS = ("acode", "aname", "aaddress", "atelephone", "amobile1", "amobile2", "aemail")
CODE = "0000000001"
NAME = "Example Carrier Ltd"


def cells(tag, values):
    return "".join(f'<{tag} class="{column}">{value}</{tag}>' for column, value in zip(COLUMNS, values))


def row(code, name):
    return "<tr>" + cells("td", (code, name, "Private address", "", "", "", "fixture@example.invalid")) + "</tr>"


def page(rows):
    headings = cells("th", ("Code", "Name", "Address", "", "", "", ""))
    return (f'<table id="tab-licensed-agents"><thead><tr><th class="heading">Find Clearing Agents</th>'
            f'</tr><tr>{headings}</tr></thead><tbody>{rows}</tbody></table>')


class DirectoryTests(TestCase):
    def test_exact_row_returns_only_public_status(self):
        body = page(row("0000000002", NAME) + row(CODE, NAME))
        with patch.object(gm, "directory_page", return_value=body):
            self.assertEqual(gm.GambiaClearingAgent().status(f"{CODE}|{NAME}"), {
                "state": gm.GM_LISTED, "source": gm.GM_SOURCE, "source_url": gm.GM_URL,
                "retrieval": "live", "events": [],
            })

    def test_ambiguous_partial_and_moved_fields_fail(self):
        entry = row(CODE, NAME)
        examples = (page(entry + entry), page(row(CODE, NAME + " Plc")), page(entry).replace("Code<", "Status<"),
                    page(row(CODE, "Other Ltd") + row("0000000002", NAME)), page(entry) * 2,
                    page(entry).replace('class="aname">Example', 'class="aaddress">Example'))
        for body in examples:
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                gm.listed(body, CODE, NAME)

    def test_selection_rejects_missing_or_ambiguous_components(self):
        for ref in (f"{CODE}|", f"{CODE}| {NAME}", f"1|{NAME}", f"{CODE}|{NAME}|other"):
            with self.subTest(), self.assertRaises(ValueError):
                gm.selection(ref)
        self.assertNotEqual(gm.binding(f"{CODE}|{NAME}"), gm.binding(f"{CODE}|{NAME.upper()}"))

    def test_only_the_fixed_public_table_is_requested_even_after_a_dropped_connection(self):
        with patch.object(gm.http.client, "HTTPSConnection") as connector:
            conn = connector.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.headers.get_content_type.return_value = "text/html"
            body = page(row(CODE, NAME))
            response.read.side_effect = [ConnectionResetError(), body.encode()]
            self.assertEqual(gm.directory_page(), body)
            for args, kwargs in conn.request.call_args_list:
                self.assertEqual(args, ("POST", "/asyworld/public/services"))
                self.assertEqual(kwargs["body"], b"REQ_PAGE=C_AGENTS")
            self.assertEqual(conn.request.call_count, 2)
            self.assertEqual(conn.close.call_count, 2)
