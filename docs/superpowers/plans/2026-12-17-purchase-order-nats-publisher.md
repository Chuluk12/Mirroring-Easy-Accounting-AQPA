# Purchase Order NATS Publisher Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish existing integration Purchase Order list and detail response payloads to NATS without changing HTTP behavior.

**Architecture:** Add one isolated NATS publisher module and inject its callable into existing integration blueprint. The blueprint publishes completed response objects after successful PO reads. Publishing stays opt-in and errors are logged rather than returned to API clients.

**Tech Stack:** Python, Flask, `nats-py`, unittest.

**Spec:** `docs/superpowers/specs/2026-12-17-purchase-order-nats-publisher-design.md`

## Global Constraints

- Reuse installed `nats-py`; do not add dependency.
- Preserve current HTTP response payloads and status codes.
- Default subjects: `production.purchase-order.list` and `production.purchase-order.detail`.
- Enable publishing only with truthy `NATS_PURCHASE_ORDER_PUBLISH_ENABLED`.
- Publisher errors log warning and do not fail endpoint request.
- Do not change Delivery Order consumer behavior.

## Review Focus

- List payload includes post-processing `meta` fields; test exact published object after metadata assignment.
- Detail payload includes filtered `items`; test exact published object after item filtering.
- NATS disabled path must avoid connection attempt; test no publisher invocation.
- NATS publish failure must preserve HTTP 200 and body; test injected publisher exception.
- Existing invalid API-key and validation paths must not publish; test publisher remains uncalled on rejected request.

---

## File Structure

- Create: `backend/purchase_order_publisher.py` — NATS connect, publish, flush, close wrapper.
- Modify: `backend/integration.py:295-627` — optional injected publisher and calls after PO response payload is finalized.
- Modify: `backend/server.py:40-56,130-132,10009-10021` — construct optional publisher configuration and pass callable to blueprint.
- Create: `backend/test_purchase_order_nats_publisher.py` — isolated publisher and integration endpoint regression tests.

### Task 1: Publisher module and endpoint integration

**Files:**
- Create: `backend/purchase_order_publisher.py`
- Modify: `backend/integration.py:295-550`
- Modify: `backend/server.py:40-56,130-132,10009-10021`
- Test: `backend/test_purchase_order_nats_publisher.py`

**Interfaces:**
- Produces: `create_purchase_order_publisher(enabled: bool, list_subject: str, detail_subject: str) -> Callable[[str, dict], None] | None`.
- Consumes: `NATS_URL`, `NATS_USER`, `NATS_PASSWORD` from process environment.

- [ ] Write failing tests for disabled publisher, JSON NATS publishing, exact list/detail payload forwarding, publisher failure isolation, and rejected request no-publish.
- [ ] Run `python -m unittest backend.test_purchase_order_nats_publisher -v`; expect missing module/factory failure.
- [ ] Implement disabled factory result, asynchronous NATS connect/publish/flush/close wrapper, and single injected endpoint publish helper that catches/logs exceptions.
- [ ] Configure `NATS_PURCHASE_ORDER_PUBLISH_ENABLED`, `NATS_PURCHASE_ORDER_LIST_SUBJECT`, and `NATS_PURCHASE_ORDER_DETAIL_SUBJECT` in `server.py`; create factory result and pass it to blueprint.
- [ ] Run `python -m unittest backend.test_purchase_order_nats_publisher -v`; expect PASS.

### Task 2: Regression verification

**Files:**
- Test: `backend/test_pembelian_integration_fields.py`
- Test: `backend/test_purchase_order_nats_publisher.py`

**Interfaces:**
- Consumes: completed publisher integration from Task 1.

- [ ] Run `python -m unittest backend.test_purchase_order_nats_publisher backend.test_pembelian_integration_fields -v`; expect PASS.
- [ ] Run syntax check `python -m py_compile backend/purchase_order_publisher.py backend/integration.py backend/server.py`; expect exit code 0.
- [ ] Inspect `git diff --check` and focused diff; confirm only target publisher, integration injection, server configuration, tests, and docs changed.

## Self-Review

- Spec coverage: Task 1 covers both endpoint payload types, opt-in configuration, defaults, reuse of NATS settings, and error isolation. Task 2 verifies unchanged PO regression behavior.
- Type consistency: publisher accepts a subject selector and JSON-serializable response dictionary; blueprint receives a nullable callable.
- Review Focus: all five risks have named Task 1 tests.
- Proportion: one implementation task plus regression task; no unrelated abstraction or dependency.
