"""
T-210/T-315 — Local/Offline STT Model Comparison
===================================================
Exploratory benchmark, NOT part of the shipped app. Compares candidate
lightweight local STT models against the same real recordings and WER
metric used for the Google Cloud STT baseline (scripts/test_stt.py:
79.1% en-IN / 100% hi-IN / 100% bn-IN), to inform T-315 (faster-whisper
offline fallback) and answer "is any of these good enough to use if the
cloud API is unreachable."

Runs on GPU (CUDA) if available — this machine has a GTX 1650 4GB.

Models tested (all deliberately small/lightweight, matching the 4GB VRAM
budget — NOT the largest checkpoint of each project):
  - faster-whisper (small, CTranslate2/GPU)      -> tested on all 3 languages
  - distil-whisper (distil-small.en)              -> English only (project scope)
  - indic-whisper (vasista22/whisper-hindi-small) -> Hindi only (project scope,
    no Bengali release from this project)
  - indic-conformer (ai4bharat/indic-conformer-600m-multilingual) -> Hindi + Bengali

Usage:
    python scripts/test_stt_local_models.py
"""

import sys
import time
import wave
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = ROOT / "data" / "voice_samples"
sys.path.insert(0, str(ROOT / "scripts"))

from test_stt import GROUND_TRUTH, normalize, word_error_rate  # noqa: E402

import torch  # noqa: E402

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Device: {DEVICE}" + (f" ({torch.cuda.get_device_name(0)})" if DEVICE == "cuda" else ""))

RESULTS: list[dict] = []


def record(model_name: str, filename: str, hypothesis: str, elapsed: float):
    gt = GROUND_TRUTH[filename]
    if gt["text"] is None:
        RESULTS.append({"model": model_name, "file": filename, "wer": None, "elapsed": elapsed,
                         "note": "silence test"})
        return
    ref = normalize(gt["text"])
    hyp = normalize(hypothesis)
    wer = word_error_rate(ref, hyp)
    RESULTS.append({"model": model_name, "file": filename, "wer": wer, "elapsed": elapsed})
    print(f"  [{filename}] WER={wer:.1%} accuracy={1 - wer:.1%} ({elapsed:.1f}s)")
    print(f"    expected: {gt['text']}")
    print(f"    got:      {hypothesis}")


def load_wav_16k(path: Path):
    """
    Returns samples as float32 numpy array in [-1,1], resampled to 16000 Hz.

    All our WAV files are 48000/22050 Hz, but Whisper-family models require
    exactly 16000 Hz input. The high-level transformers `pipeline()` silently
    mishandles a raw array at the wrong rate (returns empty/garbage output
    instead of erroring) — always resample explicitly before calling it.
    """
    import numpy as np
    import torchaudio
    with wave.open(str(path), "rb") as w:
        sr = w.getframerate()
        raw = w.readframes(w.getnframes())
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if sr != 16000:
        wav_tensor = torch.from_numpy(samples).unsqueeze(0)
        samples = torchaudio.functional.resample(wav_tensor, sr, 16000).squeeze(0).numpy()
    return samples, 16000


# ─────────────────────────────────────────────────────────────────────────
def run_faster_whisper():
    print("\n" + "=" * 78)
    print("faster-whisper (small, CTranslate2)")
    print("=" * 78)
    from faster_whisper import WhisperModel

    compute_type = "float16" if DEVICE == "cuda" else "int8"
    model = WhisperModel("small", device=DEVICE, compute_type=compute_type)

    lang_map = {"english_short.wav": "en", "english_medium.wav": "en", "english_long.wav": "en",
                "hindi.wav": "hi", "bengali.wav": "bn", "mixed.wav": "en"}
    for fname, lang in lang_map.items():
        t0 = time.time()
        segments, _info = model.transcribe(str(SAMPLES_DIR / fname), language=lang, beam_size=5)
        text = " ".join(s.text for s in segments).strip()
        record("faster-whisper-small", fname, text, time.time() - t0)
    del model
    torch.cuda.empty_cache() if DEVICE == "cuda" else None


