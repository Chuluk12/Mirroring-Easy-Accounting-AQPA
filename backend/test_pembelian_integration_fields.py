"""Regression checks for PO integration fields without database access."""
import ast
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

    def test_purchase_data_includes_invoice_number_and_date(self):
        self.assertIn('"no_invoice_pembelian": str(row[20] or "").strip()', self.source)
        self.assertIn('"tgl_invoice_pembelian": str(row[21]) if row[21] else ""', self.source)

    def test_purchase_order_status_matches_easy6_rule(self):
        module = ast.parse(self.source)
        status_function = next(
            (node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "_purchase_order_status"),
            None,
        )
        self.assertIsNotNone(status_function, "_purchase_order_status harus tersedia untuk payload integrasi")
        namespace = {}
        exec(compile(ast.Module(body=[status_function], type_ignores=[]), "server.py", "exec"), namespace)
        status = namespace["_purchase_order_status"]

        self.assertEqual(status(closed=1, proceed=0, received_qty=0), "Ditutup")
        self.assertEqual(status(closed=0, proceed=1, received_qty=0), "Diterima")
        self.assertEqual(status(closed=0, proceed=0, received_qty=1), "Diproses")
        self.assertEqual(status(closed=0, proceed=0, received_qty=0), "Menunggu")

    def test_purchase_status_is_available_to_integration_response(self):
        self.assertIn('"status_pembayaran", "status",', self.source)

    def test_purchase_data_supports_po_and_so_request_filters(self):
        module = ast.parse(self.source)
        filter_function = next(
            (node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "_purchase_order_number_filters"),
            None,
        )
        self.assertIsNotNone(filter_function, "_purchase_order_number_filters harus tersedia")
        namespace = {}
        exec(compile(ast.Module(body=[filter_function], type_ignores=[]), "server.py", "exec"), namespace)
        sql, params = namespace["_purchase_order_number_filters"](
            ["PO-1", "PO-2"], ["SO-3"],
        )
        self.assertIn("po.PONO IN (?, ?)", sql)
        self.assertIn("det.ITEMRESERVED9 IN (?)", sql)
        self.assertEqual(params, ["PO-1", "PO-2", "SO-3"])


if __name__ == "__main__":
    unittest.main()
