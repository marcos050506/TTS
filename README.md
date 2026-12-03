# VozLatam

TTS (texto a voz) en español santiaguero con **CosyVoice 3** y adaptación LoRA
del LLM, evaluado de forma *speaker-disjoint* con un protocolo pre-registrado.

> **Objetivo MVP (2 semanas):** demostrar, con evaluación speaker-disjoint y
> baseline previo, si un **CosyVoice 3 0.5B + adaptación LoRA del LLM** supera al
> modelo base en español santiaguero usando recursos gratuitos o <30 USD.
> (Fuente: `docs/plan/PLAN_MAESTRO_VOZLATAM.md`.)

---

## Qué contiene este repositorio

| Ruta | Qué es |
|---|---|
| [`vozlatam/`](vozlatam/README.md) | **MVP web** (un flujo): FastAPI + Next.js + serving de CosyVoice en Colab. Motor TTS intercambiable (`mock` offline / `cosyvoice` real). |
| [`vozlatam/web/`](vozlatam/web/) | Frontend Next.js 14 (App Router) + TS + Tailwind + shadcn. |
| [`vozlatam/backend/`](vozlatam/backend/) | Backend FastAPI + Engine (`mock`/`cosyvoice`) + catálogo de voces. |
| [`vozlatam/colab/`](vozlatam/colab/) | Notebook + `serve_cosyvoice3.py` para servir CosyVoice 3 base vía ngrok. |
| [`kit/`](kit/README.md) | **Entrenamiento LoRA** de CosyVoice 3 con el corpus real (Fase 2): `build_dataset.py`, `train_lora.py`, `eval_protocol.py`, notebooks Colab/Kaggle. |
| [`data/`](data/) | Manifiestos (`manifests/`) y corpus crudo (`raw/`). **No versionado** (audio privado). |
| [`scripts/`](scripts/) | Utilidades de dataset: organizar, agregar sexo, parsear infiltrados del PDF. |
| [`docs/`](docs/) | **Planificación y documentación del proyecto** (ver abajo). |

## Documentación clave

| Documento | Contenido |
|---|---|
| [PLAN_MAESTRO_VOZLATAM.md](docs/plan/PLAN_MAESTRO_VOZLATAM.md) | **Plan maestro v2.4**: hechos verificados, fases, presupuesto de GPU, reglas de decisión, licencias. |
| [PROYECTO_VOZLATAM_DETALLADO.md](docs/producto/PROYECTO_VOZLATAM_DETALLADO.md) | Visión de producto y **casos de uso** del proyecto. |
| [ARQUITECTURA_WEB_VOZLATAM.md](docs/plan/ARQUITECTURA_WEB_VOZLATAM.md) | Arquitectura web multi-vertical (fuera del camino crítico del MVP). |
| [ARQUITECTURA_WEB_MVP.md](docs/plan/ARQUITECTURA_WEB_MVP.md) | Especificación del MVP web actual (fuente de verdad de `vozlatam/`). |
| [EVAL_PROTOCOL.md](docs/plan/EVAL_PROTOCOL.md) | Protocolo de evaluación pre-registrado (rev.4). |
| [DATASETS_AUDIO_VOZLATAM.md](docs/datos/DATASETS_AUDIO_VOZLATAM.md) | Investigación de datasets de audio en español latinoamericano. |
| [LICENSE_ANALYSIS.md](docs/legal/LICENSE_ANALYSIS.md) | Análisis de licencias (CosyVoice 3, Patriae, F5-TTS, AudioSeal). |

> El árbol `docs/` completo (plan, producto, datos, evaluación, legal, auditoría,
> referencias) vive en este repo. Fue restaurado desde el historial de git tras
> una limpieza; no borrarlo de nuevo si se quiere mantener la planificación
> versionada.

---

## Arranque rápido

### Backend (motor mock, sin GPU)

```powershell
# Dependencias (no hay Python de sistema; se usa el de LibreOffice).
& "C:\Program Files\LibreOffice\program\python.exe" -m venv vozlatam\backend\.venv
vozlatam\backend\.venv\Scripts\python.exe -m pip install -r vozlatam\backend\requirements.txt pytest

# Generar catálogo (54 voces -> data/voices.json + data/refs/*.wav)
& "C:\Program Files\LibreOffice\program\python.exe" vozlatam\backend\scripts\build_voice_catalog.py

# Tests
& "C:\Program Files\LibreOffice\program\python.exe" -m pytest vozlatam\backend\tests -q

# Arrancar (desde vozlatam\backend)
cd vozlatam\backend
& "C:\Program Files\LibreOffice\program\python.exe" -m uvicorn app.main:app --port 8000
```

### Web

```powershell
cd vozlatam\web
npm install
npm run dev     # http://localhost:3000  (usa NEXT_PUBLIC_API_BASE, default http://localhost:8000)
```

### (Opcional) Inferencia real con CosyVoice 3 base

1. Abrir `vozlatam/colab/serve_cosyvoice3.ipynb` en Colab (GPU T4), ejecutar
   celdas y copiar la URL ngrok.
2. En `vozlatam/backend/.env`:
   ```
   ENGINE=cosyvoice
   INFERENCE_URL=https://<tu-ngrok>.ngrok-free.app
   ```
3. Reiniciar el backend. La web no cambia.

### Entrenamiento LoRA (kit)

Ver [`kit/README.md`](kit/README.md). Todo se ejecuta en Colab/Kaggle (GPU);
en este repo no hay GPU ni se entrena.

---

## Datos y privacidad

- `data/voices.json` y `data/refs/*.wav` se **generan localmente** desde los
  manifiestos y `DTset_organizado/`; **no se versionan** (audio privado del corpus).
- Ningún audio se envía a APIs de terceros: solo viaja entre la web local y el
  propio túnel ngrok del usuario.
- Anti-fuga: los speakers y textos de eval no participan en entrenamiento,
  generación sintética ni selección de referencias.
