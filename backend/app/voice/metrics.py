"""Genuine monotonic latency tracking for voice turns (ZERO fabricated values)."""

import time
from dataclasses import dataclass, field


@dataclass(slots=True)
class TurnLatency:
    """Measured latencies in milliseconds; None means the stage did not execute."""

    stt_ms: float | None = None
    llm_ttft_ms: float | None = None
    tts_ttfb_ms: float | None = None
    total_ms: float | None = None


@dataclass(slots=True)
class LatencyRecorder:
    """Tracks real per-stage timestamps using time.perf_counter()."""

    _turn_start: float | None = field(default=None, init=False)
    _stt_ms: float | None = field(default=None, init=False)
    _llm_ttft_ms: float | None = field(default=None, init=False)
    _tts_ttfb_ms: float | None = field(default=None, init=False)

    def start_turn(self) -> None:
        """Begin measuring a new conversational turn."""
        self._turn_start = time.perf_counter()
        self._stt_ms = None
        self._llm_ttft_ms = None
        self._tts_ttfb_ms = None

    def record_stt(self, duration_ms: float) -> None:
        """Record measured STT duration."""
        self._stt_ms = round(max(0.0, duration_ms), 2)

    def record_llm_first_token(self, duration_ms: float) -> None:
        """Record measured LLM first-token latency."""
        if self._llm_ttft_ms is None:
            self._llm_ttft_ms = round(max(0.0, duration_ms), 2)

    def record_tts_first_audio(self, duration_ms: float) -> None:
        """Record measured TTS first-audio latency."""
        if self._tts_ttfb_ms is None:
            self._tts_ttfb_ms = round(max(0.0, duration_ms), 2)

    def finish_turn(self) -> TurnLatency:
        """Finalize and return real measured latencies."""
        total: float | None = None
        if self._turn_start is not None:
            total = round((time.perf_counter() - self._turn_start) * 1000, 2)
        return TurnLatency(
            stt_ms=self._stt_ms,
            llm_ttft_ms=self._llm_ttft_ms,
            tts_ttfb_ms=self._tts_ttfb_ms,
            total_ms=total,
        )
