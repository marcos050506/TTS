import pytest
from fastapi.testclient import TestClient


def test_list_voices(client: TestClient):
    """Test GET /api/v1/voices retorna lista de voces."""
    response = client.get("/api/v1/voices")
    assert response.status_code == 200

    voices = response.json()
    assert isinstance(voices, list)
    assert len(voices) >= 2  # liuba, ruben, heldout_speaker

    # Verificar estructura de cada voz
    for voice in voices:
        assert "id" in voice
        assert "name" in voice
        assert "split" in voice
        assert "duration_s" in voice
        assert "ref_url" in voice
        assert "ref_text" in voice
        assert "lang" in voice
        assert "tags" in voice


def test_list_voices_filter_by_split(client: TestClient):
    """Test filtro por split (train, dev, eval)."""
    # Solo train
    response = client.get("/api/v1/voices?split=train")
    assert response.status_code == 200
    voices = response.json()
    assert all(v["split"] == "train" for v in voices)
    assert len(voices) == 2  # liuba, ruben

    # Solo eval
    response = client.get("/api/v1/voices?split=eval")
    assert response.status_code == 200
    voices = response.json()
    assert all(v["split"] == "eval" for v in voices)
    assert len(voices) == 1  # heldout_speaker


def test_get_voice_by_id(client: TestClient):
    """Test GET /api/v1/voices/{voice_id}."""
    response = client.get("/api/v1/voices/liuba")
    assert response.status_code == 200
    voice = response.json()
    assert voice["id"] == "liuba"
    assert voice["split"] == "train"


def test_get_voice_not_found(client: TestClient):
    """Test 404 para voice_id inexistente."""
    response = client.get("/api/v1/voices/inexistente")
    assert response.status_code == 404


def test_get_voice_ref_audio(client: TestClient):
    """Test GET /api/v1/voices/{voice_id}/ref sirve WAV válido."""
    response = client.get("/api/v1/voices/liuba/ref")
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"

    # Verificar que es WAV válido con stdlib wave
    import wave
    import io
    with wave.open(io.BytesIO(response.content), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2  # 16-bit
        assert wf.getframerate() == 44100  # sample rate original
        assert wf.getnframes() > 0


def test_get_voice_ref_not_found(client: TestClient):
    """Test 404 para referencia de voz inexistente."""
    response = client.get("/api/v1/voices/inexistente/ref")
    assert response.status_code == 404