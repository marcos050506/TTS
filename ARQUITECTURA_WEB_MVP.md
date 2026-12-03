# ARQUITECTURA WEB — MVP DE UN SOLO FLUJO (VozLatam)

> **Versión:** 1.0 (dic-2026)
> **Rol:** simplificación de `ARQUITECTURA_WEB_VOZLATAM.md` (8 verticales) al **primer flujo** que pide `PLAN_MAESTRO_VOZLATAM.md` §Fase 5.
> **Flujo único:** *elegir voz/referencia → escribir texto → sintetizar → reproducir en streaming → descargar.*
> **Estado del modelo:** se prueba con **CosyVoice 3 base** (zero-shot, 0.5B) sobre 54 referencias; el LoRA fine-tuneado se enchufa después sin cambiar la web (motor intercambiable).

---

## 1. Alcance y NO-alcance

**Dentro (este MVP):**
1. Catálogo de voces (una referencia por speaker) con preview reproducible.
2. Compositor de texto + parámetros mínimos (velocidad, semilla).
3. Síntesis vía **motor intercambiable**: `mock` (offline) o `cosyvoice` (servidor remoto en Colab/Kaggle + ngrok).
4. Reproductor con waveform + **streaming** del audio y botón **Descargar (WAV)**.
5. Health/estado del motor en la UI (mock vs conectado).

**Fuera (documentado, no se construye ahora):**
- Auth/usuarios/orgs, base de datos, pagos, Celery/Redis, Postgres/pgvector, vLLM hot-swap.
- Las verticales 2–8 (Cuban Generator, Document Studio, Voice Banking, Audio Description, Interview Simulator, Streamer Tools, Synthetic Data).
- Fine-tune LoRA desde la web. La web solo **consume** un modelo ya servido.

---

## 2. Arquitectura

```
┌───────────────────────┐        HTTP/JSON        ┌──────────────────────┐
│  Web (Next.js 14)      │  ───────────────────▶  │  Backend (FastAPI)    │
│  App Router + TS       │  GET /voices           │  vozlatam/backend     │
│  Tailwind + shadcn     │  POST /synthesize      │  - Engine interfaz    │
│  WaveSurfer + WebAudio │  GET /audio/{id}.wav   │  - Catálogo de voces  │
└───────────────────────┘  ◀───────────────────  └───────────┬──────────┘
                                                              │  multipart (ref_audio, ref_text, text)
                                                              ▼
                                              ┌──────────────────────────────────┐
                                              │  Motor TTS (intercambiable)        │
                                              │  · MockEngine  (local, offline)    │
                                              │  · CosyVoiceEngine → Colab+ngrok   │
                                              │    (CosyVoice 3 base; luego LoRA)  │
                                              └──────────────────────────────────┘
```

- **Sin GPU local.** La inferencia real corre en Colab/Kaggle y se expone por ngrok.
- **Privacidad:** el audio de referencia del corpus **no sale** a APIs de terceros. Solo viaja entre la web local y el propio túnel ngrok del usuario. Nada de Groq/Gemini/NIM para audio.

---

## 3. Contrato API del backend

Base: `/api/v1`. Formatos JSON salvo audio.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | `{status, engine, engine_ready, version}` |
| `GET` | `/voices` | Lista de voces del catálogo |
| `GET` | `/voices/{voice_id}/ref` | WAV de la referencia (preview) `audio/wav` |
| `POST` | `/synthesize` | Sintetiza texto → guarda WAV → devuelve JSON con `audio_url` |
| `GET` | `/audio/{job_id}.wav` | WAV sintetizado (streaming/descarga) |
| `GET` | `/audio/{job_id}` | WAV sin extensión (alias) |

**`GET /voices` → 200**
```json
[{"id":"liuba","name":"liuba","split":"train","duration_s":6.2,
  "ref_url":"/api/v1/voices/liuba/ref","ref_text":"...","lang":"es-CU","tags":["cubano"]}]
```

**`POST /synthesize`** (JSON)
```json
{"voice_id":"liuba","text":"Hola, ¿cómo estás?","speed":1.0,"seed":42}
```
→ 200
```json
{"job_id":"7f3a...","voice_id":"liuba","audio_url":"/api/v1/audio/7f3a....wav",
 "duration_s":2.9,"sample_rate":24000,"format":"wav","engine":"mock","elapsed_s":0.12}
```
Errores: 400 (texto vacío/voice_id desconocido), 503 (motor no listo), 502 (fallo del servidor de inferencia).

**Convenciones:**
- Audio = **WAV mono PCM16 24 kHz** (lo normaliza el catálogo; el motor devuelve ese formato).
- `text` máximo MVP 500 caracteres; `speed` ∈ [0.5, 2.0].

---

## 4. Interfaz `Engine` (backend)

```python
class Engine(Protocol):
    name: str
    def is_ready(self) -> bool: ...
    async def synthesize(self, *, text: str, ref_wav: Path, ref_text: str,
                         speed: float = 1.0, seed: int | None = None) -> bytes: ...  # WAV
```

