#!/bin/sh
# Start the API for local development. ffmpeg and tesseract must be on the PATH.
# Set GOOGLE_APPLICATION_CREDENTIALS first if you want Gemini and speech to work.
cd "$(dirname "$0")" || exit 1
alembic upgrade head
exec uvicorn app.main:app --reload --port 8000
