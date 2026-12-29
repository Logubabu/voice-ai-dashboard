"""Pipecat-ready real-time voice session pipeline with streaming, barge-in, and RAG context."""

import asyncio
import importlib.util
import time
from collections.abc import AsyncIterator, Callable, Coroutine
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ConversationStatus
from app.models.agent import Agent, AgentConfiguration
from app.models.conversation import Conversation, ConversationMessage
from app.providers.llm.providers import build_llm_provider
from app.providers.search.providers import build_search_provider
from app.providers.stt.providers import build_stt_provider
from app.providers.tts.providers import build_tts_provider
from app.rag.service import search_knowledge_bases
from app.voice.metrics import LatencyRecorder
from app.voice.pronunciation import apply_pronunciation_rules


def is_pipecat_installed() -> bool:
    """Report whether the optional Pipecat runtime library is installed."""
    return importlib.util.find_spec("pipecat") is not None


class VoiceSessionManager:
    """Tracks active real-time voice sessions for clean barge-in cancellation and isolation."""

    def __init__(self) -> None:
        self._cancel_events: dict[str, asyncio.Event] = {}

    def register(self, session_id: str) -> asyncio.Event:
        """Register or reset cancellation event for a session."""
        event = asyncio.Event()
        self._cancel_events[session_id] = event
        return event

    def interrupt(self, session_id: str) -> bool:
        """Signal active LLM/TTS turn interruption (barge-in)."""
        event = self._cancel_events.get(session_id)
        if event is None:
            return False
        event.set()
        return True

    def reset_interrupt(self, session_id: str) -> asyncio.Event:
        """Clear interrupt flag before starting the next turn."""
        event = asyncio.Event()
        self._cancel_events[session_id] = event
        return event

    def remove(self, session_id: str) -> None:
        """Clean up session state on disconnect."""
        self._cancel_events.pop(session_id, None)

    @property
    def active_count(self) -> int:
        """Number of concurrently tracked sessions."""
        return len(self._cancel_events)


voice_sessions = VoiceSessionManager()


