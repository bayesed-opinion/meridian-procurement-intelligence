"""
T-211 — TTS Voice Comparison
==============================
Compares Google Cloud TTS voices (Wavenet, per the original ticket spec,
plus Neural2/Chirp3-HD — newer families Google has shipped since) against
local candidates (piper). kokoro was scoped out — its phonemizer dependency
(misaki) doesn't support Python 3.14, which this environment runs.

Two things are measured automatically:
  - latency (ticket AC: <2s)
  - round-trip intelligibility: synthesize known text, transcribe it back
    with our own shipped STT (faster-whisper, T-210), compute WER against
    the original text. This catches genuinely broken/garbled output, but
    it is NOT a naturalness/pleasantness score — that's what the saved
    audio files are for. Listen to them before picking a default.

Output audio files are written to --out-dir for manual listening — this
script does not declare a winner, it just gathers evidence.

Usage:
    python scripts/test_tts_voices.py --out-dir <path>
"""

import argparse
import asyncio
import sys
import time
import wave
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))

from test_stt import normalize, word_error_rate  # noqa: E402

from app.voice.stt import transcribe_audio  # noqa: E402
from app.voice.tts import synthesize_speech  # noqa: E402

TEST_SENTENCES = {
    "short": "This contract has three high-risk clauses. The most critical is an "
             "uncapped liability provision.",
    "briefing": "Good morning. Three purchase orders need attention today. BuildCorp "
                "shows an eighty-seven percent risk score, driven by a late delivery "
                "pattern and an uncapped liability clause in the signed contract.",
}

GOOGLE_VOICES = [
    "en-IN-Wavenet-D",       # ticket spec, male
    "en-IN-Wavenet-C",       # ticket spec, female
    "en-IN-Neural2-D",       # mid-tier, male
    "en-IN-Chirp3-HD-Charon",  # newest HD family, male
    "en-IN-Chirp3-HD-Kore",    # newest HD family, female
]

PIPER_VOICES: dict[str, tuple[Path, Path]] = {}  # filled in main() from --piper-dir


def mp3_to_wav_bytes(mp3_bytes: bytes) -> tuple[bytes, int]:
    """Decode MP3 to PCM via pydub/ffmpeg-free path using audioread is overkill —
    Google always returns MP3; for the STT round-trip we need LINEAR16. Use
    soundfile (libsndfile) which can read MP3 directly on recent builds."""
    import io

    import numpy as np
    import soundfile as sf
    data, sr = sf.read(io.BytesIO(mp3_bytes), dtype="int16")
    if data.ndim > 1:
        data = data[:, 0]
    return data.astype(np.int16).tobytes(), sr


async def measure_google(voice_name: str, label: str, text: str, out_dir: Path) -> dict:
    t0 = time.time()
    try:
        audio_bytes = await synthesize_speech(text, voice_name=voice_name)
    except Exception as e:
        return {"voice": voice_name, "label": label, "error": str(e)}
    elapsed = time.time() - t0

    out_path = out_dir / f"google_{voice_name}_{label}.mp3"
    out_path.write_bytes(audio_bytes)

    pcm_bytes, sr = mp3_to_wav_bytes(audio_bytes)
    result = await transcribe_audio(pcm_bytes, sample_rate_hertz=sr)
    wer = word_error_rate(normalize(text), normalize(result.transcript))

    return {"voice": voice_name, "label": label, "elapsed": elapsed, "wer": wer,
            "roundtrip": result.transcript, "file": str(out_path)}


def synth_piper(model_path: Path, config_path: Path, text: str) -> tuple[bytes, int]:
    import wave as wave_mod
    from io import BytesIO

    from piper import PiperVoice

    voice = PiperVoice.load(str(model_path), config_path=str(config_path))
    buf = BytesIO()
    with wave_mod.open(buf, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
    buf.seek(0)
    with wave_mod.open(buf, "rb") as w:
        return w.readframes(w.getnframes()), w.getframerate()


async def measure_piper(name: str, model_path: Path, config_path: Path, label: str,
                         text: str, out_dir: Path) -> dict:
    t0 = time.time()
    try:
        pcm_bytes, sr = await asyncio.to_thread(synth_piper, model_path, config_path, text)
    except Exception as e:
        return {"voice": name, "label": label, "error": str(e)}
    elapsed = time.time() - t0

    out_path = out_dir / f"piper_{name}_{label}.wav"
    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm_bytes)

    result = await transcribe_audio(pcm_bytes, sample_rate_hertz=sr)
    wer = word_error_rate(normalize(text), normalize(result.transcript))

    return {"voice": name, "label": label, "elapsed": elapsed, "wer": wer,
            "roundtrip": result.transcript, "file": str(out_path)}


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", required=True, help="Directory to write sample audio to")
    parser.add_argument("--piper-dir", required=True,
                         help="Directory containing downloaded piper .onnx/.onnx.json voice files")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    piper_dir = Path(args.piper_dir)

    piper_voices = {
        "en_US-lessac-medium": (piper_dir / "en/en_US/lessac/medium/en_US-lessac-medium.onnx",
                                 piper_dir / "en/en_US/lessac/medium/en_US-lessac-medium.onnx.json"),
        "en_GB-alan-medium": (piper_dir / "en/en_GB/alan/medium/en_GB-alan-medium.onnx",
                               piper_dir / "en/en_GB/alan/medium/en_GB-alan-medium.onnx.json"),
    }

    results = []
    for label, text in TEST_SENTENCES.items():
        print(f"\n{'=' * 78}\nSentence [{label}]: {text}\n{'=' * 78}")

        for voice_name in GOOGLE_VOICES:
            r = await measure_google(voice_name, label, text, out_dir)
            results.append(r)
            if "error" in r:
                print(f"  [google:{voice_name}] ERROR: {r['error']}")
            else:
                print(f"  [google:{voice_name}] {r['elapsed']:.2f}s  WER={r['wer']:.1%}  "
                      f"-> {r['file']}")

        for name, (model_path, config_path) in piper_voices.items():
            r = await measure_piper(name, model_path, config_path, label, text, out_dir)
            results.append(r)
            if "error" in r:
                print(f"  [piper:{name}] ERROR: {r['error']}")
            else:
                print(f"  [piper:{name}] {r['elapsed']:.2f}s  WER={r['wer']:.1%}  -> {r['file']}")

    print(f"\n{'=' * 78}\nSUMMARY (latency AC: <2s; WER is an intelligibility proxy, "
          f"NOT a naturalness score)\n{'=' * 78}")
    for r in results:
        if "error" in r:
            print(f"  {r['label']:<10} {r['voice']:<26} FAILED: {r['error']}")
        else:
            lat_flag = "OK" if r["elapsed"] < 2.0 else "SLOW"
            print(f"  {r['label']:<10} {r['voice']:<26} {r['elapsed']:.2f}s [{lat_flag}]  "
                  f"WER={r['wer']:.1%}")

    print(f"\nAll audio files written to: {out_dir}")
    print("Listen to these before picking a default — WER only catches broken output, "
          "not which voice sounds best.")


if __name__ == "__main__":
    asyncio.run(main())
