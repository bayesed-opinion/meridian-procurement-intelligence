# ─── Stage 1: Builder ───
FROM python:3.12-slim-bookworm AS builder

WORKDIR /app

# Install system deps for PyMuPDF & Tesseract OCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    tesseract-ocr \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-speech.txt ./
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt -r requirements-speech.txt

# ─── Stage 2: Runtime ───
FROM python:3.12-slim-bookworm

WORKDIR /app

# Install only runtime system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY . .

# Create upload directory
RUN mkdir -p /app/uploads /app/demo_cache

# Expose port
EXPOSE 8000

# Run with Alembic migration then start server
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips='*'"]
