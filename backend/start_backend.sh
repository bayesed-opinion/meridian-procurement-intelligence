#!/bin/bash
# Local dev startup script. GOOGLE_APPLICATION_CREDENTIALS is deliberately
# NOT in .env (see .env's own comment) so it must be exported here; ffmpeg
# and tesseract are real installed binaries on this machine but aren't on
# the default PATH a fresh shell gets, so every required external tool this
# process needs is pinned explicitly below instead of relying on whatever
# happened to be on PATH at the time -- three separate real regressions
# this session came from restarting without one of these.
cd "$(dirname "$0")"
export GOOGLE_APPLICATION_CREDENTIALS="D:\Hackathons\Kaya\Meridian-Antareep\credentials\gcp_service_account.json"
export GOOGLE_CLOUD_PROJECT="meridian-hackathon-2026"
export PATH="/c/Users/Antareep/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0-full_build/bin:/c/Program Files/Tesseract-OCR:$PATH"
exec "C:\Python314\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
