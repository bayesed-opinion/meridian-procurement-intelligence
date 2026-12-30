"""Size limits for files sent to the API."""

from fastapi import HTTPException, UploadFile

MAX_CONTRACT_BYTES = 20 * 1024 * 1024
MAX_AUDIO_BYTES = 10 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024


def too_large(limit: int) -> HTTPException:
    return HTTPException(status_code=413, detail=f"File is larger than {limit // (1024 * 1024)} MB")


async def read_limited(file: UploadFile, limit: int) -> bytes:
    """Read an upload, stopping as soon as it passes the limit."""
    parts, size = [], 0
    while chunk := await file.read(CHUNK_BYTES):
        size += len(chunk)
        if size > limit:
            raise too_large(limit)
        parts.append(chunk)
    return b"".join(parts)


def require_audio(file: UploadFile) -> None:
    """Browsers label recordings audio/* or, for some WebM files, video/webm."""
    kind = (file.content_type or "").split(";")[0].strip().lower()
    if not (kind.startswith("audio/") or kind == "video/webm"):
        raise HTTPException(status_code=415, detail="The recording must be an audio file")