class VoicePipelineRunner:
    """Orchestrates: STT -> Context (History + KB RAG + Search) -> Streaming LLM -> TTS."""

    def __init__(
        self,
        session: AsyncSession,
        agent: Agent,
        config: AgentConfiguration,
        conversation: Conversation,
    ) -> None:
        self.session = session
        self.agent = agent
        self.config = config
        self.conversation = conversation
        self.history: list[dict[str, str]] = []

    async def process_turn(
        self,
        *,
        user_text: str | None = None,
        audio_bytes: bytes | None = None,
        emit: Callable[[dict[str, Any]], Coroutine[Any, Any, None]],
        cancel_event: asyncio.Event,
    ) -> dict[str, Any]:
        """Run a real streaming voice turn supporting barge-in interruption."""
        recorder = LatencyRecorder()
        recorder.start_turn()
        citations: list[dict[str, Any]] = []
        tool_events: list[dict[str, Any]] = []

        transcript = (user_text or "").strip()
        if audio_bytes:
            stt_start = time.perf_counter()
            stt = build_stt_provider(self.config.stt_provider)
            transcript = await stt.transcribe(audio_bytes, language=self.agent.language)
            recorder.record_stt((time.perf_counter() - stt_start) * 1000)
            await emit({"type": "transcript", "role": "user", "text": transcript})

        if not transcript:
            return {"status": "empty", "text": ""}

        # Persist user message
        user_msg = ConversationMessage(
            conversation_id=self.conversation.id,
            role="user",
            content=transcript,
        )
        self.session.add(user_msg)
        await self.session.flush()

        # Priority 1: Conversation context; 2: Knowledge Base; 3: Web search if enabled
        system_sections = [self.config.system_prompt]
        if self.config.conversation_rules:
            system_sections.append(f"Rules:\n{self.config.conversation_rules}")

        if self.config.knowledge_base_ids:
            kb_hits = await search_knowledge_bases(
                self.session,
                organization_id=self.agent.organization_id,
                knowledge_base_ids=list(self.config.knowledge_base_ids),
                query=transcript,
                top_k=4,
            )
            if kb_hits:
                citations.extend(kb_hits)
                kb_context = "\n".join(f"[{h['filename']}] {h['content']}" for h in kb_hits)
                system_sections.append(f"Knowledge Base Context:\n{kb_context}")
                tool_events.append({"tool": "knowledge_search", "hits": len(kb_hits)})

        if self.config.enable_web_search and not citations:
            search_provider = build_search_provider()
            try:
                web_hits = await search_provider.search(transcript, max_results=3)
                if web_hits:
                    web_context = "\n".join(f"- {h['title']}: {h['snippet']}" for h in web_hits)
                    system_sections.append(f"Web Search Context:\n{web_context}")
                    tool_events.append({"tool": "web_search", "hits": len(web_hits)})
            except Exception as exc:
                tool_events.append({"tool": "web_search", "error": type(exc).__name__})

        messages: list[dict[str, str]] = [
            {"role": "system", "content": "\n\n".join(system_sections)},
            *self.history[-10:],
            {"role": "user", "content": transcript},
        ]

        llm = build_llm_provider(self.config.llm_provider)
        llm_start = time.perf_counter()
        chunks: list[str] = []
        interrupted = False

        try:
            stream_iter: AsyncIterator[str] = llm.stream(
                messages,
                model=self.config.llm_model,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
            )
            async for token in stream_iter:
                if cancel_event.is_set():
                    interrupted = True
                    await emit({"type": "interrupted", "message": "Response cancelled by user."})
                    break
                recorder.record_llm_first_token((time.perf_counter() - llm_start) * 1000)
                formatted = apply_pronunciation_rules(token, list(self.config.pronunciation_rules))
                chunks.append(formatted)
                await emit({"type": "assistant_delta", "text": formatted})
        except Exception as exc:
            error_text = f"LLM provider '{llm.name}' unavailable: {exc}"
            await emit({"type": "error", "message": error_text})
            self.conversation.error_message = error_text[:500]
            self.conversation.status = ConversationStatus.FAILED
            await self.session.commit()
            return {"status": "error", "error": error_text}

        full_text = "".join(chunks).strip()

        # Optional real TTS synthesis when voice output is requested and not interrupted
        tts_available = False
        if full_text and not interrupted and audio_bytes is not None:
            tts = build_tts_provider(self.config.tts_provider)
            try:
                tts_start = time.perf_counter()
                audio_out = await tts.synthesize(
                    full_text, voice_id=self.config.voice_id, speed=self.config.speech_speed
                )
                recorder.record_tts_first_audio((time.perf_counter() - tts_start) * 1000)
                tts_available = True
                import base64

                await emit(
                    {
                        "type": "audio",
                        "format": "wav",
                        "data_base64": base64.b64encode(audio_out).decode("ascii"),
                    }
                )
            except Exception as exc:
                await emit({"type": "warning", "message": f"TTS unavailable: {exc}"})

        latency = recorder.finish_turn()
        self.history.append({"role": "user", "content": transcript})
        if full_text:
            self.history.append({"role": "assistant", "content": full_text})

        assistant_msg = ConversationMessage(
            conversation_id=self.conversation.id,
            role="assistant",
            content=full_text,
            is_interrupted=interrupted,
            stt_latency_ms=latency.stt_ms,
            llm_ttft_ms=latency.llm_ttft_ms,
            tts_ttfb_ms=latency.tts_ttfb_ms,
            total_latency_ms=latency.total_ms,
            citations=citations,
            tool_calls=tool_events,
        )
        self.session.add(assistant_msg)
        self.conversation.llm_provider = llm.name
        self.conversation.stt_provider = self.config.stt_provider
        self.conversation.tts_provider = self.config.tts_provider
        if latency.stt_ms is not None:
            self.conversation.avg_stt_latency_ms = latency.stt_ms
        if latency.llm_ttft_ms is not None:
            self.conversation.avg_llm_ttft_ms = latency.llm_ttft_ms
        if latency.tts_ttfb_ms is not None:
            self.conversation.avg_tts_ttfb_ms = latency.tts_ttfb_ms
        if latency.total_ms is not None:
            self.conversation.avg_total_latency_ms = latency.total_ms
        await self.session.commit()

        await emit(
            {
                "type": "turn_complete",
                "text": full_text,
                "interrupted": interrupted,
                "tts_audio_sent": tts_available,
                "citations": citations,
                "tool_calls": tool_events,
                "latency": {
                    "stt_ms": latency.stt_ms,
                    "llm_ttft_ms": latency.llm_ttft_ms,
                    "tts_ttfb_ms": latency.tts_ttfb_ms,
                    "total_ms": latency.total_ms,
                },
            }
        )
        return {
            "status": "interrupted" if interrupted else "completed",
            "text": full_text,
            "citations": citations,
            "tool_calls": tool_events,
            "latency": {
                "stt_ms": latency.stt_ms,
                "llm_ttft_ms": latency.llm_ttft_ms,
                "tts_ttfb_ms": latency.tts_ttfb_ms,
                "total_ms": latency.total_ms,
            },
        }
