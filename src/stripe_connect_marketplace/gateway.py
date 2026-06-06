"""Connect gateway abstraction plus a deterministic offline fake.

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

import hashlib
import itertools
from abc import ABC, abstractmethod
from datetime import timedelta

from .models import (
    Account,
    Charge,
    ChargeStatus,
    OnboardingLink,
    Payout,
    PayoutStatus,
    WebhookEvent,
    _now,
)


class ConnectGateway(ABC):
    """Abstract Stripe Connect gateway.

    A real implementation would wrap the Stripe SDK; the bundled
    :class:`FakeStripeConnect` implements every method deterministically so
    the whole marketplace runs and tests offline with no API keys.
    """

    @abstractmethod
    def create_account(self, *, email: str, country: str = "US") -> Account:
        """Create a connected (Express/Standard) account."""

    @abstractmethod
    def create_onboarding_link(self, account_id: str) -> OnboardingLink:
        """Create a single-use account onboarding link."""

    @abstractmethod
    def create_destination_charge(
        self,
        *,
        account_id: str,
        amount: int,
        application_fee: int,
        currency: str = "usd",
    ) -> Charge:
        """Create a destination charge with an application fee."""

    @abstractmethod
    def refund_charge(self, charge_id: str) -> Charge:
        """Refund a previously created charge."""

    @abstractmethod
    def create_payout(self, *, account_id: str, amount: int, currency: str = "usd") -> Payout:
        """Create a payout from a connected account's balance."""

    @abstractmethod
    def construct_webhook_event(self, payload: bytes, signature: str) -> WebhookEvent:
        """Verify a webhook signature and parse the event."""

    @abstractmethod
    def sign_payload(self, payload: bytes) -> str:
        """Produce a signature for ``payload`` (test/helper convenience)."""


class SignatureVerificationError(Exception):
    """Raised when a webhook signature does not match the payload."""


class FakeStripeConnect(ConnectGateway):
    """Deterministic, in-memory implementation of :class:`ConnectGateway`.

    IDs are derived from a monotonic counter so runs are reproducible.
    Webhook signatures use an HMAC-free deterministic digest keyed by
    ``webhook_secret`` — good enough to exercise verification logic offline.
    """

    def __init__(self, *, webhook_secret: str = "whsec_test") -> None:
        self.webhook_secret = webhook_secret
        self.accounts: dict[str, Account] = {}
        self.charges: dict[str, Charge] = {}
        self.payouts: dict[str, Payout] = {}
        self._seq = itertools.count(1)

    def _next(self, prefix: str) -> str:
        return f"{prefix}_{next(self._seq):08d}"

    def create_account(self, *, email: str, country: str = "US") -> Account:
        account = Account(id=self._next("acct"), email=email, country=country)
        self.accounts[account.id] = account
        return account

    def create_onboarding_link(self, account_id: str) -> OnboardingLink:
        if account_id not in self.accounts:
            raise KeyError(f"unknown account {account_id!r}")
        return OnboardingLink(
            account_id=account_id,
            url=f"https://connect.stripe.test/setup/{account_id}",
            expires_at=_now() + timedelta(minutes=30),
        )

    def complete_onboarding(self, account_id: str) -> Account:
        """Simulate the seller finishing onboarding (enables charges/payouts)."""
        account = self.accounts[account_id]
        updated = account.model_copy(
            update={
                "charges_enabled": True,
                "payouts_enabled": True,
                "details_submitted": True,
            }
        )
        self.accounts[account_id] = updated
        return updated

    def create_destination_charge(
        self,
        *,
        account_id: str,
        amount: int,
        application_fee: int,
        currency: str = "usd",
    ) -> Charge:
        account = self.accounts.get(account_id)
        if account is None:
            raise KeyError(f"unknown account {account_id!r}")
        if not account.charges_enabled:
            raise ValueError(f"account {account_id!r} cannot accept charges yet")
        if amount <= 0:
            raise ValueError("amount must be positive")
        if not 0 <= application_fee <= amount:
            raise ValueError("application_fee must be between 0 and amount")
        charge = Charge(
            id=self._next("ch"),
            account_id=account_id,
            amount=amount,
            currency=currency,
            application_fee=application_fee,
            status=ChargeStatus.SUCCEEDED,
        )
        self.charges[charge.id] = charge
        return charge

    def refund_charge(self, charge_id: str) -> Charge:
        charge = self.charges.get(charge_id)
        if charge is None:
            raise KeyError(f"unknown charge {charge_id!r}")
        if charge.status is not ChargeStatus.SUCCEEDED:
            raise ValueError(f"charge {charge_id!r} is not refundable")
        refunded = charge.model_copy(update={"status": ChargeStatus.REFUNDED})
        self.charges[charge_id] = refunded
        return refunded

    def create_payout(self, *, account_id: str, amount: int, currency: str = "usd") -> Payout:
        account = self.accounts.get(account_id)
        if account is None:
            raise KeyError(f"unknown account {account_id!r}")
        if not account.payouts_enabled:
            raise ValueError(f"account {account_id!r} cannot receive payouts yet")
        if amount <= 0:
            raise ValueError("amount must be positive")
        payout = Payout(
            id=self._next("po"),
            account_id=account_id,
            amount=amount,
            currency=currency,
            status=PayoutStatus.PAID,
        )
        self.payouts[payout.id] = payout
        return payout

    def sign_payload(self, payload: bytes) -> str:
        digest = hashlib.sha256(self.webhook_secret.encode() + payload).hexdigest()
        return f"t=0,v1={digest}"

    def construct_webhook_event(self, payload: bytes, signature: str) -> WebhookEvent:
        import json

        if signature != self.sign_payload(payload):
            raise SignatureVerificationError("webhook signature mismatch")
        body = json.loads(payload.decode())
        return WebhookEvent(
            id=body.get("id", self._next("evt")),
            type=body["type"],
            data=body.get("data", {}),
        )
