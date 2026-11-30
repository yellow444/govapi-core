from unittest import TestCase

from adapters.submission_status import SubmissionStatusError
from adapters.uae_ecas import certificate_binding, read_page, selector


class EmiratesConformityTests(TestCase):
    number = "ECAS-TEST-SAMPLE"
    holder = "Example Company"
    product = "Example product category"
    fields = (("Certificate Number", number), ("Organization Name", holder), ("Product Type", product),
              ("Issue Date", "12/03/2025"), ("Expiry Date", "11/03/2026"))

    def page(self, fields, heading="ECAS", copies=1, paginated=False):
        pairs = "".join(f"<li><div><h6>{name}</h6><p>{value}</p></div></li>" for name, value in fields)
        card = f"<div><h5>{heading}</h5><ul>{pairs}</ul></div>"
        later = '<a aria-label="Last Page" href="?page=2">Last</a>' if paginated else ""
        return ('<title>Product Conformity Data</title><h1>Product Conformity Data</h1>'
                '<div id="product-conformity-tabs"><div id="services-directory-1">' + card * copies + '</div></div>' + later)

    def parse(self, page):
        return read_page(page, self.number, self.holder, self.product)

    def test_exact_certificate_only(self):
        got = self.parse(self.page(self.fields))
        self.assertEqual(got["state"], "ECAS certificate listed in the Ministry register")
        self.assertEqual((got["certificate_issued_date"], got["certificate_expiry_date"]), ("2025-03-12", "2026-03-11"))
        self.assertEqual(got["events"], [])
        for field in ("Certificate Number", "Organization Name", "Product Type"):
            other = [(k, "another record" if k == field else v) for k,v in self.fields]
            with self.subTest(field=field), self.assertRaises(SubmissionStatusError):
                self.parse(self.page(other))

    def test_ambiguous_or_malformed_results(self):
        for page in (self.page(self.fields, heading="EQM"), self.page(self.fields, copies=2),
                     self.page(self.fields, paginated=True), self.page(self.fields + self.fields[:1]),
                     self.page(self.fields[:-1]), self.page(self.fields[:-1] + (("Expiry Date", "01/02/2000"),)),
                     self.page(self.fields[:-1] + (("Expiry Date", "31/02/2027"),))):
            with self.assertRaises(SubmissionStatusError):
                self.parse(page)

    def test_only_bounded_private_selectors(self):
        reference = "|".join((self.number, self.holder, self.product))
        self.assertEqual(selector(reference), (self.number, self.holder, self.product))
        self.assertNotEqual(certificate_binding(reference), certificate_binding(reference.replace(self.holder,"Another Company")))
        for bad in (reference.lower(), "ANY", reference+"|extra", reference.replace(self.product, "contains\nline")):
            with self.assertRaises(ValueError):
                selector(bad)
