import wave
import io
import tempfile
import pytest
from pathlib import Path

from app.engines.mock import MockEngine
from app.engines.factory import get_engine, reset_engine
from app.config import settings


@pytest.fixture(autouse=True)
def reset_engine_fixture():
    reset_engine()
    yield
    reset_engine()


def test_mock_engine_is_ready():
    """MockEngine.is_ready() siempre True."""
    engine = MockEngine()
    assert engine.is_ready() is True


def test_mock_engine_name():
    """MockEngine.name == 'mock'."""
    engine = MockEngine()
    assert engine.name == "mock"


@pytest.mark.asyncio
async def test_mock_engine_synthesize_returns_valid_wav():
    """MockEngine.synthesize retorna WAV válido mono 24kHz PCM16."""
    engine = MockEngine()

    # Crear archivo de referencia temporal
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        ref_path = Path(tmp.name)

    try:
        # Crear WAV de referencia simple
        with wave.open(str(ref_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(44100)
            wf.writeframes(b"\x00\x00" * 44100)  # 1 segundo de silencio

        audio_bytes = await engine.synthesize(
            text="Hola mundo",
            ref_wav=ref_path,
            ref_text="Referencia de prueba",
            speed=1.0,
            seed=42,
        )

        # Validar WAV
        assert len(audio_bytes) > 0
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            assert wf.getnchannels() == 1
            assert wf.getsampwidth() == 2
            assert wf.getframerate() == 24000
            assert wf.getnframes() > 0

        # Verificar duración aproximada (0.12s/char * 10 chars ≈ 1.2s)
        duration = wf.getnframes() / wf.getframerate()
        assert 0.5 <= duration <= 30.0

    finally:
        ref_path.unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_mock_engine_duration_proportional_to_text():
    """Duración del audio proporcional a longitud del texto."""
    engine = MockEngine()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        ref_path = Path(tmp.name)

    try:
        with wave.open(str(ref_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(44100)
            wf.writeframes(b"\x00\x00" * 44100)

        # Texto corto
        audio_short = await engine.synthesize(
            text="Hi", ref_wav=ref_path, ref_text="ref", speed=1.0
        )
        with wave.open(io.BytesIO(audio_short), "rb") as wf:
            dur_short = wf.getnframes() / wf.getframerate()

        # Texto largo
        audio_long = await engine.synthesize(
            text="Este es un texto mucho más largo para probar la duración",
            ref_wav=ref_path,
            ref_text="ref",
            speed=1.0,
        )
        with wave.open(io.BytesIO(audio_long), "rb") as wf:
            dur_long = wf.getnframes() / wf.getframerate()

        assert dur_long > dur_short, "Texto más largo debe producir audio más largo"

    finally:
        ref_path.unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_mock_engine_speed_affects_duration():
    """Speed afecta la duración (más rápido = más corto)."""
    engine = MockEngine()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        ref_path = Path(tmp.name)

    try:
        with wave.open(str(ref_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(44100)
            wf.writeframes(b"\x00\x00" * 44100)

        audio_slow = await engine.synthesize(
            text="Texto de prueba para speed",
            ref_wav=ref_path,
            ref_text="ref",
            speed=0.5,
        )
        audio_fast = await engine.synthesize(
            text="Texto de prueba para speed",
            ref_wav=ref_path,
            ref_text="ref",
            speed=2.0,
        )

        with wave.open(io.BytesIO(audio_slow), "rb") as wf:
            dur_slow = wf.getnframes() / wf.getframerate()
        with wave.open(io.BytesIO(audio_fast), "rb") as wf:
            dur_fast = wf.getnframes() / wf.getframerate()

        assert dur_fast < dur_slow, "Speed 2.0 debe ser más corto que 0.5"

    finally:
        ref_path.unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_mock_engine_seed_reproducibility():
    """Mismo seed produce audio idéntico."""
    engine = MockEngine()

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        ref_path = Path(tmp.name)

    try:
        with wave.open(str(ref_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(44100)
            wf.writeframes(b"\x00\x00" * 44100)

        audio1 = await engine.synthesize(
            text="Test seed", ref_wav=ref_path, ref_text="ref", speed=1.0, seed=999
        )
        audio2 = await engine.synthesize(
            text="Test seed", ref_wav=ref_path, ref_text="ref", speed=1.0, seed=999
        )

        assert audio1 == audio2

    finally:
        ref_path.unlink(missing_ok=True)


def test_factory_returns_mock_engine():
    """Factory retorna MockEngine cuando ENGINE=mock."""
    original = settings.engine
    settings.engine = "mock"
    try:
        reset_engine()
        engine = get_engine()
        assert isinstance(engine, MockEngine)
        assert engine.name == "mock"
    finally:
        settings.engine = original
        reset_engine()


def test_factory_raises_without_inference_url():
    """Factory lanza error si ENGINE=cosyvoice sin INFERENCE_URL."""
    original_engine = settings.engine
    original_url = settings.inference_url
    settings.engine = "cosyvoice"
    settings.inference_url = ""
    try:
        reset_engine()
        with pytest.raises(RuntimeError, match="INFERENCE_URL"):
            get_engine()
    finally:
        settings.engine = original_engine
        settings.inference_url = original_url
        reset_engine()