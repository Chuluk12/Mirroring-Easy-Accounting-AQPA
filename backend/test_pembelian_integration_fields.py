"""Regression checks for PO integration fields without database access."""
from pathlib import Path
import unittest


class PembelianIntegrationFieldsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(__file__).with_name("server.py").read_text(encoding="utf-8-sig")

    def test_purchase_data_includes_vendor_currency_and_line_revision(self):
        self.assertIn("LEFT JOIN CURRENCY currency ON currency.CURRENCYID = pd.CURRENCYID", self.source)
        self.assertIn('"currency": str(row[32] or "").strip()', self.source)
        self.assertIn('"revision": str(row[33] or "").strip()', self.source)


if __name__ == "__main__":
    unittest.main()
