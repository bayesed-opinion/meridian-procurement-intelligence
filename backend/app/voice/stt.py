"""
Meridian — Speech-to-Text Integration (T-210)
================================================
ENGINE DECISION: faster-whisper ("small", English-only), not Google Cloud
Speech-to-Text, despite the ticket spec originally calling for the latter.

Why: T-210's own cut-line test (scripts/test_stt.py) measured Google Cloud
STT's en-IN config at 79.1% average accuracy on real recordings — below the
binding 90% threshold. Before accepting that as a hard cut, we benchmarked
alternative lightweight local models on the same recordings
(scripts/test_stt_local_models.py) and found faster-whisper "small" measured
91.4% average accuracy on the same clips — clearing the threshold Google's
config didn't. Multi-language support (Hindi/Bengali) was explicitly
descoped as a product decision — Meridian doesn't need it, so there's no
language-routing layer here, just a single English engine.

Runs on GPU if available (falls back to CPU with int8 quantization
otherwise) — see _get_whisper_model(). Whatever server T-314 eventually
deploys to likely has no GPU; CPU inference will be slower than the ~2-5s
measured locally, but faster-whisper's int8 CPU path is specifically built
for this. Flag to Hiruthik if deploy-time latency becomes a problem.

transcribe_stream() is still backed by Google Cloud — faster-whisper has no
equivalent server-side streaming API, and building a rolling-buffer
pseudo-streaming pattern is real design work that's out of scope until
T-212/T-213 actually need it. This is the one place Google Cloud STT is
still used in this module.

COLD-START PITFALL (found while comparing TTS voices, not obvious from
casual testing): loading the whisper model takes ~6.3s. SILENCE_TIMEOUT_SECONDS
only budgets 10s total for load+inference, so on a cold process the first
request on a longer clip can time out — and because asyncio.wait_for()
cancels the *await*, not the underlying thread, the model keeps loading in
the background regardless. Without a lock, any request that arrives before
that background load finishes sees `_whisper_model is None` and starts a
*second* redundant load, which can cascade into several consecutive
requests silently returning empty transcripts right after a server
restart — no error raised, just wrong-looking silence. preload_model()
below exists specifically so app startup pays this cost once, before real
traffic arrives; call it from main.py's startup event.
"""

import asyncio
import logging
import threading
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

FASTER_WHISPER_MODEL_SIZE = "small"

# If nothing comes back within this window, treat it as silence rather than
# hang — this is the "timeout handling for silence" AC. Assumes the model is
# already warm (see preload_model()) — it is NOT sized to also cover a cold
# model load.
SILENCE_TIMEOUT_SECONDS = 10


@dataclass
class WordInfo:
    word: str
    start_time: float
    end_time: float


@dataclass
class TranscriptResult:
    transcript: str
    confidence: float
    words: list[WordInfo] = field(default_factory=list)
    is_final: bool = True


def _empty_result() -> TranscriptResult:
    """Shared 'nothing was said' return value — silence, timeout, or a
    request with no discernible speech should all land here, not raise."""
    return TranscriptResult(transcript="", confidence=0.0, words=[])


logger = logging.getLogger(__name__)

_whisper_model = None
_whisper_model_lock = threading.Lock()


def _get_whisper_model():
    """Lazily load and cache the faster-whisper model — loading weights on
    every call would be slow. Mirrors the singleton pattern in
    llm_client.py's get_genai_client().

    Locked so concurrent callers (e.g. two requests arriving before the
    first cold load finishes) block and share the one load instead of each
    starting their own — see the module docstring's cold-start pitfall."""
    global _whisper_model
    if _whisper_model is not None:
        return _whisper_model
    with _whisper_model_lock:
        if _whisper_model is not None:  # re-check: another thread may have won the race
            return _whisper_model
        import torch
        from faster_whisper import WhisperModel

        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
        _whisper_model = WhisperModel(FASTER_WHISPER_MODEL_SIZE, device=device,
                                       compute_type=compute_type)
    return _whisper_model


async def preload_model() -> None:
    """
    Call this once from main.py's FastAPI startup event so the ~6s cold
    load happens at boot, not on the first real voice request. Safe to call
    multiple times (idempotent — _get_whisper_model() is memoized).
    """
    try:
        await asyncio.to_thread(_get_whisper_model)
    except ImportError:
        logger.warning("Speech packages are not installed. Voice questions will not work.")


def _resample_to_16k(audio_bytes: bytes, sample_rate_hertz: int):
    """LINEAR16 PCM bytes -> float32 numpy array at 16kHz (Whisper's required rate)."""
    import numpy as np

    samples = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    if sample_rate_hertz != 16000:
        import torch
        import torchaudio
        wav_tensor = torch.from_numpy(samples).unsqueeze(0)
        samples = torchaudio.functional.resample(wav_tensor, sample_rate_hertz, 16000) \
            .squeeze(0).numpy()
    return samples


