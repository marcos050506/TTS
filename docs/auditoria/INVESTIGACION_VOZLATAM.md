# VozLatam — Documento de Investigación y Referencias Completas

> **Versión:** 1.0 · Octubre 2026  
> **Autor:** Equipo VozLatam (marcos050506/TTS)  
> **Propósito:** Consolidar toda la investigación, decisiones técnicas, fuentes y referencias que fundamentan el proyecto VozLatam en un solo documento humano, navegable y trazable.

---

## 📖 ¿Qué es este documento?

Este **no** es un paper académico ni una especificación técnica seca. Es el **diario de bordo** de cómo llegamos a las decisiones que definen VozLatam: por qué CosyVoice 3, por qué Teacher-Student con Patriae, por qué LoRA rank 64, por qué el dataset santiaguero del profesor Alex Morales, y qué papers, repos, modelos y personas nos guiaron en cada paso.

Está escrito para que **cualquier persona del equipo** (o un futuro colaborador) pueda entender el *porqué* sin tener que leer 15 archivos Markdown dispersos. Si algo cambió, este documento dice **qué cambió, cuándo, y con qué evidencia**.

---

## 1. El Problema que Nos Trajo Aquí

### 1.1 La realidad del TTS en español (2024)

| Proveedor | Qué ofrece | Qué falla para Cuba/América Latina |
|-----------|------------|-------------------------------------|
| **Google / Amazon / Microsoft / ElevenLabs / OpenAI** | "Español latinoamericano" (1–3 voces) | Acentos peninsulares/mexicanos estandarizados. Cero prosodia conversacional real (dudas, risas, "asere", "qué volá"). Requieren nube externa (USD, latencia, privacidad). |
| **Coqui XTTS-v2 / Piper / Mimic3** | Open source, multi-speaker | Entrenados en datos limpios de estudio. No capturan variedades regionales cubanas. Clonación limitada. |
| **F5-TTS base / VALL-E / Bark** | Investigación abierta | Licencias restrictivas (CC-BY-NC), autoregresivos (lentos), sin Voice Design nativo. |

**Conclusión práctica:** En Cuba **no se puede pagar en USD**. Cualquier solución que dependa de APIs comerciales está descartada. La plataforma debe ser **100% gratuita, local, soberana**.

### 1.2 El vacío de datos

- **No existe ningún dataset conversacional cubano público** con speaker IDs, metadata demográfica, diarización y transcripción verificada.
- Los benchmarks TTS/ASR cubanos **no existen**.
- La investigación fonética existe (ver §4.1), pero **no estaba conectada a ML**.

---

## 2. Evolución Técnica: De Doble Motor a Single-Engine

### 2.1 Arquitectura original (Dual-Engine) — *Descartada*

```
Motor A: F5-TTS Patriae (Fine-tuned)          → Narración, Streaming, Audiolibros, AD
Motor B: Spark-TTS 0.5B (Fine-tuned)          → Voice Design, Clonación, Blending, Multi-speaker
Gateway: FastAPI router decide según intención
```

**Problemas reales encontrados:**
- **VRAM**: F5-TTS (~6 GB) + Spark-TTS (~3 GB) + BiCodec (~1 GB) = **10+ GB** → No cabe holgado en T4 16GB Colab.
- **Complejidad operativa**: 2 modelos, 2 LoRAs, 2 pipelines de eval, router con lógica frágil.
- **Licencias**: F5-TTS base es **CC-BY-NC 4.0** (no comercial). Spark-TTS es Apache 2.0 pero **no tiene Voice Design en lenguaje natural** (requiere Prompt Parser LLM externo).
- **Consistencia de voz**: Timbre/calidad distinto entre motores.

### 2.2 Punto de inflexión: CosyVoice 3 (Julio 2024)

Llega **CosyVoice 3 (FunAudioLLM)** y cambia todo:

| Capacidad | F5-TTS | Spark-TTS | **CosyVoice 3** |
|-----------|--------|-----------|-----------------|
| Voice Design (lenguaje natural) | ❌ | ❌ (solo atributos) | ✅ **Nativo** |
| Clonación zero-shot | 3-10s | 5-10s | **10-30s, mejor calidad** |
| Multi-speaker nativo (1 inferencia) | ❌ | Secuencial | ✅ **Turn-taking, backchannels** |
| STS / Voice Conversion | ❌ | ❌ | ✅ **<200ms nativo** |
| Cross-lingual | ❌ | ❌ | ✅ **9 idiomas** |
| Emotion Vector | ❌ | ❌ | ✅ **8D nativo** |
| Streaming first chunk | ~200ms | ~300ms | **<150ms** |
| Licencia | CC-BY-NC (base) | Apache 2.0 | **Apache 2.0** |
| VRAM (bf16) | ~6 GB | ~3 GB | **~3–4 GB** |
| Fine-tuning LoRA | PEFT en DiT (experimental) | PEFT en LLM (estándar) | **PEFT en LLM (estándar HF)** |

**Decisión (Oct 2026):** **Migrar a CosyVoice 3 como Single-Engine**. Un modelo, Apache 2.0, 3–4 GB VRAM, TODO nativo.

> **Documento fuente:** `ESTADO_DEL_ARTE_TTS.md` (§5, §7), `ESTADO_DEL_ARTE_TTS_HUMANO.md` (§3, §7), `PLAN_MAESTRO_VOZLATAM.md` (D5), `PITCH_VOZLATAM_1.3_SINGLE_ENGINE.md` (§3, Anexo 1).

---

## 3. El Modelo Elegido: CosyVoice 3 (0.5B) en Detalle

### 3.1 Arquitectura (Por qué funciona)

