"""Tests for the deterministic FakeStripeConnect gateway.

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

import json

import pytest

from stripe_connect_marketplace import ChargeStatus, FakeStripeConnect, PayoutStatus
from stripe_connect_marketplace.gateway import SignatureVerificationError


def test_create_account_and_onboarding_link(gateway: FakeStripeConnect) -> None:
    account = gateway.create_account(email="a@b.com", country="GB")
    assert account.id.startswith("acct_")
    assert account.country == "GB"
    assert account.charges_enabled is False
    link = gateway.create_onboarding_link(account.id)
    assert link.account_id == account.id
    assert account.id in link.url


def test_onboarding_link_unknown_account(gateway: FakeStripeConnect) -> None:
    with pytest.raises(KeyError):
        gateway.create_onboarding_link("acct_missing")


def test_complete_onboarding_enables_flags(gateway: FakeStripeConnect) -> None:
    account = gateway.create_account(email="a@b.com")
    updated = gateway.complete_onboarding(account.id)
    assert updated.charges_enabled and updated.payouts_enabled and updated.details_submitted


def test_charge_requires_enabled_account(gateway: FakeStripeConnect) -> None:
    account = gateway.create_account(email="a@b.com")
    with pytest.raises(ValueError, match="cannot accept charges"):
        gateway.create_destination_charge(account_id=account.id, amount=1000, application_fee=100)


def test_destination_charge_succeeds(gateway: FakeStripeConnect) -> None:
    account = gateway.create_account(email="a@b.com")
    gateway.complete_onboarding(account.id)
    charge = gateway.create_destination_charge(
        account_id=account.id, amount=5000, application_fee=500
    )
    assert charge.status is ChargeStatus.SUCCEEDED
    assert charge.seller_net == 4500


def test_charge_fee_bounds(gateway: FakeStripeConnect) -> None:
    account = gateway.create_account(email="a@b.com")
    gateway.complete_onboarding(account.id)
    with pytest.raises(ValueError, match="application_fee"):
        gateway.create_destination_charge(account_id=account.id, amount=1000, application_fee=2000)


def test_refund_charge(gateway: FakeStripeConnect) -> None:
    account = gateway.create_account(email="a@b.com")
    gateway.complete_onboarding(account.id)
    charge = gateway.create_destination_charge(
        account_id=account.id, amount=1000, application_fee=100
    )
    refunded = gateway.refund_charge(charge.id)
    assert refunded.status is ChargeStatus.REFUNDED
    with pytest.raises(ValueError):
        gateway.refund_charge(charge.id)


def test_payout_requires_enabled(gateway: FakeStripeConnect) -> None:
    account = gateway.create_account(email="a@b.com")
    with pytest.raises(ValueError, match="cannot receive payouts"):
        gateway.create_payout(account_id=account.id, amount=100)


def test_payout_succeeds(gateway: FakeStripeConnect) -> None:
    account = gateway.create_account(email="a@b.com")
    gateway.complete_onboarding(account.id)
    payout = gateway.create_payout(account_id=account.id, amount=100)
    assert payout.status is PayoutStatus.PAID


def test_deterministic_ids() -> None:
    g1 = FakeStripeConnect()
    g2 = FakeStripeConnect()
    a1 = g1.create_account(email="x@y.com")
    a2 = g2.create_account(email="x@y.com")
    assert a1.id == a2.id == "acct_00000001"


def test_webhook_signature_roundtrip(gateway: FakeStripeConnect) -> None:
    payload = json.dumps({"id": "evt_1", "type": "account.updated", "data": {}}).encode()
    sig = gateway.sign_payload(payload)
    event = gateway.construct_webhook_event(payload, sig)
    assert event.type == "account.updated"


def test_webhook_bad_signature(gateway: FakeStripeConnect) -> None:
    payload = json.dumps({"id": "evt_1", "type": "ping"}).encode()
    with pytest.raises(SignatureVerificationError):
        gateway.construct_webhook_event(payload, "t=0,v1=bogus")
