"""Tests for the high-level MarketplaceService.

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

import json

import pytest

from stripe_connect_marketplace import FakeStripeConnect, MarketplaceService


def test_onboard_seller(service: MarketplaceService) -> None:
    account, link = service.onboard_seller(email="s@example.com")
    assert account.email == "s@example.com"
    assert link.account_id == account.id


def test_compute_fee_default(service: MarketplaceService) -> None:
    assert service.compute_fee(10_000) == 250  # 2.5%


def test_compute_fee_custom_bps(service: MarketplaceService) -> None:
    assert service.compute_fee(10_000, fee_bps=1000) == 1000  # 10%


def test_charge_records_ledger(service: MarketplaceService, onboarded_account_id: str) -> None:
    charge = service.charge(account_id=onboarded_account_id, amount=10_000)
    assert charge.application_fee == 250
    assert service.ledger.platform_revenue() == 250
    assert service.ledger.seller_balance(onboarded_account_id) == 9_750


def test_charge_unknown_account(service: MarketplaceService) -> None:
    with pytest.raises(KeyError):
        service.charge(account_id="acct_missing", amount=1000)


def test_refund_flow(service: MarketplaceService, onboarded_account_id: str) -> None:
    charge = service.charge(account_id=onboarded_account_id, amount=10_000)
    service.refund(charge.id)
    assert service.ledger.seller_balance(onboarded_account_id) == 0
    assert service.ledger.platform_revenue() == 0


def test_payout_within_balance(service: MarketplaceService, onboarded_account_id: str) -> None:
    service.charge(account_id=onboarded_account_id, amount=10_000)
    payout = service.pay_out(account_id=onboarded_account_id, amount=5_000)
    assert payout.amount == 5_000


def test_payout_exceeding_balance(service: MarketplaceService, onboarded_account_id: str) -> None:
    service.charge(account_id=onboarded_account_id, amount=10_000)
    with pytest.raises(ValueError, match="exceeds seller balance"):
        service.pay_out(account_id=onboarded_account_id, amount=20_000)


def test_payouts_reduce_balance_and_cannot_overdraw(
    service: MarketplaceService, gateway: FakeStripeConnect, onboarded_account_id: str
) -> None:
    service.charge(account_id=onboarded_account_id, amount=10_000)  # seller nets 9_750
    service.pay_out(account_id=onboarded_account_id, amount=5_000)
    assert service.ledger.seller_balance(onboarded_account_id) == 4_750
    assert service.ledger.platform_revenue() == 250

    with pytest.raises(ValueError, match="exceeds seller balance 4750"):
        service.pay_out(account_id=onboarded_account_id, amount=5_000)
    assert len(gateway.payouts) == 1


def test_webhook_updates_account(service: MarketplaceService, gateway: FakeStripeConnect) -> None:
    account, _ = service.onboard_seller(email="s@example.com")
    payload = json.dumps(
        {
            "id": "evt_1",
            "type": "account.updated",
            "data": {"id": account.id, "charges_enabled": True, "payouts_enabled": True},
        }
    ).encode()
    sig = gateway.sign_payload(payload)
    event = service.handle_webhook(payload, sig)
    assert event.type == "account.updated"
    assert gateway.accounts[account.id].charges_enabled is True
