from app.config import settings
from app.engines.base import Engine
from app.engines.mock import MockEngine
from app.engines.cosyvoice import CosyVoiceEngine


_engine_instance: Engine | None = None


def get_engine() -> Engine:
    """Retorna la instancia singleton del motor configurado."""
    global _engine_instance

    if _engine_instance is not None:
        return _engine_instance

    engine_name = settings.engine.lower()

    if engine_name == "cosyvoice":
        if not settings.inference_url:
            raise RuntimeError("ENGINE=cosyvoice requiere INFERENCE_URL configurado")
        _engine_instance = CosyVoiceEngine()
    elif engine_name == "mock":
        _engine_instance = MockEngine()
    else:
        raise ValueError(f"Motor desconocido: {engine_name}. Use 'mock' o 'cosyvoice'.")

    return _engine_instance


def reset_engine() -> None:
    """Resetea la instancia del motor (útil para tests)."""
    global _engine_instance
    _engine_instance = None