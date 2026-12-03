import json
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query, Response
from app.config import settings
from app.schemas import Voice

router = APIRouter(prefix="/voices", tags=["voices"])


def _load_voices() -> list[Voice]:
    """Carga el catálogo de voces desde voices.json."""
    if not settings.voices_file.exists():
        return []
    with open(settings.voices_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [Voice(**v) for v in data]


@router.get("", response_model=list[Voice])
async def list_voices(split: str | None = Query(default=None, description="Filtrar por split: train, dev, eval")):
    """Lista todas las voces del catálogo, opcionalmente filtradas por split."""
    voices = _load_voices()
    if split:
        voices = [v for v in voices if v.split == split]
    return voices


@router.get("/{voice_id}", response_model=Voice)
async def get_voice(voice_id: str):
    """Obtiene una voz específica por ID."""
    voices = _load_voices()
    for voice in voices:
        if voice.id == voice_id:
            return voice
    raise HTTPException(status_code=404, detail=f"Voz no encontrada: {voice_id}")


@router.get("/{voice_id}/ref")
async def get_voice_ref(voice_id: str):
    """Sirve el archivo WAV de referencia para preview."""
    voices = _load_voices()
    voice = next((v for v in voices if v.id == voice_id), None)
    if not voice:
        raise HTTPException(status_code=404, detail=f"Voz no encontrada: {voice_id}")

    ref_path = settings.refs_dir / f"{voice_id}.wav"
    if not ref_path.exists():
        raise HTTPException(status_code=404, detail=f"Archivo de referencia no encontrado: {voice_id}")

    with open(ref_path, "rb") as f:
        content = f.read()

    return Response(content=content, media_type="audio/wav")