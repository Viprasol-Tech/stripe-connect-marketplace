"""Shared pytest fixtures (fully offline).

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

import pytest

from stripe_connect_marketplace import FakeStripeConnect, MarketplaceService


@pytest.fixture
def gateway() -> FakeStripeConnect:
    return FakeStripeConnect(webhook_secret="whsec_test")


@pytest.fixture
def service(gateway: FakeStripeConnect) -> MarketplaceService:
    return MarketplaceService(gateway, default_fee_bps=250)


@pytest.fixture
def onboarded_account_id(service: MarketplaceService, gateway: FakeStripeConnect) -> str:
    account, _link = service.onboard_seller(email="seller@example.com")
    gateway.complete_onboarding(account.id)
    return account.id
