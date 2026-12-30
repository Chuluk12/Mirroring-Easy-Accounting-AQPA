import asyncio
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

BACKEND_DIR = Path(__file__).parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


class PurchaseOrderRequestTests(unittest.TestCase):
    def test_valid_request_calls_getter_and_replies_with_list_response(self):
        calls = []
        response = {"data": [{"no_pembelian": "PO-1"}], "total_rows": 1}

        def getter(options):
            calls.append(options)
            return response

        from purchase_order_request_handler import create_request_handler

        message = SimpleNamespace(
            data=json.dumps({
                "request_id": "req-1",
                "source": "akurasi-erp",
                "requested_at": "2026-12-30T09:15:00Z",
                "date_from": "2026-12-01",
                "date_to": "2026-12-30",
                "purchase_order_numbers": ["PO-1", "PO-2"],
                "sales_order_numbers": ["SO-1"],
                "limit": 40,
                "page": 2,
            }).encode(),
            reply="_INBOX.reply-1",
            respond=mock.AsyncMock(),
        )
        asyncio.run(create_request_handler(getter)(message))

        self.assertEqual(calls, [{
            "date_from": "2026-12-01",
            "date_to": "2026-12-30",
            "purchase_order_numbers": ["PO-1", "PO-2"],
            "sales_order_numbers": ["SO-1"],
            "offset": 40,
            "limit": 40,
            "include_payment": "1",
        }])
        reply = json.loads(message.respond.await_args.args[0])
        self.assertEqual(reply["data"], response["data"])
        self.assertEqual(reply["meta"], {
            "current_page": 2,
            "has_next": False,
            "has_previous": True,
            "per_page": 40,
            "total_pages": 1,
            "total_rows": 1,
        })

    def test_invalid_payload_replies_error_without_calling_getter(self):
        from purchase_order_request_handler import create_request_handler

        getter = mock.Mock()
        message = SimpleNamespace(data=b"not-json", reply="_INBOX.reply-2", respond=mock.AsyncMock())
        asyncio.run(create_request_handler(getter)(message))

        getter.assert_not_called()
        body = json.loads(message.respond.await_args.args[0])
        self.assertIn("message", body)

    def test_invalid_filter_values_reply_error_without_calling_getter(self):
        from purchase_order_request_handler import create_request_handler

        getter = mock.Mock()
        message = SimpleNamespace(
            data=json.dumps({"purchase_order_numbers": [" "]}).encode(),
            reply="_INBOX.reply-4",
            respond=mock.AsyncMock(),
        )
        asyncio.run(create_request_handler(getter)(message))

        getter.assert_not_called()
        self.assertIn("purchase_order_numbers", json.loads(message.respond.await_args.args[0])["message"])

    def test_invalid_date_range_replies_error_without_calling_getter(self):
        from purchase_order_request_handler import create_request_handler

        getter = mock.Mock()
        message = SimpleNamespace(
            data=json.dumps({"date_from": "not-a-date"}).encode(),
            reply="_INBOX.reply-5",
            respond=mock.AsyncMock(),
        )
        asyncio.run(create_request_handler(getter)(message))

        getter.assert_not_called()
        self.assertIn("date_from", json.loads(message.respond.await_args.args[0])["message"])

    def test_request_without_reply_subject_skips_getter(self):
        from purchase_order_request_handler import create_request_handler

        getter = mock.Mock()
        message = SimpleNamespace(data=b"{}", reply="", respond=mock.AsyncMock())
        asyncio.run(create_request_handler(getter)(message))

        getter.assert_not_called()
        message.respond.assert_not_awaited()

    def test_getter_error_replies_error(self):
        from purchase_order_request_handler import create_request_handler

        getter = mock.Mock(side_effect=RuntimeError("database unavailable"))
        message = SimpleNamespace(data=b"{}", reply="_INBOX.reply-3", respond=mock.AsyncMock())
        asyncio.run(create_request_handler(getter)(message))

        body = json.loads(message.respond.await_args.args[0])
        self.assertEqual(body["message"], "Gagal mengambil data pembelian")

    def test_getter_value_error_replies_generic_error(self):
        from purchase_order_request_handler import create_request_handler

        getter = mock.Mock(side_effect=ValueError("database detail"))
        message = SimpleNamespace(data=b"{}", reply="_INBOX.reply-6", respond=mock.AsyncMock())
        asyncio.run(create_request_handler(getter)(message))

        body = json.loads(message.respond.await_args.args[0])
        self.assertEqual(body["message"], "Gagal mengambil data pembelian")

    def test_consumer_disabled_returns_none(self):
        from purchase_order_request_handler import create_purchase_order_request_consumer

        self.assertIsNone(create_purchase_order_request_consumer(False, "subject", lambda options: {}))


if __name__ == "__main__":
    unittest.main()
