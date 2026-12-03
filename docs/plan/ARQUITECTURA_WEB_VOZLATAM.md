# ARQUITECTURA WEB VOZLATAM — Platform Multi-Vertical TTS (2025-2026)

> **Versión:** 1.0 (Nov 2026)  
> **Fuentes:** Investigación primaria a repos oficiales, docs Next.js 14, FastAPI, Pydantic v2, SQLModel, Celery, NextAuth v5, shadcn-ui/Radix UI, WaveSurfer.js, pgvector, Vercel, Supabase, Colab/Kaggle T4.  
> **Objetivo:** Documento técnico único para construir la web VozLatam cubriendo **8 verticales TTS** con stack: **Next.js 14 (App Router) + React 18 + TypeScript + Tailwind + Framer Motion** | **FastAPI + Pydantic v2 + SQLModel + Celery/Redis** | **Auth: NextAuth v5 (email 6-dígitos)** | **Deploy: Vercel + Colab/Kaggle T4 + Supabase/Neon**.

---

## 1. Visión General de Verticales

| Vertical | Propósito Core | Usuarios Objetivo | Complejidad UI | Jobs Largos |
|----------|----------------|-------------------|----------------|-------------|
| **1. Voice Studio** | Voice Design (prompt natural), Zero-shot cloning, Blending, Colecciones git-like | Creadores, devs, investigadores | Alta (editor, matrix, tree) | Fine-tune LoRA rank 8 (~15 min) |
| **2. Cuban Generator** | Catálogo 54 refs + 6 diseñadas, síntesis streaming, mastering -16 LUFS, M4B capítulos | Creadores contenido cubano | Media (grid, SSML, mastering) | Síntesis batch, mastering |
| **3. Document Studio** | PDF/DOCX/EPUB → Parse (Gemini) → RAG → Auto-mode → Timeline Editor → M4B | Autores, publishers, educadores | Muy alta (timeline waveform, capítulos) | Parse documento, generación audiolibro |
| **4. Voice Banking** | Consent flow, audio guiado, LoRA rank 8, SynthID+C2PA, revocación <5 min, SDK AAC | Pacientes ELA/Afasia, clínicas | Alta (wizard, quality meter, monitor) | Fine-tune LoRA, watermarking |
| **5. Audio Description** | Video → PySceneDetect → Gemini → WhisperX → Sync engine → Mastering → WCAG 2.1 AA | Broadcasters, streamers, compliance | Muy alta (video player, sync timeline, WCAG) | Scene detect, AD generation, sync |
| **6. Interview Simulator** | 4 personas cubanas, multi-turn CosyVoice 3, prosody radar 8D, feedback gamificado | Diáspora cubana, job seekers | Media (chat, radar chart, feedback) | Síntesis conversacional multi-turn |
| **7. Streamer Tools** | Webhooks Twitch/YT, templates culturales, <150ms, OBS overlay, STS live, analytics | Streamers cubanos/latam | Media (tester, editor, OBS preview) | Síntesis ultra-low latency |
| **8. Synthetic Data** | Pack A 100h, B 500 frases, C 10K IPA, quality gates, HF Dataset, leaderboard, revenue share | Comunidad, investigadores | Media (builder, gates, leaderboard) | Generación batch 1000+ utterances |

---

## 2. Arquitectura Frontend (Next.js 14 App Router)

### 2.1 Estructura de Carpetas — Feature-Sliced Design

```
app/                                    ← App Router routes ONLY
├── (dashboard)/                        ← Route group (org-wide layout)
│   ├── layout.tsx                      ← Shared layout + providers
│   ├── _components/                    ← Vertical-scoped UI components
│   ├── _hooks/                         ← Feature hooks (useVoiceStudio, etc.)
│   ├── _services/                      ← API calls (fetch wrapper + React Query)
│   └── verticals/                      ← 8 vertical sub-folders
│       ├── voice-studio/
│       │   ├── page.tsx                ← Server Component entry
│       │   ├── components/             ← Client components
│       │   │   ├── PromptComposer.tsx
│       │   │   ├── CloningUploader.tsx
│       │   │   ├── BlendingMatrix.tsx
│       │   │   ├── CollectionTree.tsx
│       │   │   └── AudioPlayerStreaming.tsx
│       │   └── hooks/
│       ├── cuban-generator/
│       ├── document-studio/
│       ├── voice-banking/
│       ├── audio-description/
│       ├── interview-simulator/
│       ├── streamer-tools/
│       └── synthetic-data/
├── (auth)/                             ← Route group auth pages
│   ├── login/page.tsx
│   ├── verify/page.tsx
│   └── callback/page.tsx
├── api/                                ← Next.js API routes (proxy si necesario)
├── providers.tsx                       ← ThemeProvider, QueryClientProvider, FeatureFlagsProvider
├── middleware.ts                       ← Auth protection + i18n routing
├── globals.css                         ← Tailwind + CSS variables
└── layout.tsx                          ← Root layout (html, body, providers)

src/                                    ← Code OUTSIDE app/
├── components/
│   └── ui/                             ← shadcn-ui + Radix UI design system
│       ├── button.tsx
│       ├── input.tsx
│       ├── slider.tsx
│       ├── card.tsx
│       ├── dialog.tsx
│       ├── dropdown-menu.tsx
│       ├── tabs.tsx
│       ├── waveform/                   ← WaveSurfer.js wrapper
│       ├── audio-player/               ← Web Audio API + MSE streaming
│       ├── charts/                     ← Recharts radar/line/bar
│       └── editor/                     ← Monaco/Shiki for SSML, Jinja2, YAML
├── lib/                                ← Cross-cutting utilities
│   ├── auth.ts                         ← NextAuth config
│   ├── api.ts                          ← Fetch wrapper + error handling
│   ├── query-client.ts                 ← React Query config
│   ├── utils.ts                        ← cn(), format, date, audio helpers
│   ├── websocket.ts                    ← WS connection manager + reconnection
│   └── i18n.ts                         ← next-intl config
├── features/                           ← Business capabilities (opcional)
│   └── verticals/                      ← Mirror app/verticals if monolith
├── hooks/                              ← Shared hooks (useAudioStream, useDebounce)
└── types/                              ← Shared TypeScript types (mirror Pydantic)
```

**Convenciones clave:**
- Carpetas privadas con `_` excluídas del routing
- Route groups `(folder)` organizan sin afectar URLs
- `page.tsx` = Server Component por defecto; `"use client"` solo donde haga falta (interactividad, hooks, WebSocket)
- Imports absolutos vía `@/` alias: `@/components/ui`, `@/lib`, `@/features/verticals/voice-studio`
- i18n routing con `next-intl`: `/es/voice-studio`, `/en/voice-studio`

### 2.2 State Management

| Tipo | Librería | Uso | Patrón |
|------|----------|-----|--------|
| **Local UI state** | **Zustand** | Form state, audio player controls, UI toggles, blending matrix sliders | Store mínimo sin provider; `create<State>()((set) => ({...}))` |
| **Server state** | **React Query (TanStack v5)** | Caching, background refetch, mutations, optimistic updates | `useQuery`, `useMutation`, `queryClient.invalidateQueries()` |
| **Derived state** | **Jotai** (alternativa) | Estado atómico compartido entre componentes no-relacionados | `atom()`, `useAtom()` |
| **Audio streaming** | Custom hook + Web Audio API | Buffer management, chunk queue, playback position sync | `useAudioStream(wsUrl)` → returns `{play, pause, seek, buffer}` |

**Patrón data fetching:** Server Components (`page.tsx`) fetch data inicial → pasan como props → Client Components manejan estado local e interactividad.

### 2.3 Audio Playback Streaming (<150ms preview)

**Stack:** WebSocket binary (Opus/PCM) → Web Audio API + MediaSource Extensions (MSE) → `AudioContext.decodeAudioData` → `AudioBufferSourceNode`

```typescript
// src/lib/websocket.ts
export class AudioStreamManager {
  private ws: WebSocket | null = null;
  private audioCtx: AudioContext;
  private sourceNode: AudioBufferSourceNode | null = null;
  private chunkQueue: Float32Array[] = [];
  private isPlaying = false;

  connect(url: string) {
    this.ws = new WebSocket(url);
    this.ws.binaryType = 'arraybuffer';
    this.ws.onmessage = (e) => this.handleChunk(e.data);
  }

  private async handleChunk(data: ArrayBuffer) {
    const audioBuffer = await this.audioCtx.decodeAudioData(data);
    this.chunkQueue.push(new Float32Array(audioBuffer.getChannelData(0)));
    if (!this.isPlaying) this.schedulePlayback();
  }

  private schedulePlayback() {
    if (this.chunkQueue.length === 0) return;
    this.isPlaying = true;
    const chunk = this.chunkQueue.shift()!;
    this.sourceNode = this.audioCtx.createBufferSource();
    const buffer = this.audioCtx.createBuffer(1, chunk.length, this.audioCtx.sampleRate);
    buffer.copyToChannel(chunk, 0);
    this.sourceNode.buffer = buffer;
    this.sourceNode.connect(this.audioCtx.destination);
    this.sourceNode.onended = () => this.schedulePlayback();
    this.sourceNode.start(0);
  }
}
```

**Optimizaciones <150ms:**
- Preload primeros 500ms en buffer antes de `start()`
- `currentTime` seeking para scrubbing instantáneo
- Buffer management: max 2s queue, drop-oldest si backpressure
- WaveSurfer.js binding: `wavesurfer.load(mediaStream)` o `wavesurfer.setBuffer(audioBuffer)`

### 2.4 WaveSurfer.js Integration (Timeline Editor)

```typescript
// src/components/ui/waveform/WaveformEditor.tsx
'use client';
import WaveSurfer from 'wavesurfer.js';
import { useEffect, useRef } from 'react';

interface WaveformEditorProps {
  audioUrl?: string;
  regions: Region[];           // {id, start, end, speaker, color}
  onRegionClick: (region: Region) => void;
  onRegionUpdate: (region: Region) => void;
  readOnly?: boolean;
}

export function WaveformEditor({ audioUrl, regions, onRegionClick, onRegionUpdate, readOnly }: WaveformEditorProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wsRef = useRef<WaveSurfer>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    const wavesurfer = WaveSurfer.create({
      container: containerRef.current,
      waveColor: '#3b82f6',
      progressColor: '#1e40af',
      cursorColor: '#ef4444',
      interact: !readOnly,
      plugins: [
        WaveSurfer.regions.create({ dragSelection: !readOnly, snap: 0.1 })
      ]
    });
    wsRef.current = wavesurfer;

    if (audioUrl) wavesurfer.load(audioUrl);

    // Add regions from props
    regions.forEach(r => {
      wavesurfer.addRegion({
        id: r.id, start: r.start, end: r.end,
        color: r.color, drag: !readOnly, resize: !readOnly
      });
    });

    wavesurfer.on('region-click', (region) => onRegionClick(region));
    wavesurfer.on('region-updated', (region) => onRegionUpdate(region));

    return () => wavesurfer.destroy();
  }, []);

  return <div ref={containerRef} className="w-full h-64" />;
}
```

**Features críticas:** regions con speaker labels, zoom horizontal, split/merge regions, crossfade handles, chapter navigator sidebar sync.

### 2.5 Framer Motion Patterns

```typescript
// Vertical transitions
const pageVariants = {
  initial: { opacity: 0, x: 20 },
  animate: { opacity: 1, x: 0, transition: { duration: 0.3, ease: 'easeOut' } },
  exit: { opacity: 0, x: -20, transition: { duration: 0.2 } }
};

// Collection tree (Voice Studio)
const treeVariants = {
  hidden: { opacity: 0, height: 0 },
  visible: { opacity: 1, height: 'auto', transition: { staggerChildren: 0.05 } },
  exit: { opacity: 0, height: 0, transition: { duration: 0.2 } }
};

// Audio player controls
const buttonTap = { scale: 0.95 };
const buttonHover = { scale: 1.02 };
```

---

## 3. Arquitectura Backend (FastAPI + Pydantic v2 + SQLModel + Celery/Redis)

### 3.1 Estructura Modular por Vertical

```
app/
├── main.py                     ← FastAPI app factory
├── core/
│   ├── config.py               ← Pydantic Settings (ya existe)
│   ├── security.py             ← JWT verification, RBAC, rate limiting
│   ├── logging.py              ← structlog + JSON
│   ├── metrics.py              ← Prometheus metrics
│   ├── health.py               ← /health/liveness, /health/ready
│   └── otel.py                 ← OpenTelemetry setup
├── api/
│   ├── v1/
│   │   ├── deps.py             ← Shared dependencies (DB, Redis, User, Org)
│   │   ├── middleware.py       ← Auth, rate limit, logging, tracing
│   │   ├── routers/
│   │   │   ├── voice_studio.py
│   │   │   ├── cuban_generator.py
│   │   │   ├── document_studio.py
│   │   │   ├── voice_banking.py
│   │   │   ├── audio_description.py
│   │   │   ├── interview_simulator.py
│   │   │   ├── streamer_tools.py
│   │   │   └── synthetic_data.py
│   │   └── ws/
│   │       └── audio_proxy.py  ← WebSocket audio streaming proxy
│   └── schemas/                ← Pydantic models request/response
├── models/                     ← SQLModel tables (multi-tenant)
│   ├── organization.py
│   ├── voice_collection.py
│   ├── voice_version.py
│   ├── tts_job.py
│   ├── document_project.py
│   ├── audiobook_chapter.py
│   ├── voice_banking_consent.py
│   ├── ad_project.py
│   ├── interview_session.py
│   ├── streamer_config.py
│   └── synthetic_pack.py
├── services/
│   ├── tts_service.py
│   ├── inference_client.py     ← Resilient HTTPX client + circuit breaker
│   ├── celery_integration.py   ← Celery app + Redis streams progress
│   ├── auth_service.py         ← Consent, RBAC checks
│   ├── gemini_service.py       ← Document parse, AD descriptions
│   ├── pyscenedetect_service.py
│   └── whisperx_service.py
└── tasks/                      ← Celery tasks (separate module for worker)
    ├── voice_studio_tasks.py
    ├── document_studio_tasks.py
    ├── voice_banking_tasks.py
    ├── audio_description_tasks.py
    ├── synthetic_data_tasks.py
    └── base.py                 ← BaseTask con progress tracking
```

### 3.2 Router Pattern (Shared Dependencies)

```python
# app/api/v1/routers/voice_studio.py
from fastapi import APIRouter, Depends, WebSocket, status
from sqlmodel import Session, select
from app.models import VoiceCollection, VoiceVersion
from app.services import tts_service
from app.api.v1.deps import get_db, get_current_user, get_redis

router = APIRouter(prefix="/v1/voice-studio", tags=["voice-studio"])

@router.post("/collections/", response_model=VoiceCollectionRead)
def create_collection(
    payload: VoiceCollectionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    collection = VoiceCollection(**payload.model_dump(), owner_id=user.id)
    db.add(collection)
    db.commit()
    db.refresh(collection)
    return collection

@router.websocket("/ws/record/{collection_id}")
async def websocket_record(
    ws: WebSocket,
    collection_id: str,
    redis = Depends(get_redis),
    user: User = Depends(get_current_user),
):
    await ws.accept()
    # Stream audio chunks to Celery task for processing
    try:
        while True:
            data = await ws.receive_bytes()
            # Queue for background processing
    except WebSocketDisconnect:
        pass
```

### 3.3 WebSocket Audio Streaming Proxy (FastAPI → GPU ngrok → Frontend)

```python
# app/api/ws/audio_proxy.py
import asyncio
from fastapi import WebSocket, WebSocketDisconnect
import websockets
from app.core.config import settings

OPTIMAL_FRAME_MS = 30
MAX_QUEUE_SIZE = 100
HEARTBEAT_INTERVAL = 30

class AudioStreamProxy:
    def __init__(self):
        self.gpu_ws = None
        self.frontend_ws = None
        self.audio_queue = asyncio.Queue(maxsize=MAX_QUEUE_SIZE)
        self.running = False

    async def connect_gpu(self):
        """Connect to GPU worker via ngrok URL (wss://)."""
        gpu_url = settings.f5tts_url.replace("http", "ws") + "/ws/generate"
        self.gpu_ws = await websockets.connect(gpu_url)

    async def connect_frontend(self, ws: WebSocket):
        await ws.accept()
        self.frontend_ws = ws
        self.running = True
        asyncio.create_task(self._frontend_to_gpu())
        asyncio.create_task(self._gpu_to_frontend())
        asyncio.create_task(self._heartbeat())

    async def _frontend_to_gpu(self):
        while self.running:
            try:
                data = await self.frontend_ws.receive_bytes()
                await self.gpu_ws.send(data)
            except WebSocketDisconnect:
                break

    async def _gpu_to_frontend(self):
        while self.running:
            try:
                data = await asyncio.wait_for(self.gpu_ws.recv(), timeout=1.0)
                await self.frontend_ws.send_bytes(data)
            except (asyncio.TimeoutError, WebSocketDisconnect):
                break

    async def _heartbeat(self):
        while self.running:
            await asyncio.sleep(HEARTBEAT_INTERVAL)
            if self.gpu_ws and self.frontend_ws:
                try:
                    await self.gpu_ws.send(b'')
                    await self.frontend_ws.send_bytes(b'')
                except:
                    break

@router.websocket("/ws/audio-proxy/{session_id}")
async def audio_proxy_ws(ws: WebSocket, session_id: str):
    proxy = AudioStreamProxy()
    await proxy.connect_gpu()
    await proxy.connect_frontend(ws)
    try:
        await proxy._heartbeat()
    except WebSocketDisconnect:
        proxy.running = False
```

**Chunk size:** 20-50ms frames (Opus 16kbps ≈ 40-100 bytes/frame)  
**Backpressure:** Queue max 100 frames, drop-oldest strategy  
**Reconexión:** Cliente exponential backoff; servidor trackea sequence number para gap detection

### 3.4 Celery Tasks para Jobs Largos + Redis Streams Progress

```python
# app/tasks/base.py
from celery import shared_task, current_task
from sqlmodel import Session, create_engine
from app.core.config import settings
import redis, time, json

engine = create_engine(settings.db_url)
redis_client = redis.from_url(settings.redis_url)
PROGRESS_STREAM = "tts:jobs:progress"

class ProgressTask:
    def __init__(self, job_id: str, total_steps: int):
        self.job_id = job_id
        self.total_steps = total_steps

    def update(self, step: int, description: str, meta: dict = None):
        percent = int(step / self.total_steps * 100)
        payload = {
            "job_id": self.job_id,
            "status": "PROGRESS",
            "step": step,
            "total": self.total_steps,
            "percent": percent,
            "description": description,
            "meta": json.dumps(meta or {}),
            "timestamp": str(time.time())
        }
        redis_client.xadd(PROGRESS_STREAM, payload)
        # Also update DB for polling fallback
        with Session(engine) as session:
            job = session.get(TTSJob, self.job_id)
            if job:
                job.current_step = step
                job.progress_percent = percent
                job.current_step_description = description
                session.add(job)
                session.commit()

# app/tasks/voice_studio_tasks.py
@shared_task(bind=True, max_retries=3, base=ProgressTask)
def fine_tune_lora(self, job_id: str, config: dict):
    """Fine-tune LoRA rank 8 with progress tracking."""
    progress = ProgressTask(job_id, total_steps=5)
    
    steps = [
        ("Preparando datos", lambda: prep_data(config)),
        ("Entrenando LoRA (1/3)", lambda: train_step1(config)),
        ("Entrenando LoRA (2/3)", lambda: train_step2(config)),
        ("Validando convergencia", lambda: validate(config)),
        ("Guardando modelo + export ONNX", lambda: save_export(config))
    ]
    
    for i, (desc, fn) in enumerate(steps, 1):
        if self.request.stop:
            return {"status": "cancelled"}
        result = fn()
        progress.update(i, desc, {"result": str(result)})
    
    return {"status": "SUCCESS", "model_path": result}
```

**Redis Streams consumer (Frontend SSE/WebSocket):**

```python
# app/api/v1/routers/progress.py
from fastapi import APIRouter, Request
import redis

router = APIRouter(prefix="/v1/progress", tags=["progress"])
redis_client = redis.from_url(settings.redis_url)

@router.get("/stream/{job_id}")
async def progress_stream(request: Request, job_id: str):
    """Server-Sent Events para progress real-time."""
    async def event_generator():
        last_id = "0"
        while True:
            if await request.is_disconnected():
                break
            streams = redis_client.xread({f"tts:jobs:progress": last_id}, count=1, block=1000)
            if streams:
                for stream, messages in streams:
                    for msg_id, data in messages:
                        last_id = msg_id
                        yield f"data: {json.dumps(data)}\n\n"
            await asyncio.sleep(0.5)
    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

### 3.5 Hot Model Cache (LoRA en VRAM) — Estrategia vLLM Serve

| Estrategia | Descripción | T4 16GB | Cold Start | LoRA Swap |
|------------|-------------|---------|------------|-----------|
| **vLLM Serve (REC)** | `--lora-modules` + `--max-num-seqs 4` + `--gpu-memory-utilization 0.9` | ✅ Óptimo | ~30s inicial | ~1-2s |
| Worker persistente Colab | FastAPI interno + ngrok | ✅ | 10-30s cada request | Manual reload |
| Triton Inference Server | Model repository + ensemble | ⚠️ Overhead | >1min | Config reload |

**Recomendación producción:** vLLM serve con LoRA pre-cargados.

```bash
# Iniciar vLLM en Colab/Kaggle/GPU server
vllm serve /models/Fun-CosyVoice3-0.5B \
  --lora-modules santiaguero_lora=/models/lora/santiaguero \
  --max-num-seqs 4 \
  --gpu-memory-utilization 0.9 \
  --dtype float16 \
  --port 8000
```

```python
# app/services/inference_client.py - HTTPX client hacia vLLM
import httpx
from pybreaker import CircuitBreaker
from tenacity import retry, stop_after_attempt, wait_exponential

gpu_breaker = CircuitBreaker(fail_max=5, reset_timeout=120)

class InferenceClient:
    def __init__(self, base_url: str):
        self.client = httpx.AsyncClient(
            base_url=base_url,
            timeout=httpx.Timeout(connect=10.0, read=120.0),
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=5)
        )
    
    @gpu_breaker
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def generate(self, prompt: str, lora_name: str, stream: bool = False):
        try:
            resp = await self.client.post(
                "/v1/generate",
                json={"prompt": prompt, "lora_request": {"lora_name": lora_name}, "stream": stream}
            )
            resp.raise_for_status()
            return resp
        except (httpx.ConnectError, httpx.HTTPStatusError):
            return await self._fallback_mock(prompt)
    
    async def stream_generate(self, prompt: str, lora_name: str):
        async with self.client.stream("POST", "/v1/generate", json={...}) as resp:
            async for chunk in resp.aiter_bytes(4096):
                yield chunk
```

### 3.6 Base de Datos (PostgreSQL + pgvector + SQLModel) Multi-Tenant

```python
# app/models/voice_collection.py
from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
import uuid

class VoiceCollection(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str
    description: Optional[str] = None
    is_public: bool = False
    owner_id: uuid.UUID = Field(foreign_key="user.id")
    organization_id: uuid.UUID = Field(foreign_key="organization.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Git-like versioning
    default_branch: str = "main"
    versions: List["VoiceVersion"] = Relationship(back_populates="collection")

class VoiceVersion(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    collection_id: uuid.UUID = Field(foreign_key="voicecollection.id")
    branch: str
    commit_hash: str
    lora_rank: int
    lora_alpha: int
    vram_usage_mb: int
    training_steps: int
    metrics: dict  # JSON: WER, UTMOS, SIM, MOS
    parent_version_id: Optional[uuid.UUID] = Field(default=None, foreign_key="voiceversion.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    collection: VoiceCollection = Relationship(back_populates="versions")

# pgvector para voice search
class VoiceEmbedding(SQLModel, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    voice_id: uuid.UUID = Field(foreign_key="voice.id")
    embedding: List[float] = Field(sa_column=Column(Vector(512)))  # pgvector
    model_name: str  # "clap", "wavlm", "ecapa"
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

**RLS (Row Level Security) multi-tenant:**

```sql
ALTER TABLE voice_collection ENABLE ROW LEVEL SECURITY;
CREATE POLICY org_isolation ON voice_collection
USING (organization_id = current_setting('app.current_org_id')::uuid);
```

### 3.7 Auth: NextAuth v5 JWT Verification en FastAPI

```python
# app/core/security.py
from fastapi import HTTPException, Depends, Request
from fastapi.security import HTTPBearer
from jose import JWTError, jwt
import httpx, time

http_bearer = HTTPBearer(auto_error=False)
JWKS_CACHE = {}
JWKS_CACHE_TTL = 3600

async def get_jwks(jwks_url: str):
    now = time.time()
    if jwks_url in JWKS_CACHE and now - JWKS_CACHE[jwks_url]["time"] < JWKS_CACHE_TTL:
        return JWKS_CACHE[jwks_url]["keys"]
    async with httpx.AsyncClient() as client:
        resp = await client.get(jwks_url)
        keys = resp.json()["keys"]
    JWKS_CACHE[jwks_url] = {"keys": keys, "time": now}
    return keys

async def verify_nextauth_jwt(token: str, jwks_url: str, issuer: str):
    try:
        keys = await get_jwks(jwks_url)
        payload = jwt.decode(token, keys, algorithms=["RS256"], issuer=issuer, audience="vozlatam")
        return payload
    except JWTError:
        raise HTTPException(401, "Invalid token")

async def get_current_user(
    credentials = Depends(http_bearer),
    request: Request = None
):
    if not credentials:
        raise HTTPException(401, "Missing credentials")
    payload = await verify_nextauth_jwt(credentials.credentials, settings.NEXTAUTH_JWKS_URL, settings.NEXTAUTH_ISSUER)
    request.state.user = {
        "id": payload["sub"],
        "email": payload["email"],
        "role": payload.get("role", "user"),
        "org_id": payload.get("org_id")
    }
    return request.state.user

def require_role(*allowed_roles):
    def dep(user = Depends(get_current_user)):
        if user["role"] not in allowed_roles:
            raise HTTPException(403, "Insufficient permissions")
        return user
    return dep

# RBAC roles: "user", "admin", "voice_banking_approved"
# voice_banking_approved requiere consentimiento firmado + no revocado
async def voice_banking_approved(user = Depends(get_current_user), db = Depends(get_db)):
    if user["role"] != "voice_banking_approved":
        raise HTTPException(403, "Voice banking consent required")
    consent = await get_active_consent(user["id"], db)
    if not consent or consent.revoked_at:
        raise HTTPException(403, "Consent revoked or missing")
    return user
```

### 3.8 Rate Limiting: Token Bucket por API Key + IP

```python
# app/core/rate_limit.py
import asyncio, time
from collections import defaultdict
from fastapi import Request, HTTPException

class TokenBucket:
    def __init__(self, capacity: int, refill_rate: float):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self.last_refill = time.time()
        self.locks = defaultdict(asyncio.Lock)

    async def consume(self, key: str) -> bool:
        async with self.locks[key]:
            now = time.time()
            elapsed = now - self.last_refill
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
            self.last_refill = now
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False

# Global buckets
api_key_buckets = defaultdict(lambda: TokenBucket(100, 10/60))   # 100 req / 10s per key
ip_buckets = defaultdict(lambda: TokenBucket(50, 5/60))           # 50 req / 10s per IP

async def check_rate_limit(request: Request, api_key: str):
    key_ok = await api_key_buckets[f"api_key:{api_key}"].consume(key)
    ip_ok = await ip_buckets[f"ip:{request.client.host}"].consume(ip)
    if not key_ok or not ip_ok:
        raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": "60"})
```

---

## 4. Componentes UI Críticos por Vertical (Librerías Confirmadas)

| Vertical | Componente Crítico | Librería npm (versión) | Docs URL |
|----------|-------------------|------------------------|----------|
| **Voice Studio** | Prompt Composer autocomplete | `@codemirror/autocomplete` 6.x | https://codemirror.net/docs/guide/autocomplete.html |
| | Cloning Uploader (waveform) | `wavesurfer.js` 7.x + React wrapper | https://wavesurfer-js.org/docs/ |
| | Blending Matrix (8D sliders) | `@radix-ui/react-slider` 1.x + Zustand | https://www.radix-ui.com/primitives/docs/components/slider |
| | Collection Tree (git-like) | `@dnd-kit/core` 6.x + `@dnd-kit/tree` | https://dndkit.com/docs/tree-view |
| | Diff visual versiones | `diff2html` 3.x | https://diff2html.xyz/ |
| **Cuban Generator** | Speaker Cards Grid (54+6) | `@tanstack/react-virtual` 3.x | https://tanstack.com/virtual |
| | SSML Editor + snippets | `monaco-editor` 0.47.x + `shiki` 1.x | https://microsoft.github.io/monaco-editor/ |
| | Mastering Controls LUFS | `web-audio-api` + custom meter | https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API |
| **Document Studio** | File Dropzone multi-format | `react-dropzone` 14.x | https://react-dropzone.js.org/ |
| | Timeline Waveform Editor | `wavesurfer.js` 7.x + regions plugin | https://wavesurfer-js.org/docs/plugins/regions.html |
| | Chapter Navigator (tree) | `@dnd-kit/tree` + `@radix-ui/react-collapsible` | |
| | RAG Chat Panel | `ai` 3.x (Vercel AI SDK) | https://sdk.vercel.ai/docs |
| **Voice Banking** | Consent Wizard multi-step | `react-hook-form` 7.x + `zod` 3.x + `@radix-ui/react-dialog` | https://react-hook-form.com/ |
| | Audio Quality Meter (RMS/THD) | `web-audio-api` analyser node | https://developer.mozilla.org/en-US/docs/Web/API/AnalyserNode |
| | LoRA Training Monitor | `recharts` 2.x (live loss curve) | https://recharts.org/ |
| | Revoke Button 2FA | `@radix-ui/react-alert-dialog` | https://www.radix-ui.com/primitives/docs/components/alert-dialog |
| **Audio Description** | Video Player + scene markers | `video.js` 8.x + `videojs-markers` | https://videojs.com/ |
| | Description Editor (timeline) | `wavesurfer.js` regions + custom text blocks | |
| | Sync Engine (time-stretch/ducking) | `tone.js` 14.x / `webaudio-tinysynth` | https://tonejs.github.io/ |
| | WCAG 2.1 AA Checklist | `axe-core` 4.x (programmatic) | https://github.com/axe-core/axe-core |
| **Interview Simulator** | Persona Selector cards | `@radix-ui/react-avatar` + custom | |
| | Conversation View (streaming bubbles) | `react-query` + custom WebSocket hook | |
| | Prosody Radar Chart (8D) | `recharts` 2.x `RadarChart` | https://recharts.org/en-US/api/RadarChart |
| | Feedback Cards (gamification) | `@radix-ui/react-accordion` + badges | |
| **Streamer Tools** | Webhook Tester (payload inspector) | `monaco-editor` JSON mode + `jsonpath` | |
| | Template Editor Jinja2 | `monaco-editor` + `jinja2` syntax (custom) | |
| | OBS Browser Source Preview | `iframe` sandbox + `postMessage` | https://obsproject.com/docs/browser-source |
| | Analytics Dashboard | `recharts` funnel + `date-fns` | |
| **Synthetic Data** | Pack Builder (YAML config) | `monaco-editor` YAML + `js-yaml` 4.x | |
| | Quality Gates Table | `@tanstack/react-table` 8.x | https://tanstack.com/table |
| | Leaderboard Embed | iframe o custom `recharts` sorting | |
| | Revenue Share Calculator | `react-hook-form` + sliders | |

### Librerías Transversales (Base del Design System)

| Categoría | Librería | Versión | Propósito |
|-----------|----------|---------|-----------|
| **UI Primitives** | `shadcn-ui` + `@radix-ui/*` | latest | Accessible, unstyled components |
| **Styling** | `tailwindcss` 3.4 + `tailwind-merge` + `clsx` | 3.x | Utility-first, dark mode |
| **Animation** | `framer-motion` 11.x | 11.x | Layout, gestures, transitions |
| **State (Client)** | `zustand` 4.x | 4.x | Minimal local state |
| **State (Server)** | `@tanstack/react-query` 5.x | 5.x | Caching, mutations, invalidation |
| **Forms** | `react-hook-form` 7.x + `zod` 3.x | 7.x/3.x | Validation mirror Pydantic |
| **Drag & Drop** | `@dnd-kit/core` 6.x | 6.x | Accessible, headless |
| **Charts** | `recharts` 2.x | 2.x | Radar, line, bar, funnel |
| **Syntax Highlight** | `shiki` 1.x + `monaco-editor` 0.47 | 1.x/0.47 | SSML, Jinja2, YAML, code |
| **Audio** | `wavesurfer.js` 7.x + `opus-recorder` | 7.x | Waveform, regions, streaming |
| **i18n** | `next-intl` 3.x | 3.x | App Router compatible, ES/EN |
| **Auth** | `next-auth` 5.x (beta) | 5.x | Email 6-digit code, JWT |
| **Rate Limit (FE)** | `@upstash/ratelimit` + `@upstash/redis` | latest | Sliding window |
| **Testing** | `vitest` + `playwright` + `axe-core` | latest | Unit, e2e, accessibility |
| **Date/Number** | `date-fns` 3.x + `intl` native | 3.x | Locale-aware formatting |

---

## 5. Deploy & CI/CD

### 5.1 Vercel (Frontend) + GitHub Actions

```yaml
# .github/workflows/ci.yml
name: CI/CD

on: [push, pull_request]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'pnpm' }
      - run: pnpm install --frozen-lockfile
      - run: pnpm lint
      - run: pnpm typecheck

  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'pnpm' }
      - run: pnpm install --frozen-lockfile
      - run: pnpm test
      - run: pnpm test:e2e

  build:
    needs: [lint, test]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'pnpm' }
      - run: pnpm install --frozen-lockfile
      - run: pnpm build

  deploy-preview:
    needs: build
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
          scope: ${{ secrets.VERCEL_ORG_ID }}

  deploy-production:
    needs: build
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
          vercel-args: '--prod'
```

### 5.2 Docker Multi-Stage Backend

```dockerfile
# backend/Dockerfile
# Stage 1: Builder
FROM python:3.11-slim AS builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml poetry.lock* ./
RUN pip install poetry && poetry config virtualenvs.create false && poetry install --only main --no-interaction --no-root
COPY . .

# Stage 2: Runtime
FROM python:3.11-slim AS runtime
RUN groupadd --gid 1000 appuser && useradd --uid 1000 --gid 1000 --create-home appuser
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /app .
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD curl -f http://localhost:8000/health/liveness || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 5.3 docker-compose.yml (Local Dev)

```yaml
# docker-compose.yml
version: "3.9"
services:
  api:
    build: ./backend
    ports: ["8000:8000"]
    environment:
      - DATABASE_URL=postgres://postgres:postgres@db/vozlatam
      - REDIS_URL=redis://redis:6379/0
      - F5TTS_URL=http://host.docker.internal:8000  # ngrok tunnel
    depends_on:
      db: { condition: service_healthy }
      redis: { condition: service_healthy }
    volumes: ["./data:/app/data", "./audio_out:/app/audio_out"]

  worker:
    build: ./backend
    command: celery -A app.tasks worker -l INFO -Q default,voice_studio,document_studio,voice_banking,audio_description,synthetic_data
    environment:
      - DATABASE_URL=postgres://postgres:postgres@db/vozlatam
      - REDIS_URL=redis://redis:6379/0
      - F5TTS_URL=http://host.docker.internal:8000
    depends_on: [redis]
    volumes: ["./data:/app/data"]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
    healthcheck: { test: ["CMD", "redis-cli", "ping"], interval: 10s, timeout: 3s, retries: 3 }

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=vozlatam
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
    ports: ["5432:5432"]
    healthcheck: { test: ["CMD-SHELL", "pg_isready -U postgres"], interval: 10s, timeout: 3s, retries: 5 }

  prometheus:
    image: prom/prometheus
    ports: ["9090:9090"]
    volumes: ["./monitoring/prometheus:/etc/prometheus"]

  grafana:
    image: grafana/grafana
    ports: ["3000:3000"]
    environment: { GF_SECURITY_ADMIN_PASSWORD: admin }
```

### 5.4 Colab/Kaggle Notebooks Versionados

- Notebooks en `notebooks/` (git-tracked)
- `papermill` para CI: `papermill notebook.ipynb output.ipynb -p GPU_TYPE T4 -p STEPS 4000`
- `nbconvert` export HTML/PDF para artefactos
- DVC para versionar datasets/modelos grandes

### 5.5 Supabase Migrations + Secrets

```sql
-- supabase/migrations/001_initial.sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE NOT NULL,
  role TEXT CHECK (role IN ('user','admin','voice_banking_approved')) DEFAULT 'user',
  organization_id UUID REFERENCES organizations(id),
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE organizations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL,
  plan TEXT DEFAULT 'free',
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE voice_embeddings (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  voice_id UUID NOT NULL,
  embedding VECTOR(512) NOT NULL,
  model_name TEXT NOT NULL,
  user_id UUID REFERENCES users(id),
  created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX ON voice_embeddings USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- RLS
ALTER TABLE voice_collection ENABLE ROW LEVEL SECURITY;
CREATE POLICY org_isolation ON voice_collection USING (organization_id = current_setting('app.current_org_id')::uuid);
```

**Secrets management:**
- Vercel: `VERCEL_URL`, `POSTGRES_URL`, `REDIS_URL`, `NEXTAUTH_SECRET`, `NEXTAUTH_JWKS_URL`
- GitHub Actions: `secrets.VERCEL_TOKEN`, `secrets.POSTGRES_URL`, `secrets.SUPABASE_KEY`
- `.env.example` committed; `.env.local` gitignored

---

## 6. Accesibilidad & i18n (WCAG 2.1 AA Obligatorio)

### 6.1 WCAG 2.1 AA Checklist (Automatizado en CI)

```json
// axe-config.json
{
  "urls": ["http://localhost:3000/**"],
  "rules": [
    {"id": "color-contrast", "enabled": true},
    {"id": "image-alt", "enabled": true},
    {"id": "heading-order", "enabled": true},
    {"id": "label", "enabled": true},
    {"id": "button-name", "enabled": true},
    {"id": "link-name", "enabled": true},
    {"id": "audio-description", "enabled": true}
  ],
  "runOnly": { "type": "tag", "values": ["wcag2aa", "wcag21aa"] }
}
```

```yaml
# .github/workflows/ci.yml (añadir step)
- name: Axe accessibility testing
  uses: ./github-actions/axe
  with:
    config: './axe-config.json'
```

**Requisitos verticales específicos:**
- **Audio Description:** Genera captions WCAG-compliant automáticamente
- **Todas:** -16 LUFS mastering para niveles consistentes
- **Todas:** Navegación teclado completa, focus visible, ARIA labels
- **Voice Banking:** Consent flow accesible (screen reader friendly)

### 6.2 next-intl (ES/EN) — App Router Compatible

```typescript
// next.config.mjs
import nextIntl from "next-intl/plugin";
const withNextIntl = nextIntl();
export default withNextIntl({
  defaultLocale: "es",
  localePrefix: "always",
  locales: ["es", "en"]
});
```

```typescript
// middleware.ts
import createMiddleware from "next-intl/middleware";
export default createMiddleware({ locales: ["es", "en"], defaultLocale: "es" });
export const config = { matcher: ["/((?!api|_next|.*\\..*).*)"] };
```

```typescript
// Uso en componentes
import { useTranslations } from "next-intl";
export function VoiceStudioHeader() {
  const t = useTranslations("voiceStudio");
  return <h1>{t("title")}</h1>;
}
```

**Routing:** `/es/voice-studio`, `/en/voice-studio`  
**Formatting:** `date-fns` + `Intl.NumberFormat` / `Intl.DateTimeFormat` per locale

---

## 7. Decisiones vs Alternativas (Resumen)

| Área | Decisión | Justificación | Alternativas Evaluadas |
|------|----------|---------------|------------------------|
| **Frontend Framework** | Next.js 14 App Router | SSR/SSG híbrido, Server Actions, streaming, SEO, edge | Remix, Astro, Vite+SSR |
| **UI Kit** | shadcn-ui + Radix UI | Accesible, unstyled, Tailwind nativo, composable | Chakra UI, Mantine, Headless UI |
| **State (Client)** | Zustand | Mínimo, sin provider, TypeScript first | Jotai, Redux Toolkit, React Context |
| **State (Server)** | TanStack Query v5 | Caching, deduping, background refetch, mutations | SWR, RTK Query, Apollo |
| **Audio Streaming** | WebSocket binary + MSE | <150ms latency, binary frames, Web Audio API control | SSE, WebRTC DataChannels, Socket.IO |
| **Waveform Editor** | WaveSurfer.js 7.x | Regions, markers, zoom, plugins, React wrapper | Tone.js, custom Canvas, Wavesurfer v6 |
| **Auth** | NextAuth v5 (email 6-dígitos) | Sin magic link, JWT httpOnly, JWKS verification, rate limit | Clerk, Auth0, NextAuth v4 magic links |
| **Backend** | FastAPI + Pydantic v2 + SQLModel | Async nativo, OpenAPI auto, validación estricta, DB ORM | NestJS, Express, Django |
| **Task Queue** | Celery + Redis Streams | Progress real-time, retries, priority queues, scaling | RQ, Dramatiq, BullMQ |
| **GPU Inference** | vLLM serve + LoRA caching | Throughput alto, LoRA swap ~1-2s, FP16, continuous batching | TGI, Triton, worker persistente |
| **Database** | PostgreSQL + pgvector + SQLModel | ACID, vector search, RLS multi-tenant, TypeScript types | MongoDB+Atlas Vector, PlanetScale, Supabase direct |
| **Deploy Frontend** | Vercel | Edge functions, preview deployments, zero-config | Netlify, Cloudflare Pages, AWS Amplify |
| **Deploy Backend** | Docker + GitHub Actions | Multi-stage, non-root, portable, CI/CD nativo | Fly.io, Railway, Render, K8s |
| **GPU Dev** | Colab/Kaggle T4 gratis | $0 cost, 12h/30h semana, ngrok tunnel | Lambda Labs, RunPod, vast.ai (pago) |
| **i18n** | next-intl 3.x | App Router native, type-safe, routing integrado | next-i18next, react-i18next, manual |
| **Accessibility** | axe-core CI + WCAG 2.1 AA | Automated, legal compliance (EAA/ADA), Audio Description requirement | Manual testing, Lighthouse only |

---

## 8. Próximos Pasos Inmediatos (Sprint 0 - Esta Semana)

| # | Acción | Owner | Entregable |
|---|--------|-------|------------|
| **1** | **Scaffold Next.js 14** con App Router, Tailwind, shadcn-ui, providers | Frontend | `vozlatam-web/` repo, `pnpm dev` funciona |
| **2** | **NextAuth v5 email 6-dígitos** + middleware protection + rate limit 3/hora | Frontend | `/login`, `/verify`, `/callback` funcionando |
| **3** | **FastAPI base** con routers vacíos por vertical, deps, health checks | Backend | `uvicorn app.main:app --reload` + `/health/ready` ok |
| **4** | **WebSocket audio proxy** (FastAPI → ngrok GPU → Frontend) | Backend/Frontend | Demo streaming <200ms first-chunk |
| **5** | **Celery + Redis Streams** base task con progress tracking | Backend | Task `test_progress` visible en SSE |
| **6** | **vLLM serve en Colab** con LoRA dummy + ngrok tunnel | ML/Infra | `curl /v1/generate` responde audio |
| **7** | **PostgreSQL + pgvector** schema + Supabase migration 001 | Backend | `alembic upgrade head` ok |
| **8** | **Voice Studio MVP**: Prompt Composer + Cloning Uploader + Audio Player streaming | Frontend | Vertical funcional end-to-end |
| **9** | **Document Studio MVP**: File Dropzone → Parse (Gemini Flash) → RAG chunks preview | Fullstack | PDF upload → markdown chunks visible |
| **10** | **CI/CD GitHub Actions** lint + typecheck + test + build + deploy preview | DevOps | PR abre preview en Vercel |

---

## 9. Referencias Oficiales (Para Auditoría)

| Categoría | Fuente |
|-----------|--------|
| Next.js 14 App Router | https://nextjs.org/docs/app |
| Feature-Sliced Design | https://fsd.how/docs/guides/tech/with-nextjs/ |
| Web Audio API + MSE | https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API |
| Framer Motion | https://www.framer.com/motion/ |
| FastAPI Docs | https://fastapi.tiangolo.com/ |
| FastAPI WebSockets | https://fastapi.tiangolo.com/advanced/websockets/ |
| Pydantic v2 | https://docs.pydantic.dev/latest/ |
| SQLModel + FastAPI | https://sqlmodel.tiangolo.com/tutorial/fastapi/ |
| Celery Documentation | https://docs.celeryq.dev/ |
| Redis Streams | https://redis.io/docs/latest/develop/data-types/streams/ |
| vLLM Documentation | https://vllm.readthedocs.io/ |
| NextAuth v5 | https://next-auth.js.org/get-started/typescript-express |
| shadcn-ui | https://ui.shadcn.dev/ |
| Radix UI Primitives | https://www.radix-ui.com/docs/primitives/overview |
| WaveSurfer.js | https://wavesurfer-js.org/docs/ |
| pgvector | https://github.com/pgvector/pgvector |
| next-intl | https://github.com/amir20/next-intl |
| WCAG 2.1 AA | https://www.w3.org/WAI/WCAG21/ |
| axe-core CI | https://github.com/axe-core/axe-core/tree/main/packages/playwright |

---

## 10. Cómo Mantener Este Documento Vivo

1. **Cada vertical completada** → actualizar §4 (componentes reales vs planeados) y §8 (DoD cumplido).  
2. **Cada benchmark de inferencia** → actualizar §3.5 (vLLM vs Triton vs worker) con números medidos.  
3. **Cada decisión de stack** → añadir entrada en tabla §7 con fecha, métricas, trade-offs.  
4. **Cada paper/lib nuevo relevante** → añadir en §9 con columna "Por qué importa para VozLatam".  
5. **Revisión programada:** Post Voice Studio MVP (Semana 1) — confirmar streaming <150ms y auth flow antes de escalar a Document Studio.

---

> **Este documento es la especificación técnica única para construir la web VozLatam.**  
> **Fuente de verdad:** `github.com/vozlatam/vozlatam` → `ARQUITECTURA_WEB_VOZLATAM.md`  
> **Última actualización:** Nov 2026 — Equipo VozLatam