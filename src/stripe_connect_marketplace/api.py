"""FastAPI application exposing the marketplace flows over HTTP.

Part of Stripe Connect Marketplace by Viprasol Tech Private Limited (https://viprasol.com).
"""

from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel

from .gateway import FakeStripeConnect, SignatureVerificationError
from .service import MarketplaceService


class OnboardRequest(BaseModel):
    email: str
    country: str = "US"


class ChargeRequest(BaseModel):
    account_id: str
    amount: int
    currency: str = "usd"
    fee_bps: int | None = None


class PayoutRequest(BaseModel):
    account_id: str
    amount: int
    currency: str = "usd"


def create_app(service: MarketplaceService | None = None) -> FastAPI:
    """Build the FastAPI app.

    When ``service`` is omitted a :class:`FakeStripeConnect`-backed service is
    used, so the app boots and serves requests with zero configuration.
    """
    svc = service or MarketplaceService(FakeStripeConnect())
    app = FastAPI(
        title="Stripe Connect Marketplace",
        version="0.1.0",
        description="Split-payment marketplace example by Viprasol Tech.",
    )
    app.state.service = svc

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/sellers/onboard")
    def onboard(req: OnboardRequest) -> dict[str, object]:
        account, link = svc.onboard_seller(email=req.email, country=req.country)
        return {
            "account": account.model_dump(mode="json"),
            "onboarding": link.model_dump(mode="json"),
        }

    @app.post("/charges")
    def charge(req: ChargeRequest) -> dict[str, object]:
        try:
            result = svc.charge(
                account_id=req.account_id,
                amount=req.amount,
                currency=req.currency,
                fee_bps=req.fee_bps,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return result.model_dump(mode="json")

    @app.post("/charges/{charge_id}/refund")
    def refund(charge_id: str) -> dict[str, object]:
        try:
            result = svc.refund(charge_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return result.model_dump(mode="json")

    @app.post("/payouts")
    def payout(req: PayoutRequest) -> dict[str, object]:
        try:
            result = svc.pay_out(
                account_id=req.account_id, amount=req.amount, currency=req.currency
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return result.model_dump(mode="json")

    @app.get("/ledger")
    def ledger() -> dict[str, object]:
        return {
            "platform_revenue": svc.ledger.platform_revenue(),
            "seller_balances": svc.ledger.seller_balances(),
            "entries": [e.model_dump(mode="json") for e in svc.ledger.entries],
        }

    @app.post("/webhooks/stripe")
    async def webhook(
        request: Request,
        stripe_signature: str = Header(default=""),
    ) -> dict[str, str]:
        payload = await request.body()
        try:
            event = svc.handle_webhook(payload, stripe_signature)
        except SignatureVerificationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"received": "true", "type": event.type, "id": event.id}

    return app


app = create_app()