def run_distil_whisper():
    print("\n" + "=" * 78)
    print("distil-whisper (distil-small.en) — English only")
    print("=" * 78)
    from transformers import pipeline

    # float32 throughout — fp16 caused a dtype mismatch between the loaded
    # weights and processor output on this GPU/transformers combination.
    pipe = pipeline("automatic-speech-recognition", model="distil-whisper/distil-small.en",
                     device=0 if DEVICE == "cuda" else -1, dtype=torch.float32)

    for fname in ("english_short.wav", "english_medium.wav", "english_long.wav"):
        samples, sr = load_wav_16k(SAMPLES_DIR / fname)
        t0 = time.time()
        out = pipe({"raw": samples, "sampling_rate": sr})
        record("distil-whisper-small.en", fname, out["text"].strip(), time.time() - t0)
    del pipe
    torch.cuda.empty_cache() if DEVICE == "cuda" else None


def run_indic_whisper():
    print("\n" + "=" * 78)
    print("indic-whisper (vasista22/whisper-hindi-small) — Hindi only")
    print("=" * 78)
    from transformers import pipeline

    pipe = pipeline("automatic-speech-recognition", model="vasista22/whisper-hindi-small",
                     device=0 if DEVICE == "cuda" else -1, dtype=torch.float32)
    # This checkpoint's saved generation_config predates the installed
    # transformers version's stricter `language=` kwarg validation (same root
    # cause as HF issue #25084) — it's a single-language fine-tune anyway, so
    # just don't pass a language hint rather than fight the outdated config.
    pipe.model.generation_config.forced_decoder_ids = None

    samples, sr = load_wav_16k(SAMPLES_DIR / "hindi.wav")
    t0 = time.time()
    out = pipe({"raw": samples, "sampling_rate": sr})
    record("indic-whisper-hindi-small", "hindi.wav", out["text"].strip(), time.time() - t0)
    del pipe
    torch.cuda.empty_cache() if DEVICE == "cuda" else None


def run_indic_conformer():
    print("\n" + "=" * 78)
    print("indic-conformer (ai4bharat/indic-conformer-600m-multilingual) — Hindi + Bengali")
    print("=" * 78)
    import torchaudio
    from transformers import AutoModel

    model = AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual",
                                       trust_remote_code=True)
    model = model.to(DEVICE)

    for fname, lang_code in (("hindi.wav", "hi"), ("bengali.wav", "bn")):
        wav, sr = torchaudio.load(str(SAMPLES_DIR / fname))
        if sr != 16000:
            wav = torchaudio.functional.resample(wav, sr, 16000)
        wav = wav.to(DEVICE)
        t0 = time.time()
        text = model(wav, lang_code, "ctc")
        record("indic-conformer-600m", fname, str(text).strip(), time.time() - t0)
    del model
    torch.cuda.empty_cache() if DEVICE == "cuda" else None


def main():
    for name, fn in [("faster-whisper", run_faster_whisper),
                      ("distil-whisper", run_distil_whisper),
                      ("indic-whisper", run_indic_whisper),
                      ("indic-conformer", run_indic_conformer)]:
        try:
            fn()
        except Exception as e:
            print(f"\n[{name}] FAILED: {type(e).__name__}: {e}")
            RESULTS.append({"model": name, "file": "*", "wer": None, "elapsed": 0,
                             "note": f"FAILED: {e}"})

    print("\n" + "=" * 78)
    print("SUMMARY (accuracy = 1 - WER; cloud baseline was 79.1% en-IN / 100% hi-IN / 100% bn-IN)")
    print("=" * 78)
    by_model: dict[str, list] = {}
    for r in RESULTS:
        by_model.setdefault(r["model"], []).append(r)
    for model_name, rows in by_model.items():
        print(f"\n{model_name}:")
        for r in rows:
            if r.get("note") and r["wer"] is None:
                print(f"  {r['file']:<22} {r['note']}")
            else:
                print(f"  {r['file']:<22} accuracy={1 - r['wer']:.1%}  ({r['elapsed']:.1f}s)")


if __name__ == "__main__":
    main()
