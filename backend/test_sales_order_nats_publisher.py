import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import Flask

sys.path.insert(0, str(Path(__file__).parent))


class SalesOrderPublisherTests(unittest.TestCase):
    def make_client(self, publisher, invoices):
        from integration import create_integration_blueprint

        app = Flask(__name__)
        app.register_blueprint(create_integration_blueprint(
            lambda _: {"data": [{"no_so": "SO-1", "qty": 2}, {"no_so": "SO-2", "qty": 1}], "total_rows": 2},
            lambda _: {}, lambda _: {}, ["key"], ["no_so", "qty"],
            get_penjualan_so_by_no=lambda no: {"no_so": no, "items": [{"no_so": no, "qty": 2}]} if no == "SO-1" else None,
            sales_order_publisher=publisher, get_sales_order_invoices=invoices,
        ))
        return app.test_client()

    def test_list_and_detail_enrich_only_published_copy_with_invoice_pairs(self):
        published = []
        invoices = [{"no_faktur": "INV-1", "tgl_faktur": "2026-01-02"}, {"no_faktur": "INV-2", "tgl_faktur": "2026-02-03"}]
        client = self.make_client(lambda kind, payload: published.append((kind, payload)), lambda _: {"SO-1": invoices})
        response = client.get('/api/integration/penjualan-so?columns=qty', headers={"X-API-Key": "key"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"], [{"qty": 2}, {"qty": 1}])
        self.assertEqual(published[0][1]["data"], [{"qty": 2, "faktur": invoices}, {"qty": 1, "faktur": []}])
        response = client.get('/api/integration/penjualan-so/SO-1', headers={"X-API-Key": "key"})
        self.assertNotIn("faktur", response.json)
        self.assertEqual(published[1][0], "detail")
        self.assertEqual(published[1][1]["faktur"], invoices)

    def test_errors_and_rejected_requests_do_not_change_http(self):
        def fail(*_):
            raise RuntimeError("unavailable")
        client = self.make_client(fail, fail)
        self.assertEqual(client.get('/api/integration/penjualan-so', headers={"X-API-Key": "key"}).status_code, 200)
        self.assertEqual(client.get('/api/integration/penjualan-so', headers={"X-API-Key": "bad"}).status_code, 401)
        self.assertEqual(client.get('/api/integration/penjualan-so/missing', headers={"X-API-Key": "key"}).status_code, 404)

    def test_publish_failure_preserves_response_and_rejections_skip_lookup(self):
        calls = []
        def fail(*_):
            raise RuntimeError("NATS down")
        client = self.make_client(fail, lambda numbers: calls.append(numbers) or {})
        self.assertEqual(client.get('/api/integration/penjualan-so', headers={"X-API-Key": "key"}).status_code, 200)
        self.assertEqual(len(calls), 1)
        self.assertEqual(client.get('/api/integration/penjualan-so', headers={"X-API-Key": "bad"}).status_code, 401)
        self.assertEqual(client.get('/api/integration/penjualan-so?limit=0', headers={"X-API-Key": "key"}).status_code, 400)
        self.assertEqual(client.get('/api/integration/penjualan-so/missing', headers={"X-API-Key": "key"}).status_code, 404)
        self.assertEqual(len(calls), 1)

    def test_disabled_and_subject_routing(self):
        from sales_order_publisher import create_sales_order_publisher
        self.assertIsNone(create_sales_order_publisher(False, "list", "detail"))
        sent = []
        class Client:
            async def publish(self, subject, data): sent.append((subject, data))
            async def flush(self): pass
            async def close(self): pass
        async def connect(**_): return Client()
        with patch("purchase_order_publisher.nats.connect", connect):
            create_sales_order_publisher(True, "list", "detail")("detail", {"faktur": []})
        self.assertEqual(sent, [("detail", b'{"faktur":[]}')])

    def test_invoice_lookup_uses_direct_foreign_key_and_preserves_pairs(self):
        from sales_order_publisher import get_sales_order_invoices
        from datetime import date
        class Cursor:
            def execute(self, sql, params):
                self.sql, self.params = sql, params
            def fetchall(self):
                return [("SO-1", "INV-1", date(2026, 1, 2)), ("SO-1", "INV-2", date(2026, 2, 3))]
        class Connection:
            def __init__(self): self.cur, self.closed = Cursor(), False
            def cursor(self): return self.cur
            def close(self): self.closed = True
        con = Connection()
        result = get_sales_order_invoices(lambda: con, ["SO-1", "SO-2"])
        self.assertEqual(result["SO-1"], [{"no_faktur": "INV-1", "tgl_faktur": "2026-01-02"}, {"no_faktur": "INV-2", "tgl_faktur": "2026-02-03"}])
        self.assertIn("det.SOID = so.SOID", con.cur.sql)
        self.assertIn("det.ARINVOICEID = inv.ARINVOICEID", con.cur.sql)
        self.assertEqual(con.cur.params, ["SO-1", "SO-2"])
        self.assertTrue(con.closed)


if __name__ == "__main__":
    unittest.main()
