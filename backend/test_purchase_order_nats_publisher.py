import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import Flask


BACKEND_DIR = Path(__file__).parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


class PurchaseOrderPublisherTests(unittest.TestCase):
    def test_disabled_publisher_is_none(self):
        from purchase_order_publisher import create_purchase_order_publisher

        self.assertIsNone(create_purchase_order_publisher(False, "list", "detail"))

    def test_publisher_sends_response_json_to_selected_subject(self):
        from purchase_order_publisher import create_purchase_order_publisher

        published = []
        connect_options = {}

        class FakeClient:
            async def publish(self, subject, data):
                published.append((subject, data))

            async def flush(self):
                pass

            async def close(self):
                pass

        async def connect(**options):
            connect_options.update(options)
            return FakeClient()

        with patch("purchase_order_publisher.nats.connect", connect):
            publisher = create_purchase_order_publisher(True, "list", "detail")
            publisher("detail", {"no_pembelian": "PO-1", "items": [{"no_barang": "A"}]})

        self.assertEqual(
            published,
            [("detail", b'{"no_pembelian":"PO-1","items":[{"no_barang":"A"}]}')],
        )
        self.assertFalse(connect_options["allow_reconnect"])
        self.assertEqual(connect_options["connect_timeout"], 1)

    def test_list_endpoint_publishes_its_exact_response_payload(self):
        from integration import create_integration_blueprint

        published = []
        app = Flask(__name__)
        app.register_blueprint(create_integration_blueprint(
            lambda _filters: {"data": [{"no_pembelian": "PO-1", "hidden": "x"}], "total_rows": 1},
            lambda _filters: {}, lambda _filters: {}, ["key"], ["no_pembelian"],
            get_pembelian_data=lambda _filters: {"data": [{"no_pembelian": "PO-1", "hidden": "x"}], "total_rows": 1},
            purchase_order_publisher=lambda kind, payload: published.append((kind, payload)),
        ))

        response = app.test_client().get("/api/integration/pembelian", headers={"X-API-Key": "key"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(published, [("list", response.get_json())])

    def test_list_endpoint_publishes_purchase_status(self):
        from integration import create_integration_blueprint

        published = []
        app = Flask(__name__)
        app.register_blueprint(create_integration_blueprint(
            lambda _filters: {"data": [], "total_rows": 0}, lambda _filters: {}, lambda _filters: {}, ["key"],
            ["no_pembelian", "status"],
            get_pembelian_data=lambda _filters: {
                "data": [{"no_pembelian": "PO-1", "status": "Diproses"}], "total_rows": 1,
            },
            purchase_order_publisher=lambda kind, payload: published.append((kind, payload)),
        ))

        response = app.test_client().get("/api/integration/pembelian", headers={"X-API-Key": "key"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"][0]["status"], "Diproses")
        self.assertEqual(published[0][1]["data"][0]["status"], "Diproses")

    def test_detail_endpoint_publishes_its_exact_response_payload(self):
        from integration import create_integration_blueprint

        published = []
        app = Flask(__name__)
        app.register_blueprint(create_integration_blueprint(
            lambda _filters: {"data": [], "total_rows": 0}, lambda _filters: {}, lambda _filters: {}, ["key"], ["no_pembelian"],
            get_pembelian_by_no=lambda _no_po: {"no_pembelian": "PO-1", "items": [{"no_pembelian": "PO-1", "hidden": "x"}]},
            purchase_order_publisher=lambda kind, payload: published.append((kind, payload)),
        ))

        response = app.test_client().get("/api/integration/pembelian/PO-1", headers={"X-API-Key": "key"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(published, [("detail", response.get_json())])

    def test_publisher_failure_does_not_change_endpoint_response(self):
        from integration import create_integration_blueprint

        app = Flask(__name__)
        app.register_blueprint(create_integration_blueprint(
            lambda _filters: {"data": [], "total_rows": 0}, lambda _filters: {}, lambda _filters: {}, ["key"], ["no_pembelian"],
            get_pembelian_data=lambda _filters: {"data": [{"no_pembelian": "PO-1"}], "total_rows": 1},
            purchase_order_publisher=lambda _kind, _payload: (_ for _ in ()).throw(RuntimeError("NATS down")),
        ))

        response = app.test_client().get("/api/integration/pembelian", headers={"X-API-Key": "key"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"], [{"no_pembelian": "PO-1"}])

    def test_invalid_api_key_does_not_publish(self):
        from integration import create_integration_blueprint

        published = []
        app = Flask(__name__)
        app.register_blueprint(create_integration_blueprint(
            lambda _filters: {"data": [], "total_rows": 0}, lambda _filters: {}, lambda _filters: {}, ["key"], ["no_pembelian"],
            get_pembelian_data=lambda _filters: {"data": [], "total_rows": 0},
            purchase_order_publisher=lambda kind, payload: published.append((kind, payload)),
        ))

        response = app.test_client().get("/api/integration/pembelian", headers={"X-API-Key": "invalid"})

        self.assertEqual(response.status_code, 401)
        self.assertEqual(published, [])


if __name__ == "__main__":
    unittest.main()
