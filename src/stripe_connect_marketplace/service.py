"""High-level marketplace orchestration over a ConnectGateway + ledger.

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

from .gateway import ConnectGateway
from .ledger import FeeLedger
from .models import (
    Account,
    Charge,
    ChargeStatus,
    OnboardingLink,
    Payout,
    PayoutStatus,
    WebhookEvent,
)


class MarketplaceService:
    """Coordinates onboarding, split payments, payouts, and the fee ledger.

    The service is gateway-agnostic: pass a real Stripe-backed
    :class:`ConnectGateway` in production or the bundled fake for tests.
    """

    def __init__(
        self,
        gateway: ConnectGateway,
        *,
        ledger: FeeLedger | None = None,
        default_fee_bps: int = 250,
    ) -> None:
        self.gateway = gateway
        self.ledger = ledger or FeeLedger()
        self.default_fee_bps = default_fee_bps  # 250 bps = 2.5%

    def onboard_seller(self, *, email: str, country: str = "US") -> tuple[Account, OnboardingLink]:
        """Create a connected account and its onboarding link."""
        account = self.gateway.create_account(email=email, country=country)
        link = self.gateway.create_onboarding_link(account.id)
        return account, link

    def compute_fee(self, amount: int, *, fee_bps: int | None = None) -> int:
        """Compute the application fee for ``amount`` in basis points."""
        bps = self.default_fee_bps if fee_bps is None else fee_bps
        if not 0 <= bps <= 10_000:
            raise ValueError("fee_bps must be between 0 and 10000")
        return amount * bps // 10_000

    def charge(
        self,
        *,
        account_id: str,
        amount: int,
        currency: str = "usd",
        fee_bps: int | None = None,
    ) -> Charge:
        """Create a destination charge and record the split in the ledger."""
        fee = self.compute_fee(amount, fee_bps=fee_bps)
        charge = self.gateway.create_destination_charge(
            account_id=account_id,
            amount=amount,
            application_fee=fee,
            currency=currency,
        )
        if charge.status is ChargeStatus.SUCCEEDED:
            self.ledger.record_charge(
                charge_id=charge.id,
                account_id=charge.account_id,
                gross=charge.amount,
                application_fee=charge.application_fee,
                currency=charge.currency,
            )
        return charge

    def refund(self, charge_id: str) -> Charge:
        """Refund a charge and post the reversing ledger entry."""
        charge = self.gateway.refund_charge(charge_id)
        self.ledger.record_refund(charge_id=charge_id)
        return charge

    def pay_out(self, *, account_id: str, amount: int, currency: str = "usd") -> Payout:
        """Pay out an amount to a connected account (must not exceed balance)."""
        balance = self.ledger.seller_balance(account_id)
        if amount > balance:
            raise ValueError(f"payout {amount} exceeds seller balance {balance}")
        payout = self.gateway.create_payout(account_id=account_id, amount=amount, currency=currency)
        if payout.status is not PayoutStatus.FAILED:
            self.ledger.record_payout(
                payout_id=payout.id,
                account_id=payout.account_id,
                amount=payout.amount,
                currency=payout.currency,
            )
        return payout

    def handle_webhook(self, payload: bytes, signature: str) -> WebhookEvent:
        """Verify and process an inbound webhook event.

        Recognized event types update local account state; unknown types are
        parsed and returned without side effects.
        """
        event = self.gateway.construct_webhook_event(payload, signature)
        if event.type == "account.updated":
            self._apply_account_updated(event)
        return event

    def _apply_account_updated(self, event: WebhookEvent) -> None:
        data = event.data
        account_id = data.get("id")
        if not isinstance(account_id, str):
            return
        # The fake stores accounts directly; this keeps local state in sync.
        accounts = getattr(self.gateway, "accounts", None)
        if isinstance(accounts, dict) and account_id in accounts:
            current = accounts[account_id]
            accounts[account_id] = current.model_copy(
                update={
                    "charges_enabled": bool(data.get("charges_enabled", current.charges_enabled)),
                    "payouts_enabled": bool(data.get("payouts_enabled", current.payouts_enabled)),
                    "details_submitted": bool(
                        data.get("details_submitted", current.details_submitted)
                    ),
                }
            )
