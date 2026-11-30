import unittest

from adapters.kuwait_cbk import binding, register_class
from adapters.submission_status import SubmissionStatusError


def card(name, level, label="Service Type"):
    return (f'<div class="list-item list-office"><h4>{name}</h4><ul><li>'
            f'<span class="lbl">{label}</span><p class="val">{level}</p></li></ul></div>')


class KuwaitRegisterTests(unittest.TestCase):
    provider = "Example Operator Co."
    small = "Small e-Money Service Provider"
    large = "Large e-Money Service Provider"

    def page(self, cards):
        return ('<article class="page-content"><h1>e-Money Services Providers (EMSP)</h1>'
                '<div id="mainAjaxContainer"><div class="list-content">' + cards + '</div></div></article>')

    def test_class_belongs_to_exact_company(self):
        html = self.page(card("Other Company", self.large) + card(self.provider, self.small))
        self.assertEqual(register_class(html, self.provider), self.small)
        self.assertEqual(register_class(html, "Other Company"), self.large)
        self.assertNotEqual(binding(self.provider), binding(self.provider.lower()))

    def test_display_order_is_separate_from_numbers_in_an_official_name(self):
        name = "7. Example 42 Co."
        def numbered(position):
            return card(name, self.small).replace("<h4>", f'<h4><span class="counter">{position}. </span>')
        for position in (2, 9):
            self.assertEqual(register_class(self.page(numbered(position)), name), self.small)
            with self.assertRaises(SubmissionStatusError):
                register_class(self.page(numbered(position)), f"{position}. {name}")
            with self.assertRaises(SubmissionStatusError):
                register_class(self.page(numbered(position)), "Example 42 Co.")
        with self.assertRaises(SubmissionStatusError):
            register_class(self.page(numbered(2) + numbered(9)), name)

    def test_other_company_wrong_field_or_ambiguous_record(self):
        valid = card(self.provider, self.small)
        bad_pages = (
            self.page(card("Example Operator Co. Holdings", self.small)),
            self.page(valid + valid), self.page(card(self.provider, "Other type")),
            self.page(card(self.provider, self.small, "Address") + card("Other Company", self.small)),
            self.page(valid.replace('</ul>', '<li><span class="lbl">Service Type</span>'
                                    f'<p class="val">{self.large}</p></li></ul>')),
            self.page(valid).replace("e-Money Services Providers (EMSP)", "Other institutions"),
            self.page(valid).replace("list-item list-office", "menu"),
        )
        for html in bad_pages:
            with self.subTest(), self.assertRaises(SubmissionStatusError):
                register_class(html, self.provider)
