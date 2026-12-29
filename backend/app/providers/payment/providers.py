"""Optional payment gateway adapters (Razorpay & Stripe) with HMAC webhook verification."""

import hashlib
import hmac
from dataclasses import dataclass

from app.core.config import get_settings
from app.core.constants import PaymentProviderName
from app.core.errors import FeatureDisabledError

PLANS: dict[str, dict[str, object]] = {
    "starter": {
        "code": "starter",
        "name": "Starter",
        "amount_minor": 99900,
        "currency": "INR",
        "monthly_minute_limit": 500,
        "max_agents": 5,
    },
    "pro": {
        "code": "pro",
        "name": "Pro",
        "amount_minor": 299900,
        "currency": "INR",
        "monthly_minute_limit": 2500,
        "max_agents": 25,
    },
    "enterprise": {
        "code": "enterprise",
        "name": "Enterprise",
        "amount_minor": 999900,
        "currency": "INR",
        "monthly_minute_limit": 15000,
        "max_agents": 200,
    },
}


@dataclass(slots=True)
class CheckoutSession:
    """Provider checkout session metadata."""

    provider: str
    order_id: str
    amount_minor: int
    currency: str
    plan_code: str


def verify_razorpay_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify Razorpay webhook HMAC-SHA256 signature."""
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_stripe_signature(payload: bytes, header: str, secret: str) -> bool:
    """Verify Stripe-Signature header HMAC-SHA256 (t=...,v1=...)."""
    if not secret or not header:
        return False
    parts: dict[str, str] = {}
    for item in header.split(","):
        if "=" in item:
            k, v = item.split("=", 1)
            parts[k.strip()] = v.strip()
    timestamp = parts.get("t", "")
    v1 = parts.get("v1", "")
    if not timestamp or not v1:
        return False
    signed = f"{timestamp}.".encode() + payload
    expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, v1)


def create_checkout_intent(plan_code: str, idempotency_key: str) -> CheckoutSession:
    """Build a checkout session strictly when PAYMENT_ENABLED=true."""
    cfg = get_settings().providers
    if not cfg.payment_enabled:
        raise FeatureDisabledError("payment")
    if plan_code not in PLANS:
        raise ValueError(f"Unknown plan '{plan_code}'.")
    plan = PLANS[plan_code]
    prefix = "order_rzp_" if cfg.payment_provider == PaymentProviderName.RAZORPAY else "cs_stripe_"
    digest = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()[:18]
    raw_amount = plan["amount_minor"]
    amount_minor = int(raw_amount) if isinstance(raw_amount, int) else 0
    return CheckoutSession(
        provider=cfg.payment_provider,
        order_id=f"{prefix}{digest}",
        amount_minor=amount_minor,
        currency=str(plan["currency"]),
        plan_code=plan_code,
    )
