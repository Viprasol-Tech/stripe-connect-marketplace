"""Domain models for the Stripe Connect marketplace.

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


def _now() -> datetime:
    return datetime.now(UTC)


class ChargeStatus(StrEnum):
    """Lifecycle state of a destination charge."""

    PENDING = "pending"
    SUCCEEDED = "succeeded"
    REFUNDED = "refunded"
    FAILED = "failed"


class PayoutStatus(StrEnum):
    """Lifecycle state of a payout to a connected account."""

    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"


class Account(BaseModel):
    """A connected (seller) account on the platform."""

    id: str
    email: str
    country: str = "US"
    charges_enabled: bool = False
    payouts_enabled: bool = False
    details_submitted: bool = False
    created_at: datetime = Field(default_factory=_now)


class OnboardingLink(BaseModel):
    """A single-use account onboarding link returned to a seller."""

    account_id: str
    url: str
    expires_at: datetime


class Charge(BaseModel):
    """A destination charge that splits funds between platform and seller."""

    id: str
    account_id: str
    amount: int  # total charged, in the smallest currency unit (e.g. cents)
    currency: str = "usd"
    application_fee: int  # platform fee, smallest currency unit
    status: ChargeStatus = ChargeStatus.PENDING
    created_at: datetime = Field(default_factory=_now)

    @property
    def seller_net(self) -> int:
        """Amount credited to the seller after the application fee."""
        return self.amount - self.application_fee


class Payout(BaseModel):
    """A payout from a connected account's balance to its bank."""

    id: str
    account_id: str
    amount: int
    currency: str = "usd"
    status: PayoutStatus = PayoutStatus.PENDING
    created_at: datetime = Field(default_factory=_now)


class WebhookEvent(BaseModel):
    """A normalized inbound webhook event."""

    id: str
    type: str
    data: dict[str, object] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=_now)
