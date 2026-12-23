"""In-memory fee ledger tracking platform fee vs seller net.

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime

from pydantic import BaseModel, Field


def _now() -> datetime:
    return datetime.now(UTC)


class LedgerEntry(BaseModel):
    """A single posting: a charge split, its refund, or a payout.

    For payouts, ``charge_id`` holds the payout ID and only ``seller_net`` is non-zero.
    """

    charge_id: str
    account_id: str
    gross: int
    application_fee: int
    seller_net: int
    currency: str = "usd"
    created_at: datetime = Field(default_factory=_now)


class FeeLedger:
    """Append-only in-memory ledger of charge splits.

    Tracks the platform's application-fee revenue and each seller's net
    balance. Refunds post reversing entries and payouts post debits so
    balances stay consistent.
    """

    def __init__(self) -> None:
        self._entries: list[LedgerEntry] = []

    def record_charge(
        self,
        *,
        charge_id: str,
        account_id: str,
        gross: int,
        application_fee: int,
        currency: str = "usd",
    ) -> LedgerEntry:
        """Post an entry for a successful charge."""
        if application_fee < 0 or application_fee > gross:
            raise ValueError("application_fee must be between 0 and gross")
        entry = LedgerEntry(
            charge_id=charge_id,
            account_id=account_id,
            gross=gross,
            application_fee=application_fee,
            seller_net=gross - application_fee,
            currency=currency,
        )
        self._entries.append(entry)
        return entry

    def record_refund(self, *, charge_id: str) -> LedgerEntry:
        """Post a reversing entry for a previously recorded charge."""
        original = self._find(charge_id)
        if original is None:
            raise KeyError(f"no ledger entry for charge {charge_id!r}")
        reversal = LedgerEntry(
            charge_id=charge_id,
            account_id=original.account_id,
            gross=-original.gross,
            application_fee=-original.application_fee,
            seller_net=-original.seller_net,
            currency=original.currency,
        )
        self._entries.append(reversal)
        return reversal

    def record_payout(
        self, *, payout_id: str, account_id: str, amount: int, currency: str = "usd"
    ) -> LedgerEntry:
        """Debit a payout from the seller's balance."""
        if amount <= 0:
            raise ValueError("amount must be positive")
        entry = LedgerEntry(
            charge_id=payout_id,
            account_id=account_id,
            gross=0,
            application_fee=0,
            seller_net=-amount,
            currency=currency,
        )
        self._entries.append(entry)
        return entry

    def _find(self, charge_id: str) -> LedgerEntry | None:
        for entry in self._entries:
            if entry.charge_id == charge_id and entry.gross > 0:
                return entry
        return None

    @property
    def entries(self) -> list[LedgerEntry]:
        """A copy of all postings, in order."""
        return list(self._entries)

    def platform_revenue(self) -> int:
        """Total application-fee revenue retained by the platform."""
        return sum(e.application_fee for e in self._entries)

    def seller_balance(self, account_id: str) -> int:
        """Net amount owed to a single connected account."""
        return sum(e.seller_net for e in self._entries if e.account_id == account_id)

    def seller_balances(self) -> dict[str, int]:
        """Net balance per connected account."""
        balances: dict[str, int] = defaultdict(int)
        for entry in self._entries:
            balances[entry.account_id] += entry.seller_net
        return dict(balances)
