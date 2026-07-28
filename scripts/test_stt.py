"""
T-210 — STT Acceptance Test (shipped engine)
===============================================
Tests the actual shipped backend/app/voice/stt.py against real recordings
in data/voice_samples/ (real human speech, not synthetic TTS round-tripping
itself). English only, matching the shipped engine's scope.

ENGINE HISTORY: Google Cloud STT (en-IN) was tried first and measured 79.1%
average accuracy on these clips — below the binding 90% cut-line. Before
accepting that as a hard cut, faster-whisper/distil-whisper/indic-whisper
were benchmarked on the same clips (scripts/test_stt_local_models.py).
faster-whisper "small" measured 91.4% average accuracy, clearing the
threshold Google's config didn't, so it's what stt.py now ships. Multi-
language (Hindi/Bengali) support was explicitly descoped as a product
decision — see scripts/test_stt_local_models.py for that comparison data,
kept as historical record of why.

Usage:
    python scripts/test_stt.py
"""

import asyncio
import re
import sys
import wave
from pathlib import Path

# Windows console defaults to cp1252 — reconfigure to be safe with any
# non-ASCII output, even though this test is English-only now.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.voice.stt import transcribe_audio  # noqa: E402

SAMPLES_DIR = ROOT / "data" / "voice_samples"

# Ground truth as reported by Antareep — used as given, not adjusted to fit results.
# Kept as a dict (not just a list) and exported for reuse by
# scripts/test_stt_local_models.py, which also tests the Hindi/Bengali/mixed
# clips that this acceptance test no longer covers.
GROUND_TRUTH = {
    "english_short.wav": {"text": None,  # blank room noise — no speech expected
                           "note": "silence/graceful-handling test, not an accuracy test"},
    "english_medium.wav": {"text": "good morning everyone, today we are testing different text "
                                    "to speech systems to compare there quality, memory and "
                                    "latency usage"},
    "english_long.wav": {"text": "Artificial intelligence has made remarkable progress in speech "
                                  "technologies over the past few years. Modern speech "
                                  "recognition and speech synthesis models can now operate "
                                  "efficiently on consumer hardware while maintaining impressive "
                                  "accuracy and naturalness. This benchmark compares several "
                                  "lightweight and multilingual speech models under identical "
                                  "conditions."},
    "hindi.wav": {"text": "नमस्ते, आज हम विभिन्न स्पीच मॉडल का परीक्षण कर रहे हैं।"},
    "bengali.wav": {"text": "সবাইকে স্বাগতম। আজ আমরা বিভিন্ন স্পিচ মডেলের কর্মক্ষমতা পরীক্ষা করছি।"},
    "mixed.wav": {"text": "hello i am antareep and today aaj amra check korte cholechi je "
                           "bibhinno bibhinno model ra speach ebong text er opor kaisa perform "
                           "karte hay check karke dekhte hay"},
}

_PUNCT_RE = re.compile(r"[.,!?;:।\"'\-]")


def normalize(text: str) -> list[str]:
    return _PUNCT_RE.sub(" ", text.lower()).split()


def word_error_rate(reference: list[str], hypothesis: list[str]) -> float:
    """Standard WER via word-level Levenshtein distance / len(reference)."""
    if not reference:
        return 0.0 if not hypothesis else 1.0
    n, m = len(reference), len(hypothesis)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if reference[i - 1] == hypothesis[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])
    return dp[n][m] / n


def read_wav(path: Path) -> tuple[bytes, int]:
    with wave.open(str(path), "rb") as w:
        return w.readframes(w.getnframes()), w.getframerate()


async def run_one(filename: str):
    audio_bytes, sample_rate = read_wav(SAMPLES_DIR / filename)
    result = await transcribe_audio(audio_bytes, sample_rate_hertz=sample_rate)
    return result, sample_rate


async def main():
    print("=" * 78)
    print("T-210 STT ACCEPTANCE TEST — shipped engine (faster-whisper small, English)")
    print("=" * 78)

    cutline_wers = []

    # --- Silence / graceful handling ---
    fname = "english_short.wav"
    print(f"\n[{fname}] — silence/graceful-handling check (not an accuracy test)")
    result, sr = await run_one(fname)
    graceful = result.transcript == "" or len(result.transcript.strip()) < 3
    print(f"  sample_rate={sr}Hz  transcript={result.transcript!r}  confidence={result.confidence:.2f}")
    print(f"  [{'OK' if graceful else 'FAIL'}] returned gracefully "
          f"({'empty/near-empty as expected' if graceful else 'unexpectedly transcribed something'})")

    # --- English clips: THE cut-line test ---
    for fname in ("english_medium.wav", "english_long.wav"):
        gt = GROUND_TRUTH[fname]
        print(f"\n[{fname}] — CUT-LINE TEST")
        result, sr = await run_one(fname)
        ref = normalize(gt["text"])
        hyp = normalize(result.transcript)
        wer = word_error_rate(ref, hyp)
        cutline_wers.append(wer)
        print(f"  expected: {gt['text']}")
        print(f"  got:      {result.transcript}")
        print(f"  confidence={result.confidence:.2f}  WER={wer:.1%}  accuracy={1 - wer:.1%}")

    # --- Verdict ---
    avg_accuracy = 1 - (sum(cutline_wers) / len(cutline_wers))
    print("\n" + "=" * 78)
    print(f"CUT-LINE VERDICT (faster-whisper small, English): {avg_accuracy:.1%} average accuracy")
    if avg_accuracy >= 0.90:
        print("PASS — >= 90% threshold met. Voice track proceeds (T-211, T-212, T-213, ...).")
    else:
        print("FAIL — below 90% threshold. Per the binding cut-line, report this to the team.")
    print("=" * 78)


if __name__ == "__main__":
    asyncio.run(main())
