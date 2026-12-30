"""
Meridian — Text-to-Speech Integration (T-211 / Ultra-Low Latency Upgrade)
========================================================================
High-performance Google Cloud TTS integration with:
1. Low-latency neural voice (en-IN-Neural2-B / en-IN-Neural2-A / en-IN-Wavenet-D)
2. In-memory LRU response audio cache for sub-millisecond repeated responses
3. Resilient fallback cascade across multiple voice models
4. Graceful timeout handling (up to 15s) with fallback
"""

import asyncio
import hashlib
import logging

logger = logging.getLogger(__name__)

# High naturalness, ~0.8s latency (vs 5s+ for experimental Chirp3)
DEFAULT_VOICE_NAME = "en-IN-Neural2-B"
DEFAULT_LANGUAGE_CODE = "en-IN"

FALLBACK_VOICES = [
    ("en-IN-Neural2-B", "en-IN"),
    ("en-IN-Neural2-A", "en-IN"),
    ("en-IN-Wavenet-D", "en-IN"),
    ("en-US-Neural2-F", "en-US"),
    ("en-IN-Chirp3-HD-Charon", "en-IN"),
]

SYNTH_TIMEOUT_SECONDS = 15

# In-memory LRU cache: sha256(text + voice_name) -> mp3 bytes
_AUDIO_CACHE: dict[str, bytes] = {}
_MAX_CACHE_SIZE = 256

_client = None


async def _get_fresh_token() -> str:
    """Fetch a fresh OAuth2 access token asynchronously using the ADC refresh_token.
    Falls back to google.auth if no refresh_token file is available."""
    import json
    import os

    import httpx
    adc_path = os.path.expanduser("~/.config/gcloud/application_default_credentials.json")
    if os.path.exists(adc_path):
        try:
            d = json.load(open(adc_path))
            if d.get("type") == "authorized_user":
                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        "https://oauth2.googleapis.com/token",
                        data={
                            "grant_type": "refresh_token",
                            "client_id": d["client_id"],
                            "client_secret": d["client_secret"],
                            "refresh_token": d["refresh_token"],
                        },
                        timeout=10.0,
                    )
                    resp.raise_for_status()
                    return resp.json()["access_token"]
        except Exception as e:
            logger.warning("Direct token refresh failed: %s", e)
    # Fallback: use google.auth (blocking, but rarely hit)
    import google.auth
    import google.auth.transport.requests
    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    creds.refresh(google.auth.transport.requests.Request())
    return creds.token


async def _get_client():
    """Lazily construct and cache the TTS client.
    Uses REST transport with a pre-fetched token to bypass async google-auth hangs."""
    global _client
    if _client is None:
        import os

        from google.cloud import texttospeech
        from google.oauth2.credentials import Credentials

        # If GOOGLE_APPLICATION_CREDENTIALS points to a missing file, remove it
        # so we fall back to ADC (gcloud auth application-default login).
        cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
        if cred_path and not os.path.exists(cred_path):
            logger.warning(
                "GOOGLE_APPLICATION_CREDENTIALS points to missing file %r — "
                "falling back to Application Default Credentials.",
                cred_path,
            )
            os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)

        try:
            token = await _get_fresh_token()
            creds = Credentials(token=token, quota_project_id="meridian-hackathon-2026")
            _client = texttospeech.TextToSpeechAsyncClient(
                credentials=creds
            )
            logger.info("TTS client initialized with pre-fetched OAuth2 token.")
        except Exception as e:
            logger.warning("Pre-fetch token failed (%s), falling back to default client.", e)
            _client = texttospeech.TextToSpeechAsyncClient()
    return _client


def _compute_cache_key(text: str, voice_name: str) -> str:
    key_src = f"{voice_name}:{text.strip()}"
    return hashlib.sha256(key_src.encode("utf-8")).hexdigest()


async def synthesize_speech(
    text: str,
    voice_name: str = DEFAULT_VOICE_NAME,
    cache_key: str | None = None,
) -> bytes:
    """
    Synthesize `text` to MP3 audio bytes via Google Cloud TTS with in-memory caching
    and multi-voice fallback for resilient, ultra-fast responses.
    """
    cleaned_text = text.strip()
    if not cleaned_text:
        return b""

    # 1. Check in-memory cache
    cache_id = _compute_cache_key(cleaned_text, voice_name)
    if cache_id in _AUDIO_CACHE:
        logger.debug("TTS Cache HIT for: %s", cleaned_text[:30])
        return _AUDIO_CACHE[cache_id]

    from google.cloud import texttospeech

    client = await _get_client()
    synthesis_input = texttospeech.SynthesisInput(text=cleaned_text)
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3,
        speaking_rate=1.05,  # Crisp, confident briefing cadence
    )

    # Voices to try in order
    voices_to_try = [(voice_name, DEFAULT_LANGUAGE_CODE)]
    for v_name, l_code in FALLBACK_VOICES:
        if (v_name, l_code) not in voices_to_try:
            voices_to_try.append((v_name, l_code))

    last_error = None
    for v_name, l_code in voices_to_try:
        voice = texttospeech.VoiceSelectionParams(language_code=l_code, name=v_name)
        try:
            response = await asyncio.wait_for(
                client.synthesize_speech(
                    input=synthesis_input,
                    voice=voice,
                    audio_config=audio_config,
                ),
                timeout=SYNTH_TIMEOUT_SECONDS,
            )
            audio_bytes = response.audio_content
            if audio_bytes:
                # Store in memory cache
                if len(_AUDIO_CACHE) >= _MAX_CACHE_SIZE:
                    # Evict oldest entry
                    first_k = next(iter(_AUDIO_CACHE))
                    del _AUDIO_CACHE[first_k]
                _AUDIO_CACHE[cache_id] = audio_bytes
                return audio_bytes
        except Exception as e:
            logger.warning("TTS failed with voice %s (%s): %s. Trying fallback...", v_name, l_code, e)
            last_error = e

    if last_error:
        raise last_error
    return b""
