"""Shared audio-file decoding for API endpoints that accept raw audio
(T-212's /voice/query, T-301's /negotiation-sim/run). Extracted here rather
than duplicated in each router -- both need exactly this, and stt.py
deliberately doesn't parse file containers itself (see its own docstring).
"""

import io

import numpy as np
import soundfile as sf
from fastapi import HTTPException


import subprocess

def decode_audio_file(content: bytes) -> tuple[bytes, int]:
    """
    Decode an uploaded/embedded audio file into raw LINEAR16 PCM bytes +
    its native sample rate.
    Uses ffmpeg to handle WebM/Opus and other formats reliably.
    """
    try:
        cmd = [
            "ffmpeg",
            "-y",
            "-i", "pipe:0",
            "-f", "s16le",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            "pipe:1"
        ]
        process = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        out, err = process.communicate(input=content)
        if process.returncode != 0:
            raise HTTPException(status_code=400, detail=f"FFmpeg failed: {err.decode('utf-8')}")
        return out, 16000
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise exc
        raise HTTPException(status_code=400, detail=f"Could not decode audio: {exc}")
