"""Uploads that are too large or of the wrong type are refused before any processing."""

import base64

import pytest

from app.utils import uploads

MB = 1024 * 1024


@pytest.fixture
def no_database():
    from app.database import get_db
    from app.main import app

    app.dependency_overrides[get_db] = lambda: None
    yield
    app.dependency_overrides.pop(get_db)


def test_large_contract_is_refused(client, no_database):
    big = b"%PDF-" + b"0" * uploads.MAX_CONTRACT_BYTES
    response = client.post("/api/v1/contracts/upload", files={"file": ("a.pdf", big, "application/pdf")})
    assert response.status_code == 413


@pytest.mark.parametrize(("name", "content"), [("a.pdf", b"plain text"), ("a.txt", b"%PDF-1.7")])
def test_file_that_is_not_a_pdf_is_refused(client, no_database, name, content):
    response = client.post("/api/v1/contracts/upload", files={"file": (name, content, "application/pdf")})
    assert response.status_code == 400


def test_large_recording_is_refused(client, no_database):
    big = b"0" * (uploads.MAX_AUDIO_BYTES + 1)
    response = client.post(
        "/api/v1/voice/query", files={"audio": ("a.webm", big, "audio/webm")}, data={"context_type": "dashboard"}
    )
    assert response.status_code == 413


def test_recording_that_is_not_audio_is_refused(client, no_database):
    response = client.post(
        "/api/v1/voice/query", files={"audio": ("a.html", b"<p>", "text/html")}, data={"context_type": "dashboard"}
    )
    assert response.status_code == 415


def test_large_negotiation_audio_is_refused(client, no_database):
    audio = base64.b64encode(b"0" * (uploads.MAX_AUDIO_BYTES + MB)).decode()
    response = client.post(
        "/api/v1/negotiation-sim/run",
        json={"vendor_audio": audio, "contract_id": "00000000-0000-0000-0000-000000000001"},
    )
    assert response.status_code == 413