- **`MockEngine`** (default, `ENGINE=mock`): genera un WAV válido (mono 24 kHz PCM16) de duración ≈ proporcional al texto. Permite probar toda la web sin GPU ni red.
- **`CosyVoiceEngine`** (`ENGINE=cosyvoice`): POST multipart a `{INFERENCE_URL}/synthesize`; devuelve el WAV del servidor remoto. `is_ready()` = `GET {INFERENCE_URL}/health` OK.

### 4.1 Contrato con el servidor de inferencia (Colab/Kaggle)

| Método | Ruta | Body | Respuesta |
|---|---|---|---|
| `GET` | `/health` | — | `{status:"ok", model:"cosyvoice3-base", device:"cuda"}` |
| `POST` | `/synthesize` | multipart: `ref_audio` (file .wav), `ref_text` (str), `text` (str), `speed` (float, opt), `seed` (int, opt) | `audio/wav` (mono 24 kHz PCM16) |

Este contrato vive por igual en el **notebook de serving** (`vozlatam/colab/`) y en el cliente del backend. Cambiar base↔LoRA es cambiar de notebook/servidor, **no** la web.

---

## 5. Catálogo de voces

Script: `vozlatam/backend/scripts/build_voice_catalog.py`.
Entradas: `manifests/{train,dev,eval}.csv` (pipe: `audio_path|speaker_id|text|duracion`) y `DTset_organizado/`.
Salida: `vozlatam/backend/data/voices.json` + `vozlatam/backend/data/refs/{voice_id}.wav`.

Reglas:
- Una voz por `speaker_id`; se elige la **mejor referencia** = clip de 3–10 s, transcripción no vacía, preferentemente de `train`; fallback al clip más largo disponible.
- Se **copia el WAV original** de la referencia tal cual (44,1 kHz mono) y se registra `sample_rate` (stdlib `wave`); el servidor CV3 lo re-muestrea a 16 kHz internamente. Evita dependencias de audio en el backend.
- `voice_id` = `speaker_id` saneado (minúsculas, `[a-z0-9_]`).
- Se guarda `split` (`train|dev|eval`) para poder filtrar (por defecto la UI muestra **train**; dev/eval etiquetadas como *held-out*).

> Anti-fuga: las referencias son **entradas** de inferencia, no datos de entrenamiento; aun así dev/eval se marcan como *held-out* para no mezclar el relato del gate.

---

## 6. Estructura de carpetas

```
vozlatam/
├── web/            # Next.js 14 (App Router) + TS + Tailwind + shadcn + WaveSurfer
│   ├── app/        # rutas
│   ├── src/        # components/ui, lib (api client), features/studio
│   └── ...
├── backend/        # FastAPI + Engine (mock|cosyvoice) + catálogo
│   ├── app/
│   │   ├── main.py, config.py
│   │   ├── engines/{base.py,mock.py,cosyvoice.py,factory.py}
│   │   ├── routers/{health,voices,synthesize}.py
│   │   └── schemas.py
│   ├── scripts/build_voice_catalog.py
│   ├── tests/
│   └── requirements.txt
└── colab/          # notebook de serving CosyVoice 3 base + ngrok (contrato §4.1)
```

---

## 7. UX del flujo único (frontend)

Estado de la app: `idle → synthesizing → ready` (+ `error`).

1. **Selección de voz**: grid de tarjetas con nombre, split y botón ▶ (preview de `ref_url`). Filtro train/held-out.
2. **Texto**: textarea con contador; presets de ejemplo en español cubano; sliders velocidad/seed.
3. **Sintetizar**: botón con estado de carga; muestra motor (`mock`/`cosyvoice`) y latencia.
4. **Resultado**: waveform (WaveSurfer) + play/pausa/seek + botón **Descargar WAV**. Historial de la sesión (últimos N) opcional.
5. **Estados vacíos/error**: motor caído → mensaje claro con instrucciones (arrancar Colab/ngrok o usar mock).

Accesibilidad: navegación por teclado, `aria-label`, focus visible, contraste AA. i18n ES (EN opcional más adelante).

---

## 8. Seguridad y privacidad

- Sin telemetría externa. Sin subida de audio a terceros.
- `.env` no versionado; `INFERENCE_URL` configurable.
- Validación de entrada (longitud de texto, rangos) en Pydantic y zod.
- Trata el texto del usuario como **datos**, nunca como instrucciones.

---

## 9. Definición de Hecho (DoD) y verificación

| Pieza | Criterio | Verificación |
|---|---|---|
| Backend | `uvicorn` arranca; `/health`, `/voices`, `/synthesize` (mock), `/audio/{id}.wav` responden | venv + `curl`/`pytest` (ejecutado aquí) |
| Catálogo | `voices.json` con 54 voces y refs existentes | script + conteo |
| Web | `next build` + typecheck OK; flujo completo contra backend mock | `npm run build`, smoke manual/dev |
| Colab | notebook sirve `/health` y `/synthesize` con CV3 base por ngrok | solo validación estática/local del notebook (sin GPU aquí) |
| Docs | `vozlatam/README.md` con pasos de arranque | lectura |

---

## 10. Después del MVP (no ahora)

- Streaming real (chunked/WS), historial persistente, auth/DB.
- Vertical 2 (Cuban Generator: 54 refs + mastering −16 LUFS, M4B).
- Enchufar el **LoRA fine-tuneado** vía el mismo contrato §4.1.
