# VozLatam Backend — MVP

API FastAPI para síntesis de voz con motor intercambiable (mock / CosyVoice).

## Requisitos

- Python 3.10+ (usar el Python embebido de LibreOffice: `C:\Program Files\LibreOffice\program\python.exe`)
- Windows PowerShell 5.1+

## Instalación

```powershell
# 1. Crear entorno virtual
& "C:\Program Files\LibreOffice\program\python.exe" -m venv vozlatam\backend\.venv

# 2. Instalar dependencias
vozlatam\backend\.venv\Scripts\python.exe -m pip install -r vozlatam\backend\requirements.txt pytest
```

> **Nota:** Si el venv falla, usar `pip install --target` + PYTHONPATH:
> ```powershell
> vozlatam\backend\.venv\Scripts\python.exe -m pip install --target ./deps -r vozlatam\backend\requirements.txt pytest
> $env:PYTHONPATH = "vozlatam\backend;vozlatam\backend\deps"
> ```

## Configuración

Copiar `.env.example` a `.env` y ajustar:

```powershell
copy vozlatam\backend\.env.example vozlatam\backend\.env
```

Variables principales:
- `ENGINE`: `mock` (default, offline) | `cosyvoice` (requiere `INFERENCE_URL`)
- `INFERENCE_URL`: URL ngrok del servidor CosyVoice en Colab/Kaggle
- `DATA_DIR`, `VOICES_FILE`, `REFS_DIR`, `AUDIO_OUT_DIR`: rutas de datos
- `SYNTHESIZE_TIMEOUT_S`: timeout en segundos (default 120)

## Generar catálogo de voces

```powershell
vozlatam\backend\.venv\Scripts\python.exe vozlatam\backend\scripts\build_voice_catalog.py
```

Esto lee `data/manifests/{train,dev,eval}.csv` y `data/raw/DTset_organizado/`, y genera:
- `vozlatam/backend/data/voices.json` — catálogo de voces
- `vozlatam/backend/data/refs/{voice_id}.wav` — audios de referencia

**Esperado:** ~54 voces (speakers únicos del corpus).

## Ejecutar servidor

```powershell
# Foreground (ver logs)
vozlatam\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000 --reload

# Background (para tests)
Start-Process vozlatam\backend\.venv\Scripts\python.exe -ArgumentList "-m uvicorn app.main:app --port 8000" -WindowStyle Hidden
```

## Endpoints API (base: `/api/v1`)

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/health` | Estado del backend y motor |
| `GET` | `/voices` | Lista voces (filtro `?split=train\|dev\|eval`) |
| `GET` | `/voices/{id}` | Detalle de una voz |
| `GET` | `/voices/{id}/ref` | WAV de referencia (preview) |
| `POST` | `/synthesize` | Sintetiza texto → devuelve `job_id` + `audio_url` |
| `GET` | `/audio/{job_id}.wav` | Streaming/descarga del WAV generado |
| `GET` | `/audio/{job_id}` | Alias sin extensión |

### Ejemplo: Síntesis con mock

```powershell
# Health check
curl http://localhost:8000/api/v1/health

# Listar voces
curl http://localhost:8000/api/v1/voices

# Sintetizar
curl -X POST http://localhost:8000/api/v1/synthesize `
  -H "Content-Type: application/json" `
  -d '{"voice_id":"liuba","text":"Hola, ¿cómo estás?","speed":1.0,"seed":42}'

# Descargar audio (usar job_id de la respuesta anterior)
curl http://localhost:8000/api/v1/audio/<job_id>.wav --output output.wav
```

## Tests

```powershell
# Todos los tests
vozlatam\backend\.venv\Scripts\python.exe -m pytest vozlatam\backend\tests -v

# Solo tests de síntesis
vozlatam\backend\.venv\Scripts\python.exe -m pytest vozlatam\backend\tests\test_synthesize.py -v
```

## Estructura

```
vozlatam/backend/
├── app/
│   ├── main.py                 # FastAPI app, CORS, routers, /audio/{id}.wav
│   ├── config.py               # Pydantic Settings (.env)
│   ├── schemas.py              # Pydantic models (Voice, SynthesizeRequest, etc.)
│   ├── engines/
│   │   ├── base.py             # Protocol Engine
│   │   ├── mock.py             # MockEngine (stdlib wave/array/math)
│   │   ├── cosyvoice.py        # CosyVoiceEngine (httpx multipart)
│   │   └── factory.py          # get_engine() singleton
│   └── routers/
│       ├── health.py           # GET /health
│       ├── voices.py           # GET /voices, /voices/{id}, /voices/{id}/ref
│       └── synthesize.py       # POST /synthesize
├── scripts/
│   └── build_voice_catalog.py  # Genera voices.json + refs/
├── tests/
│   ├── conftest.py             # Fixtures (catálogo temporal, client)
│   ├── test_health.py
│   ├── test_voices.py
│   ├── test_synthesize.py
│   └── test_engines.py
├── data/
│   ├── voices.json             # Catálogo generado
│   └── refs/                   # WAVs de referencia (copiados tal cual)
├── audio_out/                  # WAVs sintetizados (job_id.wav)
├── requirements.txt
├── .env.example
└── README.md
```

## Motor Mock

Genera WAV mono 24 kHz PCM16 válido usando **solo stdlib** (`wave`, `struct`, `math`):
- Duración ≈ 0.12 s/char (mín 0.5 s, máx 30 s)
- Tono suave (220 Hz) con fade in/out de 10 ms
- Seed opcional para reproducibilidad

## Motor CosyVoice

Cliente HTTP para servidor de inferencia remoto (Colab/Kaggle + ngrok):
- `POST {INFERENCE_URL}/synthesize` multipart: `ref_audio` (file), `ref_text`, `text`, `speed`, `seed`
- `GET {INFERENCE_URL}/health` para `is_ready()`
- Espera respuesta `audio/wav` (mono 24 kHz PCM16)

## Catálogo de voces

El script `build_voice_catalog.py`:
1. Lee manifests pipe-delimitados: `audio_path|speaker_id|text|duracion` (en `data/manifests/`)
2. Agrupa por `speaker_id` across splits (train → dev → eval)
3. Selecciona 1 referencia por speaker:
   - Prioridad: clip 3–10s con texto no vacío en `train`
   - Fallback: clip más largo con texto no vacío
4. **Copia el WAV original** (NO re-muestrea), lee `sample_rate` con `wave`
5. `voice_id` = `speaker_id` saneado (minúsculas, `[a-z0-9_]`)
6. Guarda `voices.json` + `refs/{voice_id}.wav`

## Licencia

Proyecto interno VozLatam.