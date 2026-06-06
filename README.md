<p align="center"><img src="docs/assets/logo.png" width="120"></p>

# Stripe Connect Marketplace

> Split-payment marketplace example for Stripe Connect — connected-account onboarding, destination charges with application fees, payouts, and webhooks. Runs and tests **fully offline**, no keys required.

*Built and maintained by [Viprasol Tech](https://viprasol.com) — Fintech Experts. Full-Stack Builders.*

![CI](https://img.shields.io/github/actions/workflow/status/Viprasol-Tech/stripe-connect-marketplace/ci.yml?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue?style=flat-square)
![Ruff](https://img.shields.io/badge/lint-ruff-261230?style=flat-square)
![Telegram](https://img.shields.io/badge/Telegram-viprasol__help-26A5E4?style=flat-square)
![Stars](https://img.shields.io/github/stars/Viprasol-Tech/stripe-connect-marketplace?style=flat-square)

A clean, production-shaped reference for building a **Stripe Connect marketplace**: how platforms onboard sellers, take split payments, retain an application fee, pay sellers out, and react to webhooks — all behind a `ConnectGateway` abstraction with a deterministic fake so the entire flow is unit-testable without touching Stripe.

## ✨ Features

- 🏪 **Connected-account onboarding** — create accounts and single-use onboarding links.
- 💸 **Destination charges** — split a payment between platform and seller in one call.
- 🧾 **Application fees** — basis-point fee model (`2.5%` default, fully configurable).
- 📒 **In-memory fee ledger** — tracks platform revenue vs each seller's net balance.
- ↩️ **Refunds** — reversing ledger entries keep balances consistent.
- 🏦 **Payouts** — pay sellers out, guarded against overdrawing their balance.
- 🔔 **Webhooks** — signature-verified event handling that syncs account state.
- 🧪 **Fully offline** — `FakeStripeConnect` makes every path deterministic, no network or keys.
- 🧱 **Clean architecture** — `ConnectGateway` ABC; swap in the real Stripe SDK later.
- ⚡ **FastAPI app** — typed HTTP endpoints for onboarding, charges, payouts, ledger, webhooks.
- ✅ **Quality gates** — ruff, mypy `--strict`, pytest, multi-OS CI.
- 🐳 **Docker-first** — boots with zero configuration.

## 🚀 Quickstart

### Docker

```bash
docker compose up --build
# API now on http://localhost:8000  (try GET /health, docs at /docs)
```

### Local (Python 3.11+)

```bash
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev,server]"
python examples/demo.py                          # run the offline demo
uvicorn stripe_connect_marketplace.api:app --reload
```

## 🧩 Usage

```python
from stripe_connect_marketplace import FakeStripeConnect, MarketplaceService

service = MarketplaceService(FakeStripeConnect(), default_fee_bps=250)  # 2.5%

# Onboard a seller and finish onboarding (simulated offline).
seller, link = service.onboard_seller(email="alice@shop.test")
service.gateway.complete_onboarding(seller.id)

# Take a $100.00 destination charge — platform keeps $2.50, seller nets $97.50.
charge = service.charge(account_id=seller.id, amount=10_000)
print(charge.application_fee, charge.seller_net)   # 250 9750

print(service.ledger.platform_revenue())           # 250
print(service.ledger.seller_balance(seller.id))    # 9750
```

## 🗺️ Roadmap

- [x] Connected-account onboarding links
- [x] Destination charges with application fees
- [x] Fee ledger + refunds + payouts
- [x] Signature-verified webhooks
- [ ] Separate charges & transfers flow
- [ ] Persistent ledger backend (SQL)
- [ ] Real Stripe SDK gateway implementation

## 🤝 Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md). Please run `ruff`, `mypy`, and `pytest`
before opening a PR.

## 📬 Contact — Viprasol Tech Private Limited

- 🌐 Website: [viprasol.com](https://viprasol.com)
- ✉️ Email: [support@viprasol.com](mailto:support@viprasol.com)
- 💬 Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) · 📱 WhatsApp: +91 96336 52112
- 🐙 GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) · 💼 [LinkedIn](https://www.linkedin.com/in/viprasol/) · 𝕏 [@viprasol](https://twitter.com/viprasol)

> *Viprasol Tech — fintech software, algorithmic trading systems, MT4/MT5 bots, AI voice agents, and B2B SaaS. Need a custom build? [Get in touch](mailto:support@viprasol.com).*

---

Licensed under the [MIT License](LICENSE) © 2025 Viprasol Tech Private Limited.