def _transcribe_sync(audio_bytes: bytes, sample_rate_hertz: int) -> TranscriptResult:
    """Blocking faster-whisper call — always run this via asyncio.to_thread,
    never awaited directly, so it doesn't block the event loop."""
    samples = _resample_to_16k(audio_bytes, sample_rate_hertz)
    model = _get_whisper_model()

    # vad_filter=True (Silero VAD) suppresses Whisper's well-known tendency
    # to hallucinate text on pure silence/noise.
    # beam_size=1 (greedy decoding) delivers ~5x faster inference on CPU with negligible accuracy drop.
    segments, _info = model.transcribe(samples, language="en", beam_size=1, vad_filter=True)
    segments = list(segments)
    if not segments:
        return _empty_result()

    text = " ".join(s.text for s in segments).strip()
    if not text:
        return _empty_result()

    words: list[WordInfo] = []
    for s in segments:
        if getattr(s, "words", None):
            for w in s.words:
                words.append(WordInfo(word=w.word, start_time=w.start, end_time=w.end))

    # faster-whisper reports avg_logprob (~[-1, 0], closer to 0 = more
    # confident) rather than a 0-1 confidence — approximate one so callers
    # get the same TranscriptResult shape regardless of engine.
    logprobs = [s.avg_logprob for s in segments if getattr(s, "avg_logprob", None) is not None]
    confidence = max(0.0, min(1.0, 1.0 + (sum(logprobs) / len(logprobs)))) if logprobs else 0.5

    return TranscriptResult(transcript=text, confidence=confidence, words=words)


async def transcribe_audio(audio_bytes: bytes, sample_rate_hertz: int = 16000) -> TranscriptResult:
    """
    Batch-transcribe a complete LINEAR16 PCM WAV clip. English only — see
    module docstring for the engine decision and why multi-language isn't
    supported here.

    sample_rate_hertz must match the actual audio (read it from the WAV
    header — phone/browser recordings are commonly 44100/48000 Hz, not
    16000). Resampled to 16kHz internally since Whisper requires it.
    """
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_transcribe_sync, audio_bytes, sample_rate_hertz),
            timeout=SILENCE_TIMEOUT_SECONDS,
        )
    except TimeoutError:
        return _empty_result()


# ─────────────────────────────────────────────────────────────────────────
# Streaming (T-213 live mic UI) — still Google Cloud STT. See module
# docstring: faster-whisper has no equivalent streaming service, and a
# rolling-buffer pseudo-streaming design is real work deferred until T-212/
# T-213 actually need it. en-IN default kept here since this path is
# untouched by the engine-swap decision above.
# ─────────────────────────────────────────────────────────────────────────

STREAMING_LANGUAGE_CODE = "en-IN"
STREAMING_MODEL = "latest_short"
# "latest_short" is Google's documented model for short queries/commands
# (<1 min) — measured noticeably better than the unconfigured default during
# T-210 testing (confidence 0.58 -> 0.85). Always pass it explicitly.


async def transcribe_stream(
    audio_chunks: AsyncIterator[bytes],
    sample_rate_hertz: int = 16000,
    language_code: str = STREAMING_LANGUAGE_CODE,
    model: str = STREAMING_MODEL,
) -> AsyncIterator[TranscriptResult]:
    """
    Stream audio in, yield interim (is_final=False) and final transcripts as
    Google returns them — for the live mic UI (T-213).

    audio_chunks: async iterator of raw LINEAR16 PCM byte chunks (e.g. from a
    websocket forwarding MediaRecorder output).
    """
    from google.cloud import speech

    client = speech.SpeechAsyncClient()
    config = speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=sample_rate_hertz,
        language_code=language_code,
        model=model,
        enable_automatic_punctuation=True,
        enable_word_time_offsets=True,
    )
    streaming_config = speech.StreamingRecognitionConfig(config=config, interim_results=True)

    async def request_generator() -> AsyncIterator["speech.StreamingRecognizeRequest"]:
        yield speech.StreamingRecognizeRequest(streaming_config=streaming_config)
        async for chunk in audio_chunks:
            yield speech.StreamingRecognizeRequest(audio_content=chunk)

    responses = await client.streaming_recognize(requests=request_generator())
    async for response in responses:
        for result in response.results:
            if not result.alternatives:
                continue
            alt = result.alternatives[0]
            yield TranscriptResult(
                transcript=alt.transcript,
                confidence=getattr(alt, "confidence", 0.0) or 0.0,
                is_final=result.is_final,
            )
