# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2025-01-01

### Added
- `ConnectGateway` abstraction with a deterministic, offline `FakeStripeConnect`.
- Connected-account onboarding links.
- Destination charges with basis-point application fees.
- In-memory fee ledger tracking platform revenue vs seller net balances.
- Refund handling with reversing ledger entries.
- Payouts guarded against overdrawing a seller's balance.
- Signature-verified webhook handling that syncs account state.
- FastAPI app exposing onboarding, charges, payouts, ledger, and webhook endpoints.
- Offline demo, test suite, Docker setup, and multi-OS CI.

[0.1.0]: https://github.com/Viprasol-Tech/stripe-connect-marketplace/releases/tag/v0.1.0
