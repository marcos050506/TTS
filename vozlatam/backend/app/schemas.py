from pydantic import BaseModel, Field, field_validator
from typing import Optional, List


class Voice(BaseModel):
    """Voz del catálogo."""

    id: str = Field(..., description="Identificador único (speaker_id saneado)")
    name: str = Field(..., description="Nombre para mostrar")
    split: str = Field(..., description="Split del corpus: train, dev, eval")
    duration_s: float = Field(..., description="Duración del clip de referencia en segundos")
    ref_url: str = Field(..., description="URL para preview del audio de referencia")
    ref_text: str = Field(..., description="Transcripción del clip de referencia")
    lang: str = Field(default="es-CU", description="Código de idioma")
    tags: List[str] = Field(default_factory=list, description="Etiquetas (ej: cubano)")


class SynthesizeRequest(BaseModel):
    """Petición de síntesis."""

    voice_id: str = Field(..., description="ID de la voz del catálogo")
    text: str = Field(..., min_length=1, max_length=500, description="Texto a sintetizar (máx 500 chars)")
    speed: float = Field(default=1.0, ge=0.5, le=2.0, description="Factor de velocidad (0.5–2.0)")
    seed: Optional[int] = Field(default=None, description="Semilla opcional para reproducibilidad")

    @field_validator("text")
    @classmethod
    def text_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El texto no puede estar vacío")
        return v.strip()


class SynthesizeResponse(BaseModel):
    """Respuesta de síntesis exitosa."""

    job_id: str = Field(..., description="ID único del trabajo")
    voice_id: str = Field(..., description="ID de la voz usada")
    audio_url: str = Field(..., description="URL para descargar/streaming del WAV")
    duration_s: float = Field(..., description="Duración estimada del audio en segundos")
    sample_rate: int = Field(default=24000, description="Sample rate del audio (Hz)")
    format: str = Field(default="wav", description="Formato de audio")
    engine: str = Field(..., description="Motor usado (mock|cosyvoice)")
    elapsed_s: float = Field(..., description="Tiempo de síntesis en segundos")


class HealthResponse(BaseModel):
    """Respuesta de health check."""

    status: str = Field(..., description="Estado general: ok, degraded, error")
    engine: str = Field(..., description="Motor activo: mock, cosyvoice")
    engine_ready: bool = Field(..., description="Si el motor está listo para sintetizar")
    version: str = Field(default="1.0.0", description="Versión de la API")