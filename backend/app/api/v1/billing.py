"""Optional payment gateway API (completely disabled when PAYMENT_ENABLED=false)."""

import json

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import AuthContext, get_auth_context
from app.core.config import get_settings
from app.core.errors import AppError, FeatureDisabledError, UnauthorizedError
from app.database.session import get_db
from app.models.platform import Payment, Subscription
from app.providers.payment.providers import (
    PLANS,
    create_checkout_intent,
    verify_razorpay_signature,
    verify_stripe_signature,
)
from app.schemas.platform import CheckoutRequest, PaymentResponse, SubscriptionResponse

router = APIRouter(prefix="/billing", tags=["billing"])


def _require_payment_enabled() -> None:
    if not get_settings().providers.payment_enabled:
        raise FeatureDisabledError("payment")


@router.get("/plans")
async def list_plans() -> dict[str, object]:
    _require_payment_enabled()
    return {"plans": list(PLANS.values())}


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionResponse:
    _require_payment_enabled()
    sub = (
        await db.execute(
            select(Subscription).where(Subscription.organization_id == ctx.organization.id)
        )
    ).scalar_one_or_none()
    if sub is None:
        sub = Subscription(organization_id=ctx.organization.id, plan_code="free", status="active")
        db.add(sub)
        await db.commit()
    return SubscriptionResponse.model_validate(sub)


@router.post("/checkout")
async def create_checkout(
    payload: CheckoutRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> dict[str, object]:
    """Create an idempotent checkout session (server-verified; never trusts frontend success)."""
    _require_payment_enabled()
    existing = (
        await db.execute(
            select(Payment).where(
                Payment.organization_id == ctx.organization.id,
                Payment.idempotency_key == payload.idempotency_key,
            )
        )
    ).scalar_one_or_none()
    if existing:
        return {
            "order_id": existing.external_order_id,
            "provider": existing.provider,
            "status": existing.status,
            "idempotent": True,
        }
    try:
        session_info = create_checkout_intent(payload.plan_code, payload.idempotency_key)
    except ValueError as exc:
        raise AppError("INVALID_PLAN", str(exc), 400) from exc

    payment = Payment(
        organization_id=ctx.organization.id,
        provider=session_info.provider,
        external_payment_id=f"pending_{session_info.order_id}",
        external_order_id=session_info.order_id,
        idempotency_key=payload.idempotency_key,
        amount_minor=session_info.amount_minor,
        currency=session_info.currency,
        status="pending",
        description=f"Plan subscription: {payload.plan_code}",
    )
    db.add(payment)
    await db.commit()
    return {
        "order_id": session_info.order_id,
        "provider": session_info.provider,
        "amount_minor": session_info.amount_minor,
        "currency": session_info.currency,
        "status": "pending",
        "idempotent": False,
    }


@router.get("/payments", response_model=list[PaymentResponse])
async def list_payments(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[PaymentResponse]:
    _require_payment_enabled()
    rows = (
        (
            await db.execute(
                select(Payment)
                .where(Payment.organization_id == ctx.organization.id)
                .order_by(Payment.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return [PaymentResponse.model_validate(r) for r in rows]


@router.post("/cancel", response_model=SubscriptionResponse)
async def cancel_subscription(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionResponse:
    _require_payment_enabled()
    sub = (
        await db.execute(
            select(Subscription).where(Subscription.organization_id == ctx.organization.id)
        )
    ).scalar_one_or_none()
    if sub is None:
        raise AppError("NOT_FOUND", "No subscription found.", 404)
    sub.cancel_at_period_end = True
    await db.commit()
    return SubscriptionResponse.model_validate(sub)


@router.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(default="", alias="X-Razorpay-Signature"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Verify Razorpay HMAC signature and record verified payment idempotently."""
    _require_payment_enabled()
    body = await request.body()
    secret = get_settings().providers.razorpay_webhook_secret
    if not verify_razorpay_signature(body, x_razorpay_signature, secret):
        raise UnauthorizedError("Invalid Razorpay webhook signature.")
    event = json.loads(body.decode("utf-8"))
    entity = event.get("payload", {}).get("payment", {}).get("entity", {})
    order_id = str(entity.get("order_id", ""))
    payment_id = str(entity.get("id", ""))
    payment = (
        await db.execute(select(Payment).where(Payment.external_order_id == order_id))
    ).scalar_one_or_none()
    if payment and payment.status != "succeeded" and payment_id:
        payment.external_payment_id = payment_id
        payment.status = "succeeded"
        await db.commit()
    return {"status": "ok"}


@router.post("/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str = Header(default="", alias="Stripe-Signature"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Verify Stripe-Signature HMAC header and update payment idempotently."""
    _require_payment_enabled()
    body = await request.body()
    secret = get_settings().providers.stripe_webhook_secret
    if not verify_stripe_signature(body, stripe_signature, secret):
        raise UnauthorizedError("Invalid Stripe webhook signature.")
    event = json.loads(body.decode("utf-8"))
    obj = event.get("data", {}).get("object", {})
    order_id = str(obj.get("id", ""))
    payment = (
        await db.execute(select(Payment).where(Payment.external_order_id == order_id))
    ).scalar_one_or_none()
    if payment and payment.status != "succeeded":
        payment.status = "succeeded"
        await db.commit()
    return {"status": "ok"}
