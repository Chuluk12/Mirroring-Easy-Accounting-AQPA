import asyncio
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))


class SalesOrderRequestTests(unittest.TestCase):
    def message(self, payload, reply="_INBOX.test"):
        return SimpleNamespace(data=json.dumps(payload).encode(), reply=reply, respond=mock.AsyncMock())

    def test_request_returns_filtered_rows_and_invoices(self):
        from sales_order_request_handler import create_request_handler
        getter = mock.Mock(return_value={"data": [{"no_so": "SO-1", "qty": 2, "private": "x"}, {"no_so": "SO-2", "qty": 1}], "total_rows": 3, "total_so": 2, "total_amount": 5})
        invoices = mock.Mock(return_value={"SO-1": [{"no_faktur": "INV-1", "tgl_faktur": "2026-01-01"}, {"no_faktur": "INV-2", "tgl_faktur": "2026-01-02"}]})
        msg = self.message({"request_id": "x", "date_from": "2026-01-01", "date_to": "2026-01-31", "sales_order_numbers": ["SO-1"], "customer_purchase_order_numbers": ["CPO-1"], "page": 2, "limit": 2})
        asyncio.run(create_request_handler(getter, invoices, ["no_so", "qty"])(msg))
        self.assertEqual(getter.call_args.args[0], {"date_from": "2026-01-01", "date_to": "2026-01-31", "sales_order_numbers": ["SO-1"], "customer_purchase_order_numbers": ["CPO-1"], "offset": 2, "limit": 2})
        invoices.assert_called_once_with(["SO-1", "SO-2"])
        body = json.loads(msg.respond.await_args.args[0])
        self.assertEqual(body["data"], [{"no_so": "SO-1", "qty": 2, "faktur": [{"no_faktur": "INV-1", "tgl_faktur": "2026-01-01"}, {"no_faktur": "INV-2", "tgl_faktur": "2026-01-02"}]}, {"no_so": "SO-2", "qty": 1, "faktur": []}])
        self.assertEqual(body["meta"], {"current_page": 2, "per_page": 2, "total_pages": 2, "total_rows": 3, "has_next": False, "has_previous": True})

    def test_validation_and_later_valid_request(self):
        from sales_order_request_handler import create_request_handler
        getter = mock.Mock(return_value={"data": [], "total_rows": 0, "total_so": 0, "total_amount": 0})
        invoice = mock.Mock(return_value={})
        handler = create_request_handler(getter, invoice, ["no_so"])
        for payload in ({"sales_order_numbers": [""]}, {"customer_purchase_order_numbers": "a"}, {"sales_order_numbers": ["x"] * 501}, {"date_from": "bad"}, {"date_to": None}, {"limit": 0}, {"page": 0}, {"page": 1.5}, []):
            msg = self.message(payload)
            asyncio.run(handler(msg))
            self.assertIn("message", json.loads(msg.respond.await_args.args[0]))
        bad_json = SimpleNamespace(data=b"bad", reply="inbox", respond=mock.AsyncMock())
        asyncio.run(handler(bad_json))
        self.assertIn("message", json.loads(bad_json.respond.await_args.args[0]))
        no_reply = self.message({}, "")
        asyncio.run(handler(no_reply))
        getter.assert_not_called()
        no_reply.respond.assert_not_awaited()
        good = self.message({})
        asyncio.run(handler(good))
        self.assertEqual(json.loads(good.respond.await_args.args[0])["data"], [])

    def test_lookup_or_getter_errors_reply_without_exposing_details(self):
        from sales_order_request_handler import create_request_handler
        for getter, invoices in ((mock.Mock(side_effect=ValueError("secret")), mock.Mock()), (mock.Mock(return_value={"data": [{"no_so": "SO-1"}], "total_rows": 1}), mock.Mock(side_effect=RuntimeError("secret")))):
            msg = self.message({"request_id": "r"})
            asyncio.run(create_request_handler(getter, invoices, ["no_so"])(msg))
            self.assertEqual(json.loads(msg.respond.await_args.args[0]), {"request_id": "r", "message": "Gagal mengambil data penjualan SO"})

    def test_consumer_disabled(self):
        from sales_order_request_handler import create_sales_order_request_consumer
        self.assertIsNone(create_sales_order_request_consumer(False, "subject", lambda _: {}, lambda _: {}, []))
