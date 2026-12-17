import asyncio
import json
import os

import nats


def create_purchase_order_publisher(enabled, list_subject, detail_subject):
    if not enabled:
        return None

    subjects = {"list": list_subject, "detail": detail_subject}

    def publish(kind, payload):
        async def send():
            options = {
                "servers": os.getenv("NATS_URL", "nats://localhost:4222"),
                "allow_reconnect": False,
                "connect_timeout": 1,
            }
            user = os.getenv("NATS_USER", "").strip()
            if user:
                options["user"] = user
                options["password"] = os.getenv("NATS_PASSWORD", "")
            client = await nats.connect(**options)
            try:
                await client.publish(subjects[kind], json.dumps(payload, separators=(",", ":")).encode("utf-8"))
                await client.flush()
            finally:
                await client.close()

        asyncio.run(send())

    return publish
