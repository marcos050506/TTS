"""Fixtures de test del backend.

IMPORTANTE — aislamiento de datos:
Las variables de entorno se fijan AQUÍ, a nivel de módulo, ANTES de importar
`app.config`. `app.config` instancia `Settings()` al importarse, y ese import
ocurre durante la colección de pytest (antes de que corra cualquier fixture de
sesión). Si el entorno se fijara dentro de una fixture, `Settings()` ya tendría
las rutas reales y los tests escribirían el catálogo de prueba sobre
`vozlatam/backend/data/voices.json` y `data/refs/*.wav` reales (bug observado:
liuba/ruben quedaron con tonos de prueba). Fijándolo a nivel de módulo, los tests
usan SIEMPRE un directorio temporal y nunca tocan datos reales.
"""

import json
import math
import os
import shutil
import struct
import tempfile
import wave
from pathlib import Path

# --- Aislar datos de test ANTES de importar la app ---
TEST_DIR = Path(tempfile.mkdtemp(prefix="vozlatam_test_"))
os.environ["ENGINE"] = "mock"
os.environ["INFERENCE_URL"] = ""
os.environ["DATA_DIR"] = str(TEST_DIR / "data")
os.environ["VOICES_FILE"] = str(TEST_DIR / "data" / "voices.json")
os.environ["REFS_DIR"] = str(TEST_DIR / "data" / "refs")
os.environ["AUDIO_OUT_DIR"] = str(TEST_DIR / "audio_out")
os.environ["SYNTHESIZE_TIMEOUT_S"] = "30"
(TEST_DIR / "data" / "refs").mkdir(parents=True, exist_ok=True)
(TEST_DIR / "audio_out").mkdir(parents=True, exist_ok=True)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import settings  # noqa: E402  (ya lee el entorno de test)


def create_test_wav(path: Path, duration_s: float = 1.0, sample_rate: int = 24000,
                    frequency: float = 440.0) -> None:
    """Crea un WAV de prueba válido (mono PCM16)."""
    num_samples = int(duration_s * sample_rate)
    samples = []
    for i in range(num_samples):
        value = math.sin(2 * math.pi * frequency * (i / sample_rate))
        samples.append(int(max(-32768, min(32767, value * 32767))))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


@pytest.fixture(scope="session", autouse=True)
def _cleanup_test_dir():
    """Borra el directorio temporal de tests al terminar la sesión."""
    yield
    shutil.rmtree(TEST_DIR, ignore_errors=True)


@pytest.fixture
def test_voices_catalog():
    """Escribe un catálogo de 3 voces de prueba SOLO en el directorio temporal."""
    refs_dir = settings.refs_dir
    refs_dir.mkdir(parents=True, exist_ok=True)

    voices = [
        {"id": "liuba", "name": "liuba", "split": "train", "duration_s": 5.2},
        {"id": "ruben", "name": "ruben", "split": "train", "duration_s": 4.8},
        {"id": "heldout_speaker", "name": "heldout_speaker", "split": "eval", "duration_s": 3.5},
    ]

    for voice in voices:
        create_test_wav(
            refs_dir / f"{voice['id']}.wav",
            duration_s=voice["duration_s"],
            sample_rate=44100,
        )

    catalog = [
        {
            "id": "liuba",
            "name": "liuba",
            "split": "train",
            "duration_s": 5.2,
            "ref_url": "/api/v1/voices/liuba/ref",
            "ref_text": "Hola, esta es una prueba de referencia.",
            "lang": "es-CU",
            "tags": ["cubano"],
            "sample_rate": 44100,
        },
        {
            "id": "ruben",
            "name": "ruben",
            "split": "train",
            "duration_s": 4.8,
            "ref_url": "/api/v1/voices/ruben/ref",
            "ref_text": "Otra voz de referencia para testing.",
            "lang": "es-CU",
            "tags": ["cubano"],
            "sample_rate": 44100,
        },
        {
            "id": "heldout_speaker",
            "name": "heldout_speaker",
            "split": "eval",
            "duration_s": 3.5,
            "ref_url": "/api/v1/voices/heldout_speaker/ref",
            "ref_text": "Voz de eval para test de filtro.",
            "lang": "es-CU",
            "tags": ["cubano", "held-out"],
            "sample_rate": 44100,
        },
    ]

    with open(settings.voices_file, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    return catalog


@pytest.fixture
def client(test_voices_catalog):
    """Cliente FastAPI sobre el catálogo temporal de test."""
    from app.main import app
    return TestClient(app)


@pytest.fixture
def mock_engine():
    """Fuerza MockEngine durante el test."""
    from app.engines.factory import reset_engine

    reset_engine()
    original_engine = settings.engine
    settings.engine = "mock"
    yield
    settings.engine = original_engine
    reset_engine()
