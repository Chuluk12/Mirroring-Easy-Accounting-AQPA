import asyncio
from datetime import date
import json
import logging
import math
import os

import nats


def create_request_handler(get_purchase_order_data):
    async def handler(message):
        if not message.reply:
            logging.getLogger(__name__).warning("NATS PO request tanpa reply subject diabaikan")
            return

        request_id = None
        try:
            payload = json.loads(message.data.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("Payload harus berupa object JSON")
            request_id = payload.get("request_id")
            for field in ("purchase_order_numbers", "sales_order_numbers"):
                values = payload.get(field, [])
                if not isinstance(values, list) or any(not isinstance(value, str) or not value.strip() for value in values):
                    raise ValueError(f"{field} harus berupa array string non-kosong")
                if len(values) > 500:
                    raise ValueError(f"{field} maksimal 500 nomor")
            for field in ("date_from", "date_to"):
                value = payload.get(field, "")
                if value:
                    try:
                        date.fromisoformat(value)
                    except (TypeError, ValueError):
                        raise ValueError(f"{field} harus berformat YYYY-MM-DD") from None
            limit = int(payload.get("limit", 20))
            page = int(payload.get("page", 1))
            if page < 1 or not 1 <= limit <= 1000:
                raise ValueError("page minimal 1 dan limit harus antara 1-1000")
            try:
                result = await asyncio.to_thread(get_purchase_order_data, {
                    "date_from": payload.get("date_from", ""),
                    "date_to": payload.get("date_to", ""),
                    "purchase_order_numbers": payload.get("purchase_order_numbers", []),
                    "sales_order_numbers": payload.get("sales_order_numbers", []),
                    "offset": (page - 1) * limit,
                    "limit": limit,
                    "include_payment": "1",
                })
            except Exception:
                logging.getLogger(__name__).exception("Gagal mengambil data pembelian dari NATS PO request")
                response = {"request_id": request_id, "message": "Gagal mengambil data pembelian"}
                await message.respond(json.dumps(response, separators=(",", ":")).encode("utf-8"))
                return
            total_rows = int(result.get("total_rows", 0) or 0)
            total_pages = math.ceil(total_rows / limit) if total_rows else 0
            result["meta"] = {
                "current_page": page,
                "has_next": page < total_pages,
                "has_previous": page > 1,
                "per_page": limit,
                "total_pages": total_pages,
                "total_rows": total_rows,
            }
            response = result
        except ValueError as error:
            response = {"request_id": request_id, "message": str(error)}
        except Exception:
            logging.getLogger(__name__).exception("Gagal memproses payload NATS PO request")
            response = {"request_id": request_id, "message": "Payload request tidak valid"}

        await message.respond(json.dumps(response, separators=(",", ":"), default=str).encode("utf-8"))

    return handler


def create_purchase_order_request_consumer(enabled, subject, get_purchase_order_data):
    if not enabled:
        return None

    def consume():
        async def run():
            options = {
                "servers": os.getenv("NATS_URL", "nats://localhost:4222"),
                "name": "easy-accounting-aqpa-purchase-order-request",
            }
            user = os.getenv("NATS_USER", "").strip()
            if user:
                options["user"] = user
                options["password"] = os.getenv("NATS_PASSWORD", "")
            client = await nats.connect(**options)
            await client.subscribe(subject, cb=create_request_handler(get_purchase_order_data))
            await client.flush()
            try:
                await asyncio.Event().wait()
            finally:
                await client.close()

        try:
            asyncio.run(run())
        except Exception:
            logging.getLogger(__name__).exception("NATS PO request consumer berhenti")

    return consume
