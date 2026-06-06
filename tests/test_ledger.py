"""Tests for the in-memory fee ledger.

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

import pytest

from stripe_connect_marketplace import FeeLedger


def test_record_charge_splits() -> None:
    ledger = FeeLedger()
    entry = ledger.record_charge(
        charge_id="ch_1", account_id="acct_1", gross=10_000, application_fee=250
    )
    assert entry.seller_net == 9_750
    assert ledger.platform_revenue() == 250
    assert ledger.seller_balance("acct_1") == 9_750


def test_multiple_sellers_balances() -> None:
    ledger = FeeLedger()
    ledger.record_charge(charge_id="ch_1", account_id="a", gross=1000, application_fee=100)
    ledger.record_charge(charge_id="ch_2", account_id="b", gross=2000, application_fee=200)
    assert ledger.seller_balances() == {"a": 900, "b": 1800}
    assert ledger.platform_revenue() == 300


def test_refund_reverses() -> None:
    ledger = FeeLedger()
    ledger.record_charge(charge_id="ch_1", account_id="a", gross=1000, application_fee=100)
    ledger.record_refund(charge_id="ch_1")
    assert ledger.seller_balance("a") == 0
    assert ledger.platform_revenue() == 0
    assert len(ledger.entries) == 2


def test_refund_unknown_charge() -> None:
    ledger = FeeLedger()
    with pytest.raises(KeyError):
        ledger.record_refund(charge_id="nope")


def test_invalid_fee_rejected() -> None:
    ledger = FeeLedger()
    with pytest.raises(ValueError):
        ledger.record_charge(charge_id="ch_1", account_id="a", gross=100, application_fee=200)
