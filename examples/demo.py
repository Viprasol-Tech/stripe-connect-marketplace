"""End-to-end offline demo of the Stripe Connect marketplace.

Run with: python examples/demo.py

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

from stripe_connect_marketplace import FakeStripeConnect, MarketplaceService


def main() -> None:
    gateway = FakeStripeConnect()
    service = MarketplaceService(gateway, default_fee_bps=250)  # 2.5% platform fee

    # 1. Onboard two sellers and complete onboarding (simulated).
    alice, alice_link = service.onboard_seller(email="alice@shop.test")
    bob, _ = service.onboard_seller(email="bob@shop.test")
    print(f"Onboarded {alice.id} — finish at {alice_link.url}")
    gateway.complete_onboarding(alice.id)
    gateway.complete_onboarding(bob.id)

    # 2. Take destination charges (amounts in cents).
    c1 = service.charge(account_id=alice.id, amount=10_000)  # $100.00
    c2 = service.charge(account_id=bob.id, amount=4_000)  # $40.00
    print(f"Charge {c1.id}: gross {c1.amount}c, fee {c1.application_fee}c, net {c1.seller_net}c")

    # 3. Refund one charge.
    service.refund(c2.id)
    print(f"Refunded {c2.id}")

    # 4. Pay a seller out within their balance.
    payout = service.pay_out(account_id=alice.id, amount=5_000)
    print(f"Paid out {payout.amount}c to {alice.id} ({payout.status.value})")

    # 5. Inspect the ledger.
    print(f"Platform revenue: {service.ledger.platform_revenue()}c")
    print(f"Seller balances:  {service.ledger.seller_balances()}")


if __name__ == "__main__":
    main()
