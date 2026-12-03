import wave
import io
import pytest
from fastapi.testclient import TestClient


def test_synthesize_mock_success(client: TestClient):
    """Test POST /api/v1/synthesize con motor mock retorna WAV válido."""
    response = client.post(
        "/api/v1/synthesize",
        json={
            "voice_id": "liuba",
            "text": "Hola, esto es una prueba de síntesis.",
            "speed": 1.0,
            "seed": 42,
        },
    )
    assert response.status_code == 200

    data = response.json()
    assert "job_id" in data
    assert data["voice_id"] == "liuba"
    assert data["audio_url"].startswith("/api/v1/audio/")
    assert data["audio_url"].endswith(".wav")
    assert data["sample_rate"] == 24000
    assert data["format"] == "wav"
    assert data["engine"] == "mock"
    assert data["elapsed_s"] > 0
    assert data["duration_s"] > 0


def test_synthesize_validates_wav_output(client: TestClient):
    """Valida que el audio generado es WAV mono 24kHz PCM16 usando stdlib wave."""
    # Sintetizar
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "Prueba de validación WAV.", "speed": 1.0},
    )
    assert response.status_code == 200
    job_id = response.json()["job_id"]

    # Descargar audio
    audio_response = client.get(f"/api/v1/audio/{job_id}.wav")
    assert audio_response.status_code == 200
    assert audio_response.headers["content-type"] == "audio/wav"

    # Validar con wave
    with wave.open(io.BytesIO(audio_response.content), "rb") as wf:
        assert wf.getnchannels() == 1, "Debe ser mono"
        assert wf.getsampwidth() == 2, "Debe ser 16-bit PCM"
        assert wf.getframerate() == 24000, "Debe ser 24 kHz"
        assert wf.getnframes() > 0, "Debe tener frames"


def test_synthesize_audio_download_endpoint(client: TestClient):
    """Test GET /api/v1/audio/{job_id}.wav sirve el archivo generado."""
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "ruben", "text": "Test de descarga de audio.", "speed": 1.0},
    )
    assert response.status_code == 200
    job_id = response.json()["job_id"]

    # Descargar con extensión
    audio_resp = client.get(f"/api/v1/audio/{job_id}.wav")
    assert audio_resp.status_code == 200
    assert len(audio_resp.content) > 0

    # Descargar sin extensión (alias)
    audio_resp2 = client.get(f"/api/v1/audio/{job_id}")
    assert audio_resp2.status_code == 200
    assert audio_resp2.content == audio_resp.content


def test_synthesize_empty_text_returns_422(client: TestClient):
    """Test texto vacío retorna 422."""
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "", "speed": 1.0},
    )
    assert response.status_code == 422


def test_synthesize_whitespace_only_text_returns_422(client: TestClient):
    """Test texto solo espacios retorna 422."""
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "   \n\t  ", "speed": 1.0},
    )
    assert response.status_code == 422


def test_synthesize_unknown_voice_returns_404(client: TestClient):
    """Test voice_id desconocido retorna 404."""
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "voz_inexistente", "text": "Hola mundo", "speed": 1.0},
    )
    assert response.status_code == 404


def test_synthesize_speed_validation(client: TestClient):
    """Test validación de rango speed (0.5-2.0)."""
    # Speed muy bajo
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "Test", "speed": 0.1},
    )
    assert response.status_code == 422

    # Speed muy alto
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "Test", "speed": 3.0},
    )
    assert response.status_code == 422

    # Speed válidos
    for speed in [0.5, 1.0, 1.5, 2.0]:
        response = client.post(
            "/api/v1/synthesize",
            json={"voice_id": "liuba", "text": "Test", "speed": speed},
        )
        assert response.status_code == 200, f"Speed {speed} debería ser válido"


def test_synthesize_text_max_length(client: TestClient):
    """Test validación de longitud máxima de texto (500 chars)."""
    # Exactamente 500 chars - OK
    text_500 = "a" * 500
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": text_500, "speed": 1.0},
    )
    assert response.status_code == 200

    # 501 chars - 422
    text_501 = "a" * 501
    response = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": text_501, "speed": 1.0},
    )
    assert response.status_code == 422


def test_synthesize_seed_reproducibility(client: TestClient):
    """Test que seed produce resultados determinísticos."""
    # Primera síntesis con seed
    resp1 = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "Test de reproducibilidad", "speed": 1.0, "seed": 12345},
    )
    assert resp1.status_code == 200
    job_id1 = resp1.json()["job_id"]
    audio1 = client.get(f"/api/v1/audio/{job_id1}.wav").content

    # Segunda síntesis con mismo seed
    resp2 = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "Test de reproducibilidad", "speed": 1.0, "seed": 12345},
    )
    assert resp2.status_code == 200
    job_id2 = resp2.json()["job_id"]
    audio2 = client.get(f"/api/v1/audio/{job_id2}.wav").content

    # Deben ser idénticos
    assert audio1 == audio2, "Mismo seed debe producir audio idéntico"


def test_synthesize_different_seeds_different_audio(client: TestClient):
    """Test que seeds diferentes producen audio diferente."""
    resp1 = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "Test seeds", "speed": 1.0, "seed": 111},
    )
    resp2 = client.post(
        "/api/v1/synthesize",
        json={"voice_id": "liuba", "text": "Test seeds", "speed": 1.0, "seed": 222},
    )
    audio1 = client.get(f"/api/v1/audio/{resp1.json()['job_id']}.wav").content
    audio2 = client.get(f"/api/v1/audio/{resp2.json()['job_id']}.wav").content
    assert audio1 != audio2, "Seeds diferentes deben producir audio diferente"