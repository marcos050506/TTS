from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Motor TTS activo: "mock" (siempre disponible) | "cosyvoice" (Colab + ngrok)
    engine: str = "mock"
    # URL pública del servidor de inferencia en Colab (ngrok). Solo con engine=cosyvoice.
    inference_url: str = ""

    # Rutas de datos (generadas por scripts/build_voice_catalog.py)
    data_dir: Path = BASE_DIR / "data"
    voices_file: Path = BASE_DIR / "data" / "voices.json"
    refs_dir: Path = BASE_DIR / "data" / "refs"

    # Salida de audio generado
    audio_out_dir: Path = BASE_DIR / "audio_out"

    # Timeout de síntesis síncrona (segundos)
    synthesize_timeout_s: float = 120.0


settings = Settings()