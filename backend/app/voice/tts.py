"""
Meridian — Text-to-Speech Integration (T-211)
================================================
ENGINE DECISION: Google Cloud TTS, voice en-IN-Chirp3-HD-Charon — not a
local model, unlike T-210's STT decision. Latency, not quality, was the
deciding factor.

The ticket spec named en-IN-Wavenet-D/C as the candidates to compare, but
Google has since shipped newer voice families (Neural2, Chirp3-HD) a
generation ahead of Wavenet in naturalness. Two local candidates (kokoro,
piper) were also benchmarked (scripts/test_tts_voices.py) — all 9
candidates were judged fully intelligible/accurate by ear (Antareep
listened to all of them), so the real decision came down to naturalness vs.
latency:

  - kokoro (af_heart) sounded the most natural of everything tested, but
    measured ~0.43x realtime on CPU (the actual deploy target has no GPU —
    see T-210's stt.py for why that matters here too): ~2.7s for a short
    2-sentence response, ~5.8s for a 4-sentence briefing. Fine for
    pre-cacheable content (T-302/T-309), but T-212 is live voice Q&A —
    users wait for that audio in the moment, so a multi-second lag there is
    a real interaction cost, not a rounding error.
  - Splitting engines by use case (kokoro for pre-cached, Google for live)
    was considered and rejected — one engine everywhere was an explicit
    product decision, not an oversight.
  - Chirp3-HD-Charon measured 1.10s / 1.77s for the same two sentences —
    under the 2s AC in both cases — so it's the single engine shipped for
    all TTS in this codebase, live or cached.

synthesize_speech() is pure synthesis — it does not read or write
demo_cache itself. Callers (T-302 dashboard briefing, T-212 voice query
responses, T-309 pre-caching) own the caching policy: check demo_cache
first, call this function on a miss, store the result. cache_key is
accepted and passed through only as a hint for callers/logging, not used
internally.
"""

import asyncio

DEFAULT_VOICE_NAME = "en-IN-Chirp3-HD-Charon"
DEFAULT_LANGUAGE_CODE = "en-IN"

SYNTH_TIMEOUT_SECONDS = 8

_client = None


def _get_client():
    """Lazily construct and cache the TTS client (same singleton pattern as
    llm_client.py / stt.py's whisper model)."""
    global _client
    if _client is None:
        from google.cloud import texttospeech
        _client = texttospeech.TextToSpeechAsyncClient()
    return _client


async def synthesize_speech(text: str, voice_name: str = DEFAULT_VOICE_NAME,
                             cache_key: str | None = None) -> bytes:
    """
    Synthesize `text` to MP3 audio bytes via Google Cloud TTS.

    voice_name: any valid Google Cloud TTS voice for DEFAULT_LANGUAGE_CODE
    (see scripts/test_tts_voices.py to list/compare options). Defaults to
    the voice that won the T-211 comparison.

    cache_key: NOT used internally — see module docstring. Accepted so
    callers have one consistent call signature whether or not they're about
    to cache the result.

    Raises asyncio.TimeoutError if Google doesn't respond within
    SYNTH_TIMEOUT_SECONDS — callers should treat that the same as any other
    LLM/API failure in this codebase (retry once, then fall back).
    """
    from google.cloud import texttospeech

    client = _get_client()
    synthesis_input = texttospeech.SynthesisInput(text=text)
    voice = texttospeech.VoiceSelectionParams(
        language_code=DEFAULT_LANGUAGE_CODE, name=voice_name
    )
    audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)

    response = await asyncio.wait_for(
        client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config),
        timeout=SYNTH_TIMEOUT_SECONDS,
    )
    return response.audio_content