```
Texto / Prompt / Audio Ref
        │
        ▼
┌───────────────────┐
│ LLM Backbone      │  ← Qwen2.5-0.5B **entrenado DESDE CERO para TTS**
│ (genera tokens    │     No es un LLM de texto fine-tuneado.
│  semánticos)      │     Entiende prosodia, pausas, emoción como lenguaje.
└─────────┬─────────┘
          │ Tokens semánticos (contenido + prosodia + speaker ID)
          ▼
┌───────────────────┐
│ Speech Tokenizer  │  ← BiCodec: separa semántico (niveles 1–2) de
│ (BiCodec)         │     acústico (niveles 3–8). Clave para clonación,
└─────────┬─────────┘     Voice Design, STS.
          │ Tokens acústicos
          ▼
┌───────────────────┐
│ Flow Matching     │  ← Evolución de diffusion: 4–8 pasos vs 16–32.
│ (tokens acústicos)│     Más rápido, más estable, mejor MOS.
└─────────┬─────────┘
          ▼
┌───────────────────┐
│ BigVGAN Vocoder   │  ← SOTA vocoder GAN, 24 kHz high-fidelity.
└───────────────────┘
```

**Parámetros totales:** ~600M (LLM 0.5B + Tokenizer/Flow/Vocoder ~100M).

### 3.2 Capacidades nativas que nos importan

| Capacidad | Cómo se usa en VozLatam |
|-----------|-------------------------|
| **Voice Design** | Prompt: *"Mujer 70s, Holguín, cálida, cuentacuentos, suspiros"* → Voz instantánea. Sin Prompt Parser externo. |
| **Clonación zero-shot** | 10–30s audio + transcripción → speaker embedding semántico. LoRA personalizada en ~15 min (T4). |
| **Multi-speaker 1-pass** | Diálogos completos cubanos con turn-taking natural, "ajá", "mmh", solapamientos en **una inferencia**. |
| **STS / Voice Conversion** | <200ms latencia. Streamer: voz propia → personaje tiempo real. Voice Banking: paciente → voz sintética. |
| **Cross-lingual 9 idiomas** | EN, ZH, JA, KO, FR, DE, **ES**, PT, RU. Diáspora cubierta nativamente. |
| **Emotion Vector 8D** | happy, angry, sad, afraid, disgusted, melancholic, surprised, calm. Entrevista Simulator: feedback prosódico cuantificado. |
| **Streaming <150ms** | Hot Model Cache (LoRA en VRAM). Alertas streamer, IVR, AAC. |
| **Contexto largo (32k tokens)** | Document Studio: audiolibros 30+ min sin degradación. Chunking cada 15 min si necesario. |

> **Fuentes:** Paper CosyVoice 3 (FunAudioLLM, 2024), Repo oficial https://github.com/FunAudioLLM/CosyVoice, HF Hub https://huggingface.co/FunAudioLLM/CosyVoice-3-0.5B. Documentados en `ESTADO_DEL_ARTE_TTS.md` (§2.2, §3.2), `MODEL_REGISTRY.md` (fila 13), `ANEXO_CASOS_USO.md` (§2.1–2.8).

---

## 4. Los Datos: El Activo Real (No el Modelo)

### 4.1 Corpus Conversacional Santiaguero — Profesor Alex Morales (CLA)

Este es **el dataset base**. No es Patriae, no es sintético, no es público.

| Atributo | Valor | Fuente |
|----------|-------|--------|
| **Investigador principal** | Prof. Alex Morales (Centro de Lingüística Aplicada, Universidad de Oriente, Santiago de Cuba) | Colaboración directa |
| **Publicación base** | *Muñoz Alvarado, Alex (2019). Entonación coloquial santiaguera. Santiago de Cuba: Ediciones Centro de Lingüística Aplicada. 192 pp. ISBN 978-959-7174-35-6.* | Libro físico + PDF |
| **Grabaciones base** | 26 horas de conversaciones libres entre santiagueros en su medio natural | Muñoz Alvarado (2019) |
| **Nuestra curación** | 41.5 min audio real (24 kHz mono), 1.501 pares audio-texto alineados, 54 speakers (18–121 años, balance M/F) | `ANALISIS_DATASET.md` (§1), `ESTADO_DEL_ARTE_TTS_HUMANO.md` (§6) |
| **Registros cubiertos** | Familiar, callejero, profesional, cuentacuentos | `ANALISIS_DATASET.md` (§1) |
| **Fonética cubana real** | Aspiración /s/, neutralización /r/-/l/, voseo, modismos ("asere", "qué volá", "jinetero", "yuma") | `ANALISIS_DATASET.md` (§2), `PITCH_VOZLATAM_1.3_SINGLE_ENGINE.md` (§4) |
| **Split speaker-disjoint** | 48 speakers train (1.356 clips) / 6 speakers eval (145 clips) — **cero solapamiento de voces** | `ANALISIS_DATASET.md` (§1), `ESTADO_DEL_ARTE_TTS_HUMANO.md` (§6) |
| **Licencia** | **Privada** — Consentimiento informado firmado por cada hablante. No se comparte en crudo. | `ANEXO_CASOS_USO.md` (§5.2), `PROYECTO_VOZLATAM_DETALLADO.md` (§5.2) |

**Por qué es único:** Es el **único dataset real cubano conversacional** disponible. Todo lo demás (Patriae, sintético) se usa para ampliar o transferir conocimiento.

### 4.2 Patriae (SomosNLP Hackathon 2026) — El Teacher

| Atributo | Valor |
|----------|-------|
| **Origen** | Fine-tune de F5-TTS base (SWivid) por equipo SomosNLP Hackathon 2026 |
| **Datos de entrenamiento** | ~5h grabaciones de estudio, textos literarios cubanos (Martí, Padura, Villaverde, Loynaz) |
| **Arquitectura** | DiT + Flow Matching + Vocos (~335M params) |
| **Licencia pesos** | MIT | **Licencia dataset** | CC-BY-NC-SA 4.0 |
| **Capacidad clave** | Ya "sabe" acento y prosodia cubana general. Narración long-form estable, streaming, clonación zero-shot. |
| **Limitaciones** | Sin Voice Design nativo, sin multi-speaker 1-pass, sin STS, sin control emocional, sin cross-lingual. |

