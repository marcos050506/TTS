from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from app.config import settings
from app.engines.factory import get_engine, reset_engine
from app.routers import health, voices, synthesize

# Asegurar directorios
settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.refs_dir.mkdir(parents=True, exist_ok=True)
settings.audio_out_dir.mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown
    reset_engine()


app = FastAPI(
    title="VozLatam Backend",
    description="API de síntesis de voz para MVP VozLatam",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS para desarrollo local (Next.js en puerto 3000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prefijo /api/v1
app.include_router(health.router, prefix="/api/v1")
app.include_router(voices.router, prefix="/api/v1")
app.include_router(synthesize.router, prefix="/api/v1")


@app.get("/api/v1/audio/{job_id}.wav")
async def get_audio(job_id: str):
    """Sirve el archivo WAV sintetizado para streaming/descarga."""
    # Validar job_id (solo hex chars para seguridad)
    if not all(c in "0123456789abcdef" for c in job_id.lower()):
        raise HTTPException(status_code=400, detail="job_id inválido")

    file_path = settings.audio_out_dir / f"{job_id}.wav"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio no encontrado")

    return FileResponse(
        path=file_path,
        media_type="audio/wav",
        filename=f"{job_id}.wav",
    )


@app.get("/api/v1/audio/{job_id}")
async def get_audio_no_ext(job_id: str):
    """Alias sin extensión para compatibilidad."""
    return await get_audio(job_id)


@app.get("/")
async def root():
    return {
        "name": "VozLatam Backend",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }