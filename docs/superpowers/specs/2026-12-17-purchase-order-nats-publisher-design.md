# Purchase Order NATS Publisher Design

## Intent

Publish integration Purchase Order responses to NATS so downstream consumers receive same JSON returned by existing integration endpoints.

## Goals

- Publish list response from `GET /api/integration/pembelian`.
- Publish detail response from `GET /api/integration/pembelian/<no_po>`.
- Keep HTTP response body and status unchanged.
- Reuse installed `nats-py` dependency and existing NATS connection environment variables.
- Keep publisher failure isolated: log warning and return normal HTTP response.

## Non-goals

- No new HTTP endpoint, response field, event envelope, persistence, retry queue, or NATS consumer change.
- No changes to existing Delivery Order NATS consumer.

## Constraints

- List payload is current full response object, including `data`, `total_rows`, and `meta`.
- Detail payload is current full PO detail object, including `items`.
- Subjects default to `production.purchase-order.list` and `production.purchase-order.detail`.
- Publishing is disabled unless `NATS_PURCHASE_ORDER_PUBLISH_ENABLED` is truthy.
- Reuse `NATS_URL`, `NATS_USER`, and `NATS_PASSWORD`.

## Approaches

1. Publish list and detail endpoint responses. Selected. Matches request and preserves payload type for each endpoint.
2. Publish detail only. Lower traffic, but omits existing list integration response.
3. Add POST publish endpoint. Avoids GET side effect, but changes API workflow and adds new contract.

## Design

- Add small synchronous wrapper in dedicated `backend/purchase_order_publisher.py`.
- Wrapper serializes supplied response object to UTF-8 JSON and uses `asyncio.run()` to connect, publish, flush, and close NATS connection.
- Inject publisher callable into `create_integration_blueprint`; endpoints invoke it only after data and metadata are complete.
- Feature flag and subjects are configured in `server.py` from environment variables, then passed into blueprint setup.
- Tests mock injected publisher and compare payload object against HTTP JSON.
