"""Shared audio-file decoding for API endpoints that accept raw audio
(T-212's /voice/query, T-301's /negotiation-sim/run). Extracted here rather
than duplicated in each router -- both need exactly this, and stt.py
deliberately doesn't parse file containers itself (see its own docstring).
"""

import io

import numpy as np
import soundfile as sf
from fastapi import HTTPException


def decode_audio_file(content: bytes) -> tuple[bytes, int]:
    """
    Decode an uploaded/embedded audio file into raw LINEAR16 PCM bytes +
    its native sample rate -- stt.transcribe_audio() takes raw PCM + an
    explicit rate, it doesn't parse file containers itself.

    Uses soundfile/libsndfile, which reliably handles WAV (what every test
    in this codebase, and a browser MediaRecorder configured for audio/wav,
    produces). It does NOT reliably handle WebM/Opus, which is
    MediaRecorder's default in most browsers if not configured otherwise --
    T-213 (mic UI, not yet built) needs to either request audio/wav
    explicitly or this function needs a real container decoder added later.
    Flagging now rather than silently assuming the happy path.
    """
    try:
        data, sr = sf.read(io.BytesIO(content), dtype="int16")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not decode audio: {exc}")
    if data.ndim > 1:
        data = data[:, 0]
    return data.astype(np.int16).tobytes(), sr
