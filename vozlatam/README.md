# VozLatam — MVP web (un solo flujo)

Flujo único: **elegir voz/referencia → escribir texto → sintetizar → reproducir → descargar.**

Motor TTS **intercambiable**:
- `mock` — offline, sin GPU ni red (para desarrollar la web).
- `cosyvoice` — CosyVoice 3 **base** (zero-shot) servido en Colab/Kaggle y expuesto por ngrok; el modelo **LoRA fine-tuneado** se enchufa después con el mismo contrato, **sin tocar la web**.

Especificación (fuente de verdad): [`../ARQUITECTURA_WEB_MVP.md`](../ARQUITECTURA_WEB_MVP.md).

## Piezas

| Carpeta | Qué es | Verificación |
|---|---|---|
| `backend/` | FastAPI + Engine (`mock`/`cosyvoice`) + catálogo de voces | `pytest` → 26 OK; `curl` a `/health`,`/voices`,`/synthesize` OK (mock) |
| `web/` | Next.js 14 (App Router) + TS + Tailwind + shadcn | `next build` + `next lint` OK |
| `colab/` | Notebook + `serve_cosyvoice3.py` (CosyVoice 3 base, ngrok, contrato §4.1) | `py_compile` + JSON del notebook (sin GPU aquí) |

## Arranque rápido

### 1. Backend (motor mock, sin GPU)

```powershell
# Dependencias (no hay Python de sistema; se usa el de LibreOffice).
# Si `python -m venv` funciona:
& "C:\Program Files\LibreOffice\program\python.exe" -m venv vozlatam\backend\.venv
vozlatam\backend\.venv\Scripts\python.exe -m pip install -r vozlatam\backend\requirements.txt pytest

# Si el venv falla, instalar en ./deps y usar PYTHONPATH:
& "C:\Program Files\LibreOffice\program\python.exe" -m pip install --target vozlatam\backend\deps -r vozlatam\backend\requirements.txt pytest
$env:PYTHONPATH = "vozlatam\backend;vozlatam\backend\deps"

# Generar catálogo (54 voces -> data/voices.json + data/refs/*.wav)
& "C:\Program Files\LibreOffice\program\python.exe" vozlatam\backend\scripts\build_voice_catalog.py

# Tests
& "C:\Program Files\LibreOffice\program\python.exe" -m pytest vozlatam\backend\tests -q

# Arrancar (desde vozlatam\backend)
cd vozlatam\backend
& "C:\Program Files\LibreOffice\program\python.exe" -m uvicorn app.main:app --port 8000
```

### 2. Web

```powershell
cd vozlatam\web
npm install
npm run dev     # http://localhost:3000  (usa NEXT_PUBLIC_API_BASE, default http://localhost:8000)
```

### 3. (Opcional) Inferencia real con CosyVoice 3 base

1. Abrir `vozlatam/colab/serve_cosyvoice3.ipynb` en Colab (GPU T4), ejecutar celdas, copiar la URL ngrok.
2. `vozlatam/backend/.env`:
   ```
   ENGINE=cosyvoice
   INFERENCE_URL=https://<tu-ngrok>.ngrok-free.app
   ```
3. Reiniciar el backend. La web no cambia.

## Datos y privacidad

- `data/voices.json` y `data/refs/*.wav` se **generan localmente** desde los manifiestos y `DTset_organizado/`; **no se versionan** (audio privado del corpus).
- Ningún audio se envía a APIs de terceros: solo viaja entre la web local y el propio túnel ngrok del usuario.
