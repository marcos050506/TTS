import uuid
import time
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from app.config import settings
from app.engines.factory import get_engine
from app.schemas import SynthesizeRequest, SynthesizeResponse
from app.routers.voices import _load_voices

router = APIRouter(prefix="/synthesize", tags=["synthesize"])


@router.post("", response_model=SynthesizeResponse)
async def synthesize(request: SynthesizeRequest):
    """
    Sintetiza texto a voz usando el motor configurado.
    Guarda el WAV en audio_out_dir y devuelve URL de descarga.
    """
    start_time = time.perf_counter()

    # Validar que la voz existe
    voices = _load_voices()
    voice = next((v for v in voices if v.id == request.voice_id), None)
    if not voice:
        raise HTTPException(status_code=404, detail=f"Voz no encontrada: {request.voice_id}")

    # Verificar motor listo
    engine = get_engine()
    if not engine.is_ready():
        raise HTTPException(status_code=503, detail="Motor de síntesis no disponible")

    # Ruta al archivo de referencia
    ref_wav = settings.refs_dir / f"{request.voice_id}.wav"
    if not ref_wav.exists():
        raise HTTPException(status_code=404, detail=f"Referencia de voz no encontrada: {request.voice_id}")

    try:
        # Sintetizar
        audio_bytes = await engine.synthesize(
            text=request.text,
            ref_wav=ref_wav,
            ref_text=voice.ref_text,
            speed=request.speed,
            seed=request.seed,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error en síntesis: {str(e)}")

    elapsed = time.perf_counter() - start_time

    # Guardar archivo
    job_id = uuid.uuid4().hex[:12]
    settings.audio_out_dir.mkdir(parents=True, exist_ok=True)
    out_path = settings.audio_out_dir / f"{job_id}.wav"
    with open(out_path, "wb") as f:
        f.write(audio_bytes)

    # Estimar duración del audio generado (aprox por sample rate)
    # Para WAV PCM16 mono: duration = len(bytes) / (sample_rate * 2)
    duration_s = len(audio_bytes) / (24000 * 2)

    return SynthesizeResponse(
        job_id=job_id,
        voice_id=request.voice_id,
        audio_url=f"/api/v1/audio/{job_id}.wav",
        duration_s=round(duration_s, 2),
        sample_rate=24000,
        format="wav",
        engine=settings.engine,
        elapsed_s=round(elapsed, 3),
    )