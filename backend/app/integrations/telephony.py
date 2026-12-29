"""Optional telephony adapter boundary (Twilio / Plivo / Vonage / FreeSWITCH SIP)."""

from dataclasses import dataclass


@dataclass(slots=True)
class TelephonyAdapterInfo:
    """Metadata describing an optional PSTN / SIP telephony connector."""

    provider: str
    is_open_source: bool
    configured: bool
    notes: str


def list_telephony_adapters() -> list[TelephonyAdapterInfo]:
    """Return available optional telephony adapters preserved from legacy repo audit."""
    return [
        TelephonyAdapterInfo(
            provider="freeswitch",
            is_open_source=True,
            configured=False,
            notes=(
                "Self-hosted SIP/ESL bridge (MPL-1.1). Preserves legacy mod_audio_stream contract."
            ),
        ),
        TelephonyAdapterInfo(
            provider="twilio",
            is_open_source=False,
            configured=False,
            notes="Optional external PSTN carrier; disabled by default.",
        ),
        TelephonyAdapterInfo(
            provider="plivo",
            is_open_source=False,
            configured=False,
            notes="Optional external PSTN carrier; disabled by default.",
        ),
        TelephonyAdapterInfo(
            provider="vonage",
            is_open_source=False,
            configured=False,
            notes="Optional external PSTN carrier; disabled by default.",
        ),
    ]