**Uso en VozLatam:** **Teacher** en pipeline Teacher-Student. Genera data sintética masiva con prosodia cubana → CosyVoice 3 (Student) aprende el acento **y gana** capacidades que Patriae no tiene.

> **Fuentes:** HF Hub https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model. Documentado en `MODEL_REGISTRY.md` (§1, §29), `ESTADO_DEL_ARTE_TTS_HUMANO.md` (§4, §6), `PLAN_MAESTRO_VOZLATAM.md` (SUBPLAN A).

### 4.3 Datos Públicos Complementarios (Para fine-tune base)

| Dataset | Horas | Uso |
|---------|-------|-----|
| **VoxPopuli ES** | ~400h | Fine-tune base multilingüe español |
| **MLS ES** | ~1000h | Fine-tune base multilingüe español |
| **Common Voice ES 17.0** | ~300h | Fine-tune base multilingüe español |
| **Emilia (base F5-TTS)** | 95K zh+en | Pre-training base (CC-BY-NC 4.0) |

> **Fuente:** `PLAN_MAESTRO_VOZLATAM.md` (SUBPLAN B, línea 163), `ESTADO_DEL_ARTE_TTS.md` (§4.1).

### 4.4 Datos Sintéticos Teacher-Student (Generados por nosotros)

```
Dataset Real (1.501 pares, 54 speakers)
         │
         ▼
Patriae Fine-tuned (Teacher)  ──► Genera 50–200h sintéticas
         │                            │
         │                    Filtrado calidad:
         │                    UTMOS ≥ 3.5, WER ≤ 8%, SIM ≥ 0.75
         │                            │
         ▼                            ▼
Dataset Híbrido = Real (1.501) + Sintético curado (5k–20k)
         │
         ▼
CosyVoice 3 LoRA (Student, Rank 64) ──► Eval Held-out (6 speakers, 145 clips)
```

**Target:** 100h Pack A (conversacional), 500 frases Pack B (benchmark), 10K entradas Pack C (diccionario IPA).

> **Fuentes:** `ESTADO_DEL_ARTE_TTS_HUMANO.md` (§6), `PLAN_MAESTRO_VOZLATAM.md` (SUBPLAN A, SUBPLAN M), `ANEXO_CASOS_USO.md` (§2.8, §4).

---

## 5. Fine-Tuning: LoRA + Teacher-Student

### 5.1 Por qué LoRA (no full fine-tune)

| Ventaja | Explicación |
|---------|-------------|
| **Parámetros entrenables** | ~0.5% del modelo (~3–5M params vs 600M) |
| **Entrenamiento rápido** | 45–60 min en T4 16GB vs días en full fine-tune |
| **Distribuible aparte** | LoRA (Apache 2.0) se distribuye solo; usuario fusiona localmente → respeta licencias NC de modelos base |
| **Composable** | Se pueden apilar LoRAs (acento cubano + voz de paciente + emoción específica) |

### 5.2 Configuración LoRA (Validada)

```yaml
lora_config:
  rank: 64                    # Más capacidad que 32 para acento + capacidades nuevas
  alpha: 128                  # 2x rank
  dropout: 0.1
  target_modules:
    - "q_proj", "k_proj", "v_proj", "o_proj"      # Atención
    - "gate_proj", "up_proj", "down_proj"         # FFN
  bias: "none"
  task_type: "CAUSAL_LM"

training:
  batch_size: 2
  grad_accum: 8
  learning_rate: 1e-4
  max_steps: 2000
  eval_steps: 200
  save_steps: 500
  bf16: true
  gradient_checkpointing: true
  seed: 42

dataset:
  real_samples: 1501          # 54 speakers, 41.5 min
  synthetic_samples: 5000-20000  # Teacher-Student
  format: zero-shot (audio, text, prompt_text, prompt_audio)
  split: 90/10 (speaker-disjoint)
```

> **Fuentes:** `PLAN_MAESTRO_VOZLATAM.md` (D5, SUBPLAN B), `ESTADO_DEL_ARTE_TTS.md` (§4.2), `ANEXO_CASOS_USO.md` (§3.1), `MODEL_REGISTRY.md` (§📋 Resumen).

### 5.3 Pipeline Teacher-Student (Knowledge Distillation)

1. **Patriae (Teacher)** ya fine-tuned cubano → genera data sintética ilimitada con prosodia cubana.
2. **Filtros de calidad** automáticos: UTMOS ≥ 3.5, WER ≤ 8% (Whisper large-v3), Speaker SIM ≥ 0.75 (ECAPA-TDNN).
3. **Dataset Híbrido** = Real (1.501) + Sintético curado (5k–20k, ~50h audio).
4. **CosyVoice 3 LoRA (Student, Rank 64)** entrena en dataset híbrido.
5. **Evaluación held-out**: 6 speakers (145 clips) **nunca vistos en training** (speaker-disjoint split).

**Ventaja clave:** Patriae transfiere conocimiento de acento/prosodia cubana. CosyVoice 3 **aprende el acento y gana** Voice Design, STS, Multi-speaker, Cross-lingual, Emotion Vector — capacidades que Patriae no tiene.

> **Fuentes:** `ESTADO_DEL_ARTE_TTS.md` (§4.3), `PLAN_MAESTRO_VOZLATAM.md` (SUBPLAN A, SUBPLAN B), `ANEXO_CASOS_USO.md` (§4), `ESTADO_DEL_ARTE_TTS_HUMANO.md` (§6).

---

## 6. Métricas de Evaluación (En Lenguaje Llano)

No hace falta ser experto. Las métricas responden preguntas simples:

| Pregunta | Métrica | Herramienta | Objetivo VozLatam |
|----------|---------|-------------|-------------------|
| **¿Se entiende lo que dice?** | WER (Word Error Rate) | Whisper Large-v3 transcribe audio generado vs texto original | ≤ 8% |
| **¿Suena natural?** | MOS (Mean Opinion Score) | 10 cubanos nativos escuchan a ciegas, puntúan 1–5 | ≥ 4.0 / 5 |
| **¿Suena natural (auto)?** | UTMOS | Modelo entrenado para predecir MOS humano | ≥ 3.8 |
| **¿Suena a la persona correcta?** | Speaker Similarity | ECAPA-TDNN compara embedding generado vs original | ≥ 0.75 coseno |
| **¿Responde rápido?** | Latencia streaming | Tiempo hasta primer chunk en T4 | ≤ 150 ms |
| **¿Es eficiente?** | RTF (Real-Time Factor) | Tiempo cómputo / duración audio en T4 | ≤ 0.15 |
| **¿Expresa la emoción pedida?** | Emotion Vector Accuracy | Clasificador + evaluación humana | ≥ 85% |

**Nota:** WER y UTMOS son automáticos; MOS requiere evaluación humana ciega (comparación vs ElevenLabs/Google). Para VozLatam el panel **debe ser cubano nativo**.

> **Fuentes:** `ESTADO_DEL_ARTE_TTS_HUMANO.md` (§7), `ESTADO_DEL_ARTE_TTS.md` (Apéndice), `ANEXO_CASOS_USO.md` (§3.2), `PLAN_MAESTRO_VOZLATAM.md` (KPIs).

---

## 7. Verticales (Casos de Uso) — Qué Resuelve Cada Uno

| Vertical | Problema Real | Solución VozLatam | Motor/CosyVoice 3 |
|----------|---------------|-------------------|-------------------|
| **Voice Studio** | No hay herramienta para diseñar voces cubanas | Prompt natural → voz, clonación 10-30s, blending, colecciones git-like | Voice Design nativo, Zero-shot, Blending via prompt, Emotion Vector 8D |
| **Cuban Generator** | No hay catálogo de voces santiagueras reales | 54 voces-referencia + 6 diseñadas, síntesis streaming, mastering -16 LUFS, M4B | Catálogo embeddings semánticos, Streaming <150ms, SSML + tags culturales |
| **Document Studio** | Audiolibros caros ($2-5K), voces genéricas | PDF→Audiolibro en 24h: narrador + personajes teatralizados, auto-tags LLM, Timeline Editor | Multi-speaker nativo 1-pass, Auto-mode (Gemini), Timeline (WaveSurfer.js) |
| **Voice Banking (ELA/Afasia)** | Pacientes pierden voz sin opción cubana | Bancar voz ANTES de perderla → LoRA personalizada, watermark+C2PA, revocación <5min, SDK AAC offline | Few-shot LoRA rank 8, SynthID streaming, C2PA, INT4 quantized móvil |
| **Audio Description (EAA/ADA)** | Cumplimiento legal obligatorio 2025/2026 | Video → Scene detect → Gemini descripciones → Sync pausas naturales → F5-TTS/CosyVoice 3 → WCAG 2.1 AA | PySceneDetect, WhisperX+pyannote, Sync engine (time-stretch ±15%, ducking -12dB) |
| **Interview Simulator** | Diáspora sin práctica entrevistas cubanas | 4 personas (RRHH, Tech Lead, Startup, Remote) → Multi-turno CosyVoice 3 + feedback prosódico cultural | Multi-speaker nativo, Prosody Analyzer (F0, aspiración /s/, voseo, Emotion Vector 8D) |
| **Streamer Tools** | Alertas TTS genéricas, sin cultura cubana | Webhooks Twitch/YT → Templates culturales → Síntesis <150ms → OBS Browser Source + STS live | Hot Model Cache, Clonación 30s streamer, STS <200ms, Framer Motion overlay |
| **Synthetic Data Pipeline** | No hay datasets/benchmarks cubanos | Pack A 100h, Pack B 500 frases benchmark, Pack C 10K IPA → Licenciamiento + revenue share comunidad | CosyVoice 3 genera TODO (Teacher-Student), HF Dataset format, Leaderboard público |

> **Fuentes:** `ANEXO_CASOS_USO.md` (§2.1–2.10), `PLAN_MAESTRO_VOZLATAM.md` (SUBPLANES D–M), `PROYECTO_VOZLATAM_DETALLADO.md` (§6.1–6.7), `SUBPLAN_I_VOICE_BANKING_TECH.md`, `SUBPLAN_J_AUDIO_DESCRIPTION_TECH.md`, `SUBPLAN_K_INTERVIEW_SIMULATOR_TECH.md`, `SUBPLAN_L_STREAMER_TOOLS_TECH.md`.

---

## 8. Infraestructura: Gratis, Local, Soberana

### 8.1 Entrenamiento (Costo $0)

| Servicio | Qué aporta | Límite gratis |
|----------|------------|---------------|
| **Google Colab (T4)** | Fine-tune LoRA, TTS inference, WhisperX, pyannote | 12h/sesión, T4 16GB |
| **Kaggle (T4)** | Fine-tune CosyVoice 3 LoRA, Gate calidad | 30 GPU-h/semana |
| **Hugging Face Spaces** | Demo/playground (opcional) | CPU gratis, GPU pago |

### 8.2 Despliegue Flexible

| Modo | Descripción | Caso de uso |
|------|-------------|-------------|
| **Cloud SaaS** | API gestionada, escalado auto, facturación por uso | Usuarios generales |
| **Kubernetes / Docker** | Imágenes listas para EKS, GKE, AKS, OpenShift, on-prem | Empresas con infra |
| **Edge / Embebido** | Modelos cuantizados INT4/INT8 para Raspberry Pi, Jetson, móvil | Voice Banking AAC, offline |
| **Air-gapped / On-premise** | Sin conexión externa, datos nunca salen | Salud, gobierno, banca |

### 8.3 Stack de Servicios Gratuitos (Investigados Oct 2026)

| Servicio | Uso en MVP | Coste |
|----------|------------|-------|
| **Vercel (Hobby)** | Frontend Next.js deploy | Gratis |
| **Supabase / Neon (Free)** | PostgreSQL + pgvector + Storage + Redis (Upstash) | Gratis tier |
| **Gemini 1.5 Flash (Free tier)** | Document parsing, RAG, Auto-mode, Interview LLM | 1.500 req/día |
| **NVIDIA NIM (Free tier)** | Discovery dinámico + fallback TTS en Colab | Rate limited |
| **Groq (Free)** | Whisper large-v3 STT para WER benchmark | Gratis |
| **Cloudflare R2 / Supabase Storage** | Audio files, documents, models | Gratis tier |

> **Fuentes:** `PLAN_MAESTRO_VOZLATAM.md` (Tabla "Servicios Gratuitos / Colab"), `DEVELOPMENT.md` (Arquitectura Local, Docker Compose), `README.md` (Quick Start, Stack).

---

## 9. Ética, Licencias y Cumplimiento (No Negociables)

### 9.1 Matriz de Licencias

| Componente | Licencia | Restricciones | Implicación VozLatam |
|------------|----------|---------------|---------------------|
| **CosyVoice 3** | **Apache 2.0** | Ninguna | ✅ Comercial libre completo |
| **Patriae Weights** | MIT | Ninguna | ✅ Libre uso comercial |
| **Patriae Dataset** | CC-BY-NC-SA 4.0 | No comercial, share-alike | No redistribuir dataset crudo |
| **F5-TTS Base** | CC-BY-NC 4.0 (Emilia) | No comercial | Solo investigación / uso personal |
| **Whisper** | MIT | Ninguna | ✅ Libre |
| **Pyannote** | MIT | Requiere accept conditions | ✅ Libre tras accept |
| **ECAPA/WavLM/UTMOS** | MIT/Apache | Ninguna | ✅ Libre |
| **LoRA Propio (Cubano, Voice Banking, etc.)** | **Apache 2.0** | **Ninguna** | ✅ **Comercial libre completo** |

### 9.2 Estrategia de Cumplimiento (Clave)

> **LoRA se distribuye APARTE (Apache 2.0), usuario fusiona localmente.**

```
Model Card debe incluir:
license: "apache-2.0 (LoRA), cc-by-nc-4.0 (base F5-TTS), cc-by-nc-sa-4.0 (Patriae dataset)"
```

- **NO distribuir modelo fusionado (merged) comercialmente**.
- **Distribuir SOLO pesos LoRA propios** (Apache 2.0).
- **Documentar claramente**: "Base model CC-BY-NC, LoRA weights Apache 2.0".

### 9.3 Principios Éticos (Diseño, no parche)

1. **Consentimiento explícito, informado, revocable, por escrito** (firma digital + audio).
2. **No uso de datos sin permiso** (ni scraping, ni datasets dudosos).
3. **Derecho al olvido**: eliminación de datos de hablante a petición (GDPR Art. 17).
4. **Watermarking imperceptible (SynthID)** en **TODO** audio generado.
5. **C2PA credentials** para trazabilidad completa.
6. **No deepfakes sin consentimiento**; no suplantación; no uso engañoso.
7. **Cumplimiento**: GDPR, CCPA, Ley de Protección de Datos Cuba, HIPAA (salud).

> **Fuentes:** `MODEL_REGISTRY.md` (§📝 Notas de Licencia), `ESTADO_DEL_ARTE_TTS_HUMANO.md` (§6), `ANEXO_CASOS_USO.md` (§5), `PLAN_MAESTRO_VOZLATAM.md` (Riesgos), `SUBPLAN_I_VOICE_BANKING_TECH.md` (§🔒 Seguridad y Compliance), `PROYECTO_VOZLATAM_DETALLADO.md` (§5.4, §10).

---

## 10. Referencias Bibliográficas y Técnicas Completas

### 10.1 Papers Fundamentales (Orden de importancia para VozLatam)

| # | Título | Autores / Año | Por qué importa para VozLatam |
|---|--------|---------------|-------------------------------|
| 1 | **CosyVoice 3: Towards In-the-wild Speech Generation via Scaling-up and Post-training** | FunAudioLLM (2024) | **Paper base del motor único**. Arquitectura LLM+BiCodec+Flow Matching+BigVGAN. |
| 2 | **CosyVoice: Scalable Multilingual Zero-shot Text-to-Speech** | FunAudioLLM, ICML 2024 | Versión 2, base teórica del tokenizer BiCodec y zero-shot. |
| 3 | **F5-TTS: A Fairytaler that Flows Faithfully for Text-to-Speech** | SWivid et al. (2024) | Paper base de Patriae (Teacher). DiT + Flow Matching. |
| 4 | **BiCodec: A Bilevel Speech Codec for High-Fidelity Speech Generation** | (2024) | Separación semántico/acústico que habilita clonación, Voice Design, STS. |
| 5 | **Flow Matching for Generative Modeling** | Lipman et al. (2023) | Fundamento matemático: alternativa más rápida/estable a diffusion. |
| 6 | **BigVGAN: A Universal Neural Vocoder with Large-Scale Training** | Lee et al. (2023) | Vocoder SOTA usado en CosyVoice 3 (24 kHz, high-fidelity). |
| 7 | **WaveNet: A Generative Model for Raw Audio** | DeepMind (2016) | Precursores: demostró que redes neuronales generan audio crudo humano. |
| 8 | **Tacotron 2** | Google (2017) | Seq2seq texto→espectrograma + WaveNet. Punto de partida histórico. |
| 9 | **VALL-E: Neural Codec Language Models are Zero-Shot Text-to-Speech Synthesizers** | Microsoft (2023) | LLM para tokens de audio, clonación few-shot. Inspiró arquitectura CosyVoice. |
| 10 | **UTMOS: UTokyo-SaruLab MOS Predictor** | Saeki et al. | Métrica automática de calidad (usada en gate calidad Teacher-Student). |
| 11 | **ECAPA-TDNN: Emphasized Channel Attention...** | Desplanques et al. | Speaker embedding estándar para similitud (benchmark, Voice Banking). |
| 12 | **Whisper: Robust Speech Recognition via Large-Scale Weak Supervision** | OpenAI (2022) | ASR base para WER eval, forced-alignment, transcripción consentimiento. |
| 13 | **End-to-End Speaker Diarization** | Bredin et al. (pyannote) | Diarización + segmentación para Document Studio, AD, dataset prep. |
| 14 | **LoRA: Low-Rank Adaptation of Large Language Models** | Hu et al. (2021) | Técnica base de fine-tuning eficiente (PEFT). |
| 15 | **Muñoz Alvarado, Alex (2019). Entonación coloquial santiaguera.** | Ediciones CLA, Santiago de Cuba. ISBN 978-959-7174-35-6 | **Fundamento lingüístico del corpus santiaguero** (26h grabaciones, 14 años investigación). |

### 10.2 Repositorios Oficiales y Modelos (Con enlaces directos)

| Componente | Repositorio / HF Hub | Licencia | Uso en VozLatam |
|------------|---------------------|----------|-----------------|
| **CosyVoice 3** | https://github.com/FunAudioLLM/CosyVoice | Apache 2.0 | Motor único TTS |
| **CosyVoice 3 HF** | https://huggingface.co/FunAudioLLM/CosyVoice-3-0.5B | Apache 2.0 | Pesos base + componentes |
| **F5-TTS** | https://github.com/SWivid/F5-TTS | MIT (código) / CC-BY-NC (pesos base) | Base de Patriae (Teacher) |
| **Patriae HF** | https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model | MIT (pesos) / CC-BY-NC-SA (dataset) | Teacher: genera data sintética cubana |
| **PEFT/LoRA** | https://github.com/huggingface/peft | Apache 2.0 | Fine-tuning eficiente |
| **Whisper** | https://github.com/openai/whisper | MIT | ASR, WER, alignment |
| **WhisperX** | https://github.com/m-bain/whisperx | MIT | Word-level timestamps + diarización |
| **Pyannote Audio** | https://github.com/pyannote/pyannote-audio | MIT | Speaker diarization 3.1 (requiere accept conditions) |
| **SpeechBrain (ECAPA)** | https://github.com/speechbrain/speechbrain | Apache 2.0 | Speaker similarity, Voice Banking |
| **UTMOS** | https://github.com/utmos/utmos | Apache 2.0 | Quality gate automático |
| **BigVGAN** | https://github.com/NVIDIA/BigVGAN | MIT | Vocoder (incluido en CosyVoice 3) |
| **SynthID** | https://github.com/google/synthid | Apache 2.0 | Watermarking obligatorio |
| **C2PA** | https://github.com/contentauth/c2pa-python | Apache 2.0 | Content Credentials / trazabilidad |
| **Gemini 1.5 Flash** | https://ai.google.dev/ | Free tier (1.5M ctx) | Document parsing, Interview LLM, AD visual description |

### 10.3 Datasets y Recursos Lingüísticos

| Recurso | Descripción | Acceso |
|---------|-------------|--------|
| **Corpus Conversacional Santiaguero (Prof. Alex Morales / CLA)** | 26h grabaciones base → 41.5 min curados, 1.501 pares, 54 speakers, speaker-disjoint split | **Privado** — Consentimiento firmado. No público. |
| **Libro: Entonación coloquial santiaguera (Muñoz Alvarado, 2019)** | 192 pp, fonología, fonética, entonación, 14 años investigación | Ediciones CLA, Santiago de Cuba. ISBN 978-959-7174-35-6 |
| **VoxPopuli ES** | ~400h habla pública europea español | HF: facebook/voxpopuli |
| **MLS ES** | ~1000h audiolibros multilingüe | HF: openslr/mls |
| **Common Voice ES 17.0** | ~300h crowdsourced | HF: mozilla-foundation/common_voice_17_0 |
| **Emilia (Base F5-TTS)** | 95K horas zh+en | HF: Emilia-Dataset/Emilia |
| **Diccionario Fonético Cubano (Propio, Pack C)** | 10K entradas IPA + 11 reglas cubanas (aspiración /s/, voseo, neutralización /r/-/l/, yeísmo, modismos) | Generado por VozLatam, validación nativa |

### 10.4 Documentos Internos del Proyecto (Trazabilidad)

Todos en `D:\Marcos\Prog\TTS\`:

| Archivo | Qué contiene | Última actualización |
|---------|--------------|---------------------|
| `ESTADO_DEL_ARTE_TTS_HUMANO.md` | **Documento principal de investigación** — Estado del arte TTS, decisión CosyVoice 3, Teacher-Student, dataset, métricas, referencias. Versión humana legible. | Oct 2026 |
| `ESTADO_DEL_ARTE_TTS.md` | Versión técnica densa del anterior, con tablas comparativas, mermaid diagrams, configs LoRA, plan migración. | Oct 2026 |
| `PITCH_VOZLATAM_1.3_SINGLE_ENGINE.md` | Pitch ejecutivo + anexo técnico justificando single-engine CosyVoice 3. | Oct 2026 |
| `PLAN_MAESTRO_VOZLATAM.md` | Plan maestro v3.4: decisiones (D1–D10), subplanes A–M, cronograma 14 semanas, KPIs, riesgos, registro decisiones. | Oct 2026 |
| `MODEL_REGISTRY.md` | Registro de modelos necesarios, enlaces descarga, scripts automatizados, licencias, verificación. | Oct 2026 |
| `ANEXO_CASOS_USO.md` | Especificaciones técnicas detalladas por vertical (Voice Studio, Cuban Generator, Document Studio, Voice Banking, AD, Interview, Streamer, Synthetic Data, NIM, Auth). | Oct 2026 |
| `ANALISIS_DATASET.md` | Análisis profundo del dataset santiaguero: métricas, pros/contras, preparación F5-TTS, evaluación, riesgos. | Oct 2026 |
| `DEVELOPMENT.md` | Guía desarrollo local: Docker Compose, Makefile, .env, DB models, testing, monitoreo. | Oct 2026 |
| `PROYECTO_VOZLATAM_DETALLADO.md` | Documento técnico/estratégico base v2.0 (antes de decisión single-engine). Arquitectura dual original, verticales, roadmap, gobernanza. | Oct 2026 |
| `SUBPLAN_I_VOICE_BANKING_TECH.md` | Implementación técnica completa Voice Banking: consent flow, audio quality, few-shot LoRA, watermarking SynthID+C2PA, API, SDK AAC offline, FHIR, testing. | Oct 2026 |
| `SUBPLAN_J_AUDIO_DESCRIPTION_TECH.md` | Implementación técnica completa Audio Description: PySceneDetect, Gemini 1.5 Flash, WhisperX+pyannote, Sync engine (time-stretch/ducking), F5-TTS mastering -16 LUFS, WCAG 2.1 AA, human-in-loop QA. | Oct 2026 |
| `SUBPLAN_K_INTERVIEW_SIMULATOR_TECH.md` | Implementación técnica Interview Simulator: 4 personas cubanas, motor conversación CosyVoice 3 multi-speaker + Gemini, análisis multimodal (WhisperX + Prosody Analyzer), feedback actionable, gamificación. | Oct 2026 |
| `SUBPLAN_L_STREAMER_TOOLS_TECH.md` | Implementación técnica Streamer Tools: Alert Engine <150ms, plantillas culturales, clonación streamer, STS live <200ms, OBS overlay, analytics. | Oct 2026 |
| `README.md` | Documentación pública del repo: quick start, arquitectura, stack, estructura, deploy, licencia, contacto. | Oct 2026 |

---

## 11. Decisiones Clave Registradas (Audit Trail)

| ID | Decisión | Fecha | Justificación | Documento |
|----|----------|-------|---------------|-----------|
| D1 | Next.js 14 + React 18 para frontend | Oct 2026 | SSR/SSG híbrido, Server Actions, streaming, SEO. Astro eliminado: over-engineering. | `PLAN_MAESTRO_VOZLATAM.md` |
| D2 | FastAPI + Pydantic v2 + SQLModel para backend | Oct 2026 | Async nativo, OpenAPI auto, validación estricta, integra Celery/Redis. | `PLAN_MAESTRO_VOZLATAM.md` |
| D3 | Colab/Kaggle T4 gratis para entrenamiento + inference | Oct 2026 | Costo $0 para tests. Cliente maneja prod/GPU. | `PLAN_MAESTRO_VOZLATAM.md` |
| D4 | NVIDIA NIM Discovery dinámico (free tier) solo en Colab | Oct 2026 | Fallback premium sin costo. Discovery cada 30 min, health check, cache Redis. | `PLAN_MAESTRO_VOZLATAM.md` |
| **D5** | **CosyVoice 3 LoRA (Single-Engine, Teacher-Student from Patriae)** | **Oct 2026** | **Knowledge Distillation: Patriae (teacher) genera data sintética → CosyVoice 3 (student) aprende acento + gana capacidades nativas. LoRA rank 64. Apache 2.0. 3-4GB VRAM.** | `PLAN_MAESTRO_VOZLATAM.md`, `ESTADO_DEL_ARTE_TTS.md` |
| D6 | Auth: NextAuth v5 — Email/pass + código 6 dígitos email | Oct 2026 | Sin magic link. Rate limit 3 códigos/hora. RBAC básico. | `PLAN_MAESTRO_VOZLATAM.md` |
| D7 | Document Studio EN MVP (no en Fase 2) | Oct 2026 | Upload → Parse (Gemini) → RAG → Auto-mode → Timeline Editor → Export. | `PLAN_MAESTRO_VOZLATAM.md` |
| D8 | Todo corre en Colab para tests (costo $0) | Oct 2026 | Cliente maneja prod/GPU/NIM pago. Vercel (frontend) + Colab (backend/GPU). | `PLAN_MAESTRO_VOZLATAM.md` |
| D9 | Deploy staging: Vercel (frontend) + Colab notebooks (backend/GPU) | Oct 2026 | Costo $0 para tests. | `PLAN_MAESTRO_VOZLATAM.md` |
| D10 | Voice Banking: Ética médica primero (consentimiento + watermark + revocación <5min) | Oct 2026 | GDPR/CCPA/Ley Cuba/HIPAA. Diferenciador ético + mercado $3.4B. | `PLAN_MAESTRO_VOZLATAM.md`, `SUBPLAN_I` |
| D11 | Audio Description: Compliance EAA/ADA como moat regulatorio | Oct 2026 | WCAG 2.1 AA obligatorio junio 2025 / abril 2026. | `PLAN_MAESTRO_VOZLATAM.md`, `SUBPLAN_J` |
| D12 | Interview Simulator: Cultura cubana integrada en feedback prosódico + Emotion Vector 8D | Oct 2026 | EdTech + Diáspora + "Sleeper use case". High engagement/retention. | `PLAN_MAESTRO_VOZLATAM.md`, `SUBPLAN_K` |
| D13 | Streamer Tools: Ultra-low latency <150ms + plantillas culturales + viral loop + STS live | Oct 2026 | Creator Economy ($4.1B). Viral loop + UGC. | `PLAN_MAESTRO_VOZLATAM.md`, `SUBPLAN_L` |
| D14 | Synthetic Data: Data flywheel propio (CosyVoice 3 single-engine → datos → benchmarks → mejor LoRA) | Oct 2026 | Ingreso pasivo 100% margin. Packs A/B/C. Revenue share comunidad. | `PLAN_MAESTRO_VOZLATAM.md`, `SUBPLAN_M` |

---

## 12. Próximos Pasos Inmediatos (Esta Semana) — Desde `PLAN_MAESTRO_VOZLATAM.md`

| # | Acción | Responsable | Comando/Inicio |
|---|--------|-------------|----------------|
| **1** | **NVIDIA NIM Discovery Service** | Backend | `vozlatam/services/nim_discovery.py` + test Colab |
| **2** | **Next.js 14 + NextAuth v5 (código 6 dígitos)** | Frontend | `npx create-next-app@latest vozlatam-web --typescript --tailwind --app` |
| **3** | **CosyVoice 3 Teacher-Student Training (Kaggle/Colab)** | ML | SUBPLAN A (Patriae synthetic data) → SUBPLAN B (CosyVoice 3 LoRA rank 64) |
| **4** | **FastAPI Base + Auth + Celery + Redis** | Backend | `vozlatam/api/main.py` + `auth/api_key.py` + `tasks/celery_app.py` |
| **5** | **Next.js 14 Base + Tailwind + Framer Motion** | Frontend | `npx create-next-app@latest vozlatam-web --typescript --tailwind --app` |
| **6** | **Document Studio: Upload + Parse (Gemini 1.5 Flash)** | Fullstack | `POST /v1/documents/upload` → Gemini 1.5 Flash → markdown estructurado |
| **7** | **Voice Banking: Consent Flow + Watermark Pipeline** | Backend/Legal | `vozlatam/services/voice_banking.py` + SynthID + C2PA integration |
| **8** | **Audio Description: Scene Detection + Gemini Prompt** | Backend | `vozlatam/services/audio_description.py` + PySceneDetect + Gemini |
| **9** | **Interview Simulator: 4 Personas Base + Prompts** | ML/Product | `vozlatam/services/interview_simulator.py` + personas CSV + system prompts |
| **10** | **Streamer Tools: Webhook Receiver + Template Engine** | Backend | `vozlatam/services/streamer_tools.py` + Jinja2 + Twitch/YouTube webhook test |
| **11** | **Synthetic Data: Pack B Benchmark Generator** | ML | `vozlatam/services/synthetic_data.py` + 500 frases test + eval pipeline |

---

## 13. Contactos y Recursos Vivos

| Recurso | Enlace |
|---------|--------|
| **Repositorio Principal** | https://github.com/vozlatam/vozlatam |
| **CosyVoice 3 HF** | https://huggingface.co/FunAudioLLM/CosyVoice-3-0.5B |
| **Patriae HF** | https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model |
| **CosyVoice Repo** | https://github.com/FunAudioLLM/CosyVoice |
| **F5-TTS Repo** | https://github.com/SWivid/F5-TTS |
| **PEFT/LoRA** | https://github.com/huggingface/peft |
| **Notebooks Colab/Kaggle** | `/notebooks/cosyvoice3_teacher_student_lora.ipynb` |
| **Documentación API** | https://docs.vozlatam.dev/api |
| **Issues / Discusiones** | https://github.com/vozlatam/vozlatam/issues |
| **Email** | hola@vozlatam.dev |
| **Security** | security@vozlatam.dev |
| **Prof. Alex Morales (CLA)** | Centro de Lingüística Aplicada, Universidad de Oriente, Santiago de Cuba |
| **Equipo SomosNLP (Patriae)** | Hackathon 2026 — Contacto vía HF Hub / Discord SomosNLP |

---

## 14. Cómo Mantener Este Documento Vivo

1. **Cada experimento de fine-tuning / benchmark** → Actualizar `ESTADO_DEL_ARTE_TTS_HUMANO.md` y este documento (§5, §6, §11).
2. **Cada decisión técnica nueva** → Añadir fila en §11 (Decisiones Clave) con ID, fecha, justificación, documento origen.
3. **Cada paper/repo nuevo relevante** → Añadir en §10.1 o §10.2 con columna "Por qué importa para VozLatam".
4. **Cada cambio en licencias / compliance** → Actualizar §9 y `MODEL_REGISTRY.md`.
5. **Próxima revisión programada:** Post entrenamiento LoRA Fase 1 (Semana 1).

---

## 15. Agradecimientos

- **Prof. Alex Morales (CLA, Universidad de Oriente)** — Por 14 años de investigación fonética santiaguera y compartir su corpus con nosotros.
- **Equipo SomosNLP (Hackathon 2026)** — Por Patriae: el primer TTS open-source cubano real, base de nuestro Teacher.
- **FunAudioLLM (CosyVoice)** — Por abrir CosyVoice 3 bajo Apache 2.0 y demostrar que un solo modelo puede hacerlo todo.
- **Comunidad Hugging Face / PEFT / Transformers** — Por las herramientas que hacen posible fine-tuning en GPU gratis.
- **Comunidad cubana de la diáspora** — Por validar que "suena a mi gente" es el único métrico que importa.

---

> **Este documento es vivo.**  
> Se actualiza tras cada experimento, decisión, paper relevante o cambio de licencia.  
> **Fuente de verdad:** `github.com/vozlatam/vozlatam` → `INVESTIGACION_VOZLATAM.md`  
> **Última actualización:** Octubre 2026 · Equipo VozLatam