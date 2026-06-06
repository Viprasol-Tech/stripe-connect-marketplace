"""End-to-end API tests using the FastAPI test client (offline).

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from stripe_connect_marketplace import FakeStripeConnect, MarketplaceService
from stripe_connect_marketplace.api import create_app


@pytest.fixture
def client_and_gateway() -> tuple[TestClient, FakeStripeConnect]:
    gateway = FakeStripeConnect()
    service = MarketplaceService(gateway)
    return TestClient(create_app(service)), gateway


def test_health(client_and_gateway: tuple[TestClient, FakeStripeConnect]) -> None:
    client, _ = client_and_gateway
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_full_charge_flow(
    client_and_gateway: tuple[TestClient, FakeStripeConnect],
) -> None:
    client, gateway = client_and_gateway
    resp = client.post("/sellers/onboard", json={"email": "s@example.com"})
    assert resp.status_code == 200
    account_id = resp.json()["account"]["id"]

    gateway.complete_onboarding(account_id)

    resp = client.post("/charges", json={"account_id": account_id, "amount": 10_000})
    assert resp.status_code == 200
    assert resp.json()["application_fee"] == 250

    resp = client.get("/ledger")
    body = resp.json()
    assert body["platform_revenue"] == 250
    assert body["seller_balances"][account_id] == 9_750


def test_charge_before_onboarding_returns_400(
    client_and_gateway: tuple[TestClient, FakeStripeConnect],
) -> None:
    client, _ = client_and_gateway
    account_id = client.post("/sellers/onboard", json={"email": "s@x.com"}).json()["account"]["id"]
    resp = client.post("/charges", json={"account_id": account_id, "amount": 1000})
    assert resp.status_code == 400


def test_webhook_endpoint(
    client_and_gateway: tuple[TestClient, FakeStripeConnect],
) -> None:
    client, gateway = client_and_gateway
    payload = json.dumps({"id": "evt_1", "type": "payment_intent.succeeded"}).encode()
    sig = gateway.sign_payload(payload)
    resp = client.post("/webhooks/stripe", content=payload, headers={"stripe-signature": sig})
    assert resp.status_code == 200
    assert resp.json()["type"] == "payment_intent.succeeded"


def test_webhook_bad_signature_returns_400(
    client_and_gateway: tuple[TestClient, FakeStripeConnect],
) -> None:
    client, _ = client_and_gateway
    resp = client.post("/webhooks/stripe", content=b"{}", headers={"stripe-signature": "bad"})
    assert resp.status_code == 400
