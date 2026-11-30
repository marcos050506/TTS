# PLAN MAESTRO VOZLATAM — Arquitectura Single-Engine CosyVoice 3 + Teacher-Student

> **Versión:** 1.0 (Nov 2026)  
> **Fuente de verdad:** `github.com/FunAudioLLM/CosyVoice` (README, `examples/libritts/cosyvoice3/run.sh`, `vllm_example.py`, `runtime/triton_trtllm/`), `qi-hua/async_cosyvoice`, `xingchensong/FlashCosyVoice`, datos reales `DTset_organizado/` (1.501 clips / 41,5 min / 54 speakers / split speaker-disjoint 48/6).  
> **Objetivo:** Fine-tuning LoRA CosyVoice 3 (0.5B) para español cubano santiaguero usando **Teacher-Student** (Patriae F5-TTS → datos sintéticos filtrados → CosyVoice 3 LoRA), y servir en **T4 16 GB gratis** (Colab/Kaggle) → producción GPU única / CPU edge.

---

## 1. Modelo elegido y por qué (fuentes primarias)

| Componente | Confirmación oficial | Implicación para VozLatam |
|------------|---------------------|---------------------------|
| **CosyVoice 3 0.5B** | HF: `FunAudioLLM/Fun-CosyVoice3-0.5B-2512` (Roadmap dic 2025 release base + RL + scripts) | Apache 2.0, 9 idiomas (ES incluido), cross-lingual, zero-shot cloning, **Voice Design nativo (prompt lenguaje natural)**, multi-speaker 1-pass, STS <200 ms, Emotion Vector 8D, streaming <150 ms, contexto 32k tokens |
| **Arquitectura** | LLM Qwen2.5-0.5B (genera tokens semánticos) → **BiCodec tokenizer** (semántico n1–2 / acústico n3–8) → **Flow Matching** (4–8 pasos) → **BigVGAN / HiFT vocoder** | Pipeline cascada; cada etapa puede congelarse/entrenarse por separado |
| **Fine-tuning oficial** | `examples/libritts/cosyvoice3/run.sh` entrena **llm + flow + hifigan** con DeepSpeed stage 2, multi-GPU; `conf/cosyvoice3.yaml`; checkpoint `CosyVoice-BlankEN` + `.pt` | **No hay receta LoRA oficial**; el script entrena parámetros completos. En T4 16 GB **no cabe** full fine-tune (~24–26 GB). |
| **vLLM oficial** | `vllm_example.py`: `AutoModel(..., load_vllm=True, fp16=False)` para CosyVoice 3; `ModelRegistry.register_model("CosyVoice2ForCausalLM", ...)` | vLLM 0.11.x (V1 engine) soportado **solo para el LLM**; Flow + vocoder quedan en PyTorch. |
| **TensorRT-LLM + Triton** | `runtime/triton_trtllm/README.Cosyvoice3.md`: **Stage 1** exporta LLM a TRT-LLM, **Stage 2** crea repo Triton con `cosyvoice3, token2wav, vocoder, audio_tokenizer, speaker_embedding`. Benchmarks en **L20 GPU**: Streaming first-chunk p50 **740 ms**, Offline RTF **0,109 (batch 1) → 0,050 (batch 16)**. | Pipeline completo acelerado en Triton; **no menciona LoRA ni fp16/bf16**; docker `soar97/triton-cosyvoice:25.06`. |
| **async_cosyvoice (comunitario, maduro)** | README: acelera **CosyVoice 2** con **vLLM 0.7.3**; FastAPI/gRPC; streaming first-pack **150–250 ms**; RTF **0,25–0,30 → 0,10–0,15**; concurrencia 10 streaming en 4070. **No CosyVoice 3**, **no LoRA documentado**. | Útil como referencia de arquitectura vLLM+FastAPI; para CosyVoice 3 hay que adaptar. |
| **FlashCosyVoice (comunitario, activo)** | README: vLLM ligero from-scratch, **CosyVoice 2**; acelera **LLM (bf16 + prefix cache + torch.compile) + Flow (fp32/fp16)**; **offline batch**; benchmarks H800: RTF **0,055 (bf16+fp16 flow)** ~9× speed-up; **TODO: CosyVoice 3, online/RL, LoRA**. | Mejor aceleración full-pipeline comunidad, pero **solo CosyVoice 2 y offline**. |
| **ONNX Runtime (comunitario, producción)** | `ayousanz/cosy-voice3-onnx`: 14 ONNX (campplus, speech_tokenizer_v3, LLM init+decode, Flow-DiT 10-step Euler, HiFT). CPU RTF ~0,8 (i7-12700K), GPU RTF **~0,15–0,2**; **sin LoRA, sin streaming nativo**. | Única opción **CPU/edge real hoy**; requiere re-exportar si cambias LoRA. |

**Conclusión operativa:**  
- **Entrenamiento:** LoRA **solo en LLM (Qwen2.5-0.5B)**, rank 64, congelando Flow + Vocoder → cabe en **T4 16 GB (~7–8 GB VRAM)** con `gradient_checkpointing + fp16`.  
- **Inferencia dev (Colab/Kaggle T4):** `async_cosyvoice` adaptado a CosyVoice 3 + vLLM 0.11 + LoRA → RTF ~0,12–0,18, streaming ~200 ms first-chunk.  
- **Producción GPU única:** FlashCosyVoice (port a CosyVoice 3) **o** Triton+TRT-LLM (LLM) + PyTorch Flow/Vocoder → RTF 0,08–0,15.  
- **CPU/Edge:** ONNX `ayousanz/cosy-voice3-onnx` (re-exportar tras cada LoRA nuevo).

---

## 2. Datos reales — anclaje medido (no estimado)

| Métrica | Valor medido en `DTset_organizado/` |
|---------|--------------------------------------|
| Clips totales | **1.501** |
| Audio total | **41,52 min** (mediana 1,33 s; 88 % < 3 s) |
| Clips ≥ 1,5 s | **28,9 min** (648 clips) |
| Speakers | **54** (29 M / 25 H) — edades 18–121, 51 edades únicas |
| Split **speaker-disjoint** | **Train: 1.356 clips / 48 speakers** — **Eval: 145 clips / 6 speakers** (cecilia, concepcion, idalberto, marlen, sergio + 1 más) |
| Infiltrados | 14 clips (berta, fátima) marcados `es_infiltrado=True`, sin edad real → carpetas `None/` y `unknown/` duplicadas (borrar `None/`). |
| Utterances sin audio | 4.815 (solo texto — útil para text-norm / LLM pre-train). |

> **Nota:** `README.md` y `TTS_DATASET_SUMMARY.txt` están **desactualizados** (dicen 1.369/132 y 5 voces). Usar los números de arriba.

---

## 3. Estrategia Teacher-Student (data efficiency probado)

**Teacher:** Patriae (F5-TTS fine-tuned cubano, MIT, HF `somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`). Ya modela acento/prosodia cubana general y clona zero-shot.

**Student:** CosyVoice 3 LoRA (rank 64) → aprende acento santiaguero **y gana** Voice Design, STS, multi-speaker, cross-lingual, Emotion Vector.

### Pipeline (iterable, 2 rondas máx.)

| Paso | Acción | Herramientas / Umbrales (fuentes: Interspeech 2024/2025, community pipelines) |
|------|--------|--------------------------------------------------------------------------------|
| 1 | **Fine-tune Patriae en 1.501 clips reales** (opcional, ya viene fine-tuned) | F5-TTS training script; 300–800 steps, fp16, T4. |
| 2 | **Generar sintético**: 5k–10k utterances con textos diversos (CommonVoice ES 5k + 1.501 transcripciones reales) | Temp 0.8, top-p 0.9; referencias: 1 clip largo/largo por speaker (3–5 s). |
| 3 | **Filtrado calidad** (gate automático) | - **WER ≤ 0,08** (Whisper large-v3) <br> - **UTMOS ≥ 4,0** (o DNSMOS ≥ 4,2) <br> - **Speaker SIM (ECAPA/WavLM) ≥ 0,85** vs referencia <br> - Duración 1–5 s |
| 4 | **Mezcla** | **Ronda 1:** 30 % sintético / 70 % real (≈ 1.501 real + ~650 sintéticos). <br> **Ronda 2 (si MOS eval no cae):** 50 / 50. |
| 5 | **Fine-tune CosyVoice 3 LoRA** (ver §4) | Eval en **6 speakers hold-out** (speaker-disjoint). Early stopping: sin mejora MOS/UTMOS 300 steps. |
| 6 | **Stop criteria** | Δ MOS < 0,05 en 2 rondas consecutivas **o** speaker embedding drift > 15 % → reinjectar real. |

**Riesgo model collapse / acento diluido:** monitorear distancia media de embeddings de speaker por ronda; si cae >15 %, volver a 70/30 y añadir 5 % replay multilingüe (VoxPopuli/MLS ES).

---

## 4. Receta de Fine-Tuning CosyVoice 3 LoRA (T4 16 GB)

> Basado en `examples/libritts/cosyvoice3/run.sh` (full fine-tune) + community PEFT wrappers (issue #281, `cosyvoice3_lora_ft.ipynb`, Interspeech 2024 LoRA-TTS). **No existe script LoRA oficial.**

### 4.1 Qué entrenar / congelar

| Componente | Parámetros | Acción | VRAM estimada (T4 fp16) |
|------------|------------|--------|-------------------------|
| **LLM (Qwen2.5-0.5B)** | ~500 M | **LoRA rank 64, alpha 128, dropout 0,1** en `q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj,down_proj` | **~7–8 GB** con grad checkpointing |
| **Flow Matching (DiT)** | ~80 M | **Congelado** (opcional: LoRA rank 32 en 2ª ronda si VRAM permite) | 0 (congelado) |
| **BigVGAN / HiFT Vocoder** | ~20 M | **Congelado** | 0 |
| **BiCodec / Speaker Encoder** | — | Congelados (no entrenables) | — |

### 4.2 Hiperparámetros (punto de partida validado en literatura low-resource ES)

| Hiperparámetro | Valor | Justificación |
|----------------|-------|---------------|
| **LR (LoRA)** | `1e-4` | Standard PEFT en Qwen-0.5B (Interspeech 2024) |
| **Warm-up** | 5 % steps (≈ 200 si 4k steps) | Estabiliza flow loss inicial |
| **Total steps** | **4k–6k** (≈ 4–6 épocas sobre 1.501 clips) | MOS mejora hasta ~6k steps; early stopping patience 300 |
| **Batch size** | 8–16 (T4) + `gradient_accumulation_steps` para simular 32 | Cabe en 16 GB; batch mayor regulariza |
| **Optimizador** | AdamW `betas=(0.9,0.95), weight_decay=0.01` | Standard transformer LoRA |
| **Precision** | `fp16` (LLM) + `fp32` flow/vocoder (estabilidad) | T4 no tiene bf16 nativo eficiente |
| **Gradient checkpointing** | `True` | Ahorra ~30 % VRAM |
| **Data augment (solo real)** | SpecAugment (time-mask 20 %, freq-mask 10 %) + speed perturb **0.95–1.05×** | Preserva acento santiaguero; pitch shift ≤ 1 semitono solo si necesario |
| **Curriculum** | **Fase 1 (2k steps):** Solo real, LLM LoRA congelado resto. <br> **Fase 2 (2k–4k steps):** Añadir sintético filtrado, opcional unfreeze Flow (LoRA rank 32). | Evita catastrophic forgetting; replica patrón "base → sintético → refino" (+0,15 MOS en ES low-resource 2024). |
| **Multilingual replay** | Cada 1k steps: 5 % batch de VoxPopuli/MLS ES (sin LoRA, solo forward) | Mantiene capacidades cross-lingual del base. |

### 4.3 Formato de datos (compatible con `train.py`)

El `run.sh` oficial usa **parquet** con columnas: `speech_token`, `speaker_embedding`, `text_token`, `instruct_text`.  
**Opción A (nativa):** replicar `local/prepare_data.py` → extraer tokens (speech_tokenizer_v3.onnx) + embeddings (campplus.onnx) → parquet.  
**Opción B (rápida, community):** `cosyvoice3_lora_ft.ipynb` usa `AudioDataset` que hace **extracción online** (el `run.sh` nota: *"embedding/token extraction is not necessary now as we support online feature extraction"*). Usar Opción B para iterar rápido; Opción A para training final.

### 4.4 Optimizaciones a nivel Notebook Colab/Kaggle (T4 16 GB)

Estas son **técnicas probadas en comunidad** para que el fine-tuning LoRA quepa y corra estable en T4 gratis:

| Técnica | Implementación concreta | Ahorro / Ganancia |
|---------|------------------------|-------------------|
| **Montaje Drive persistente + checkpoint cada N steps** | `from google.colab import drive; drive.mount('/content/drive')`<br>`SAVE_DIR = '/content/drive/MyDrive/vozlatam/checkpoints'`<br>En `train.py` o callback: `if step % 500 == 0: torch.save(lora_state_dict, f'{SAVE_DIR}/lora_step_{step}.pt')` | Evita perder todo al corte de 12 h; resume en minutos. |
| **DataLoader optimizado** | `num_workers=2`, `prefetch_factor=4`, `persistent_workers=True`, `pin_memory=True`<br>Dataset online: cachear embeddings/tokens en `/tmp/cosyvoice_cache/` (RAM disk) tras primera época | ~30 % más throughput; evita cuellos de CPU. |
| **Gradient Accumulation + Batch micro** | `per_device_train_batch_size=2` (realmente cabe 1–2 en T4 con LoRA) + `gradient_accumulation_steps=8` → batch efectivo 16 | Estabilidad de gradiente sin OOM; simula batch 16. |
| **Mixed Precision + Gradient Checkpointing** | `fp16=True` en `TrainingArguments` / `Trainer`<br>`model.gradient_checkpointing_enable()`<br>`model.config.use_cache = False` (obligatorio con checkpointing) | VRAM ~7–8 GB vs 12+ GB sin checkpointing. |
| **Optimizador 8-bit (bitsandbytes)** | `pip install bitsandbytes`<br>`optimizer = bnb.optim.AdamW8bit(lora_params, lr=1e-4, betas=(0.9,0.95), weight_decay=0.01)` | -0,5–1 GB VRAM extra; mismo convergence. |
| **Limitar `max_seq_len` dinámicamente** | Calcular `max_len = min(2048, max(text_tokens) + max(speech_tokens) + 100)` por batch; pasar a `train.py` via `--max_seq_len` | Evita padding innecesario → menos compute/VRAM. |
| **Logging ligero + WandB offline** | `wandb.init(mode="offline", dir="/tmp/wandb")` → `wandb.sync` al final<br>Log cada 50 steps: `loss`, `lr`, `grad_norm`, `gpu_mem_allocated` | Sin dependencia red; sync al reconectar. |
| **Auto-resume script (cron en Colab)** | Celda aparte que corre cada 10 min:<br>`import os, glob; ckpts = sorted(glob.glob(f'{SAVE_DIR}/lora_step_*.pt')); latest = ckpts[-1] if ckpts else None`<br>Si `latest` y no hay proceso `train.py` vivo → relanzar con `--resume_from_checkpoint {latest}` | Recupera automático tras desconexión / OOM kill. |
| **Liberar caché CUDA entre evals** | `torch.cuda.empty_cache(); gc.collect()` en `on_evaluate` callback | Previene fragmentación VRAM en runs largos. |
| **Desactivar `torch.compile` en training** | `torch._dynamo.config.suppress_errors = True` (solo para inferencia) | `torch.compile` + LoRA + grad checkpointing = errores extraños en T4. |
| **Seed fijo + determinismo** | `torch.manual_seed(42); torch.cuda.deterministic = True; torch.backends.cudnn.benchmark = False` | Reproducibilidad exacta para comparar rondas Teacher-Student. |

**Plantilla mínima de celda de entrenamiento (copia-pega en Colab):**

```python
# 1. Montaje Drive
from google.colab import drive
drive.mount('/content/drive')
SAVE_DIR = '/content/drive/MyDrive/vozlatam/checkpoints'
os.makedirs(SAVE_DIR, exist_ok=True)

# 2. Instalación mínima
!pip install -q peft bitsandbytes wandb faster-whisper speechbrain utmos

# 3. Clonar repo + parche LoRA
!git clone https://github.com/FunAudioLLM/CosyVoice.git
%cd CosyVoice
# (aplicar patch peft a train.py: wrap Qwen2.5 con get_peft_model, target_modules=...)

# 4. Config training (ejemplo con Trainer HF style)
from transformers import TrainingArguments, Trainer
training_args = TrainingArguments(
    output_dir=SAVE_DIR,
    per_device_train_batch_size=2,
    gradient_accumulation_steps=8,
    num_train_epochs=4,           # ~4k-6k steps
    learning_rate=1e-4,
    warmup_ratio=0.05,
    fp16=True,
    gradient_checkpointing=True,
    optim="adamw_bnb_8bit",
    logging_steps=50,
    save_steps=500,
    eval_steps=500,
    evaluation_strategy="steps",
    load_best_model_at_end=True,
    metric_for_best_model="eval_wer",
    greater_is_better=False,
    report_to="wandb",
    run_name="cosyvoice3_lora_santiaguero_v1",
    dataloader_num_workers=2,
    dataloader_prefetch_factor=4,
    dataloader_pin_memory=True,
    remove_unused_columns=False,
    seed=42,
)

# 5. Trainer con callbacks: checkpoint Drive, empty_cache, auto-resume
trainer = Trainer(
    model=peft_model,
    args=training_args,
    train_dataset=train_ds,
    eval_dataset=eval_ds,
    callbacks=[DriveCheckpointCallback(SAVE_DIR), EmptyCacheCallback()],
)

# 6. Resume automático si existe checkpoint
last_ckpt = max(glob.glob(f'{SAVE_DIR}/lora_step_*.pt'), default=None)
trainer.train(resume_from_checkpoint=last_ckpt)
```

> **Nota:** El patch a `train.py` oficial consiste en (a) cargar `CosyVoice3ForCausalLM` con `AutoModel`, (b) `peft_model = get_peft_model(model.model, LoraConfig(r=64, lora_alpha=128, target_modules=[...], dropout=0.1, bias="none", task_type="CAUSAL_LM"))`, (c) pasar `peft_model` al `Trainer`. Ver issue #281 y `cosyvoice3_lora_ft.ipynb` community para diff exacto.

### 4.4 Evaluación (speaker-disjoint hold-out)

| Métrica | Herramienta | Target |
|---------|-------------|--------|
| **WER** | Whisper large-v3 (faster-whisper) | ≤ 8 % |
| **UTMOS** | `utmos` pkg (GPU) | ≥ 3,8 |
| **Speaker SIM** | ECAPA-TDNN (SpeechBrain) / WavLM | ≥ 0,75 coseno |
| **MOS humano (ciega)** | 5 cubanos nativos, escala 1–5 vs ElevenLabs/Google | ≥ 4,0 / 5,0 |
| **Latencia streaming** | First-chunk en T4 | ≤ 200 ms |
| **RTF** | Single utterance T4 | ≤ 0,18 |

---

## 5. Pipeline de Inferencia Optimizada (T4 → Producción → Edge)

| Entorno | Stack recomendado | Componentes cubiertos | LoRA | Streaming | RTF / Latencia esperada | Esfuerzo integración |
|---------|-------------------|----------------------|------|-----------|------------------------|----------------------|
| **Dev gratis (Colab/Kaggle T4)** | **async_cosyvoice adaptado a CosyVoice 3** + vLLM 0.11 + LoRA load | LLM (vLLM) + Flow + Vocoder (PyTorch) | **Sí** (vLLM `--lora-path`) | **Sí** FastAPI chunk-wise ~200 ms | RTF **0,12–0,18**; first-chunk **150–250 ms** | Medio (portar async_cosyvoice de CV2→CV3) |
| **Producción GPU única (RTX 3090/4090 / T4 upgrade)** | **FlashCosyVoice (port CV3)** **o** **Triton+TRT-LLM (LLM) + PyTorch Flow/Vocoder** | Full pipeline (LLM+Flow+Vocoder) | **Parcial** (cargar LoRA en LLM antes de iniciar engine) | Flash: **No (offline)**; Triton: **Sí** gRPC streaming | Flash RTF **0,08–0,10** (H800) → **0,12–0,15** (3090); Triton RTF **0,05 (batch 16)** offline, streaming first-chunk **~740 ms (L20)** | Flash: Alto (port + benchmarks); Triton: Medio (docker oficial) |
| **CPU / Edge (sin GPU / ARM)** | **ONNX Runtime + `ayousanz/cosy-voice3-onnx`** | Full pipeline (14 ONNX) | **No** (re-exportar ONNX tras cada LoRA) | **No** (offline) | CPU RTF **~0,8** (i7); GPU RTF **~0,15–0,2** (T4) | Bajo (ya empaquetado) |
| **Híbrido GPU+CPU fleet** | **BentoML / Ray Serve**: vLLM LLM (GPU, LoRA) + ONNX Vocoder (CPU) | LLM acelerado + Vocoder CPU | **Sí** (solo LLM) | **Sí** (async) | End-to-end RTF **~0,12** | Alto (orquestación) |

**Decisión pragmática para VozLatam hoy:**  
1. **Semana 1–2:** Dev en Colab con **async_cosyvoice CV3 + vLLM 0.11 + LoRA** (iterar training/inferencia rápido).  
2. **Semana 3:** Benchmark **FlashCosyVoice portado a CV3** vs **Triton+TRT-LLM** en GPU propia / Cloud GPU; elegir uno para staging.  
3. **Paralelo:** Exportar **ONNX** del mejor LoRA para edge/CPU fallback.

---

## 6. Fases y Criterios de Salida (Definition of Done)

| Fase | Entregable | DoD (medible) | Duración estimada |
|------|------------|---------------|-------------------|
| **0. Preparación datos** | `DTset_organizado/` limpio (borrar `None/`), parquet ready (online o offline), `train.csv/eval.csv` actualizados con 1.356/145 splits reales | 1.501 clips válidos, 0 infiltrados en train, metadata CSV consistente | 0,5 días |
| **1. Teacher Sintético** | 5k–10k clips sintéticos filtrados (WER≤0,08, UTMOS≥4,0, SIM≥0,85) en `data/synthetic/` | ≥ 3k clips pasan gate; distribución speakers/edades similar a real | 1–2 días (Colab T4) |
| **2. LoRA Training v1 (Solo Real)** | `cosyvoice3_lora_rank64_real_only.pt` (2k steps, fase 1 curriculum) | Eval hold-out: WER ≤ 10 %, UTMOS ≥ 3,6, SIM ≥ 0,70 | 0,5 días (T4) |
| **3. LoRA Training v2 (Real + Sintético 30/70)** | `cosyvoice3_lora_rank64_hybrid_v1.pt` (4k–6k steps totales) | **Target DoD:** WER ≤ 8 %, UTMOS ≥ 3,8, SIM ≥ 0,75, MOS humano ≥ 4,0/5 (5 cubanos ciegos) | 1 día (T4) |
| **4. Ronda 2 opcional (50/50)** | `cosyvoice3_lora_rank64_hybrid_v2.pt` | No degradación vs v1; Δ MOS < 0,05; speaker drift < 15 % | 0,5 días |
| **5. Inferencia Dev Stack** | Notebook Colab/Kaggle + `async_cosyvoice_cv3` serving LoRA v2, streaming demo, benchmark RTF/latencia | RTF ≤ 0,18, first-chunk ≤ 250 ms, 5 concurrentes estables | 1 día |
| **6. Export ONNX (Edge)** | `cosyvoice3_lora_v2_onnx/` (14 ONNX con LoRA fusionado) | CPU RTF ≤ 1,0, calidad equiparable a GPU (WER diff < 1 %) | 0,5 días |
| **7. Producción Stack Decision** | Doc `INFERENCE_STACK_DECISION.md` con benchmarks FlashCosyVoice-CV3 vs Triton+TRT-LLM en GPU objetivo | RTF, latencia, VRAM, LoRA swap time, streaming concurrentes documentados | 1–2 días |
| **8. Verticales MVP (paralelo)** | Voice Studio (prompt → voz), Cuban Generator (catálogo 54 refs + 6 diseñadas), Document Studio (PDF→M4B -16 LUFS) | Cada vertical: API funcional, demo end-to-end, métricas de calidad | 2–3 semanas |

**Hitos de calidad no negociables (Gate global):**  
- **MOS cubano nativo ≥ 4,0 / 5,0** (ciega vs ElevenLabs/Google)  
- **WER ≤ 8 %** en 6 speakers hold-out  
- **Speaker SIM ≥ 0,75** (ECAPA)  
- **Latencia streaming ≤ 200 ms first-chunk** en T4  
- **RTF ≤ 0,18** single utterance T4  

---

## 7. Riesgos y Mitigaciones (basados en evidencia)

| Riesgo | Probabilidad | Impacto | Mitigación concreta |
|--------|--------------|---------|---------------------|
| **No existe LoRA oficial CosyVoice 3** | Alta | Alto | Usar wrapper PEFT community (`peft.LoraConfig` en Qwen2.5-0.5B) + validar que `train.py` acepta `model.model = get_peft_model(...)`; testear en Colab antes de comprometer compute. |
| **Overfitting con 41 min reales** | Alta | Alto | Curriculum (real → sintético), early stopping en eval speaker-disjoint, SpecAugment + speed perturb estrecho, replay multilingüe 5 %. |
| **Acento santiaguero se diluye con sintético** | Media | Alto | Gate estricto (SIM ≥ 0,85 vs speaker real), max 2 rondas self-improvement, reinjectar 5 % real cada ronda. |
| **VRAM OOM en T4 al unfreeze Flow** | Media | Medio | Mantener Flow congelado en v1; solo unfreeze en v2 si VRAM < 14 GB con batch 8 + grad checkpointing. |
| **async_cosyvoice no soporta CosyVoice 3 out-of-the-box** | Alta | Medio | Portar: cambiar `CosyVoice2ForCausalLM` → `CosyVoice3ForCausalLM`, actualizar tokenizer/flow/vocoder imports; 1–2 días dev. |
| **FlashCosyVoice no tiene CosyVoice 3 ni streaming** | Alta | Medio | No bloquear: usar como benchmark offline; para streaming ir a Triton o async_cosyvoice. |
| **LoRA no portable a ONNX/TensorRT sin re-export** | Cierta | Medio | Automatizar export ONNX (`export_onnx.py` oficial) tras cada LoRA aprobado; versionar `cosyvoice3_lora_vX_onnx/`. |
| **Licencia base F5-TTS (CC-BY-NC) contamina modelo fusionado** | Cierta | Crítico | **Distribuir SOLO pesos LoRA propios (Apache 2.0)**; usuario fusiona localmente; documentar en Model Card: `license: "apache-2.0 (LoRA), cc-by-nc-4.0 (F5-TTS base), cc-by-nc-sa-4.0 (Patriae dataset)"`. |
| **Uso malicioso (deepfakes, suplantación)** | Alta | Crítico | Watermarking **SynthID** obligatorio en TODO audio generado; **C2PA credentials**; consentimiento revocable < 5 min; rate limiting estricto; canal reporte abusos. |

---

## 8. Stack de Servicios Gratuitos (confirmados Oct 2026)

| Servicio | Uso en VozLatam | Límite gratis | Nota |
|----------|-----------------|---------------|------|
| **Google Colab (T4)** | Fine-tuning LoRA, inferencia dev, synthetic gen | 12 h/sesión, T4 16 GB | Checkpoints cada 500 steps en Drive; auto-reconnect script. |
| **Kaggle (T4)** | Paralelizar training / synthetic gen | 30 GPU-h/semana | Útil para ronda 2 sintética mientras Colab entrena. |
| **Hugging Face Spaces** | Demo/playground (CPU) | CPU gratis, GPU pago | Solo para UI estática; inferencia real en Colab. |
| **Vercel (Hobby)** | Frontend Next.js 14 deploy | Gratis | SSR/SSG, Server Actions, edge functions. |
| **Supabase / Neon (Free)** | PostgreSQL + pgvector + Storage + Redis (Upstash) | 500 MB PG, 1 GB Storage | Auth, metadata, embeddings cache. |
| **Gemini 1.5 Flash (Free tier)** | Document parsing, RAG, Auto-mode, Interview LLM | 1.500 req/día | Contexto 1,5M tokens; enough para Document Studio. |
| **Groq (Free)** | Whisper large-v3 STT para WER benchmark | Gratis | Muy rápido; usar para eval automático. |
| **Cloudflare R2 / Supabase Storage** | Audio files, documents, models | 10 GB / mes | CDN global, S3-compatible. |
| **NVIDIA NIM (Free tier)** | Discovery dinámico + fallback TTS en Colab | Rate limited | Opcional; solo si vLLM local falla. |

---

## 9. Próximos Pasos Inmediatos (Esta Semana)

| # | Acción | Responsable | Comando / Inicio |
|---|--------|-------------|------------------|
| **1** | **Limpiar dataset**: borrar `DTset_organizado/None/`, actualizar `train.csv/eval.csv` con 1.356/145, generar parquet (online) | Data | `rm -rf DTset_organizado/None`; `python preparar_f5tts.py --out DTset_organizado --root /mnt/data` |
| **2** | **Prototipo LoRA training** en Colab: wrapper PEFT + `train.py` (fase 1 solo real, 2k steps) | ML | Clonar `FunAudioLLM/CosyVoice`, añadir `peft` en `train.py`, lanzar `torchrun` con `conf/cosyvoice3.yaml` + `ds_stage2.json` |
| **3** | **Generar sintético v1** con Patriae (5k clips) + gate Whisper/UTMOS/ECAPA | ML | Notebook Colab: `patriae.infer()` loop → filtrado → `data/synthetic/` |
| **4** | **Adaptar async_cosyvoice a CosyVoice 3** (cambiar modelo, tokenizer, flow, vocoder imports) | Backend | Fork `qi-hua/async_cosyvoice`; editar `runtime/fastapi/server.py` y gRPC; test LoRA load vLLM 0.11 |
| **5** | **Levantar FastAPI base + Next.js 14 + NextAuth v5 (6 dígitos)** | Fullstack | `npx create-next-app@latest vozlatam-web --typescript --tailwind --app`; `pip install fastapi uvicorn pydantic-settings celery redis` |
| **6** | **Document Studio: Upload → Parse (Gemini 1.5 Flash)** | Backend | `POST /v1/documents/upload` → Gemini Flash → markdown estructurado → RAG |
| **7** | **Voice Banking: Consent Flow + Watermark Pipeline (SynthID + C2PA)** | Backend/Legal | `vozlatam/services/voice_banking.py`; integrar `google/synthid` + `c2pa-python` |
| **8** | **Benchmark inference stack**: async_cosyvoice vs FlashCosyVoice-CV3-port vs Triton+TRT-LLM en T4/3090 | ML/Infra | Script unificado: 100 utterances, medir RTF, first-chunk, VRAM, concurrencia, LoRA swap time |
| **9** | **Export ONNX del mejor LoRA** (tras fase 3) | ML | `python cosyvoice/bin/export_onnx.py --model_dir ./exp/lora_v2` → test CPU/GPU RTF |
| **10** | **Congelar decisiones en `INFERENCE_STACK_DECISION.md` y `MODEL_CARD_LORA.md`** | Lead | Template Model Card HF + licencias + métricas + limitaciones honestas. |

---

## 10. Referencias Primarias (para auditoría)

| Ref | Qué contiene | URL |
|-----|--------------|-----|
| CosyVoice README | Modelos, capacidades, vLLM 0.11, Triton+TRT-LLM roadmap, docker | https://github.com/FunAudioLLM/CosyVoice |
| `examples/libritts/cosyvoice3/run.sh` | Training pipeline oficial (stages, deepspeed, configs, componentes llm/flow/hifigan, fine-tune desde checkpoint) | https://github.com/FunAudioLLM/CosyVoice/blob/main/examples/libritts/cosyvoice3/run.sh |
| `vllm_example.py` | Uso oficial vLLM con CosyVoice 2 y 3 (`load_vllm=True`, `fp16=False` para CV3) | https://github.com/FunAudioLLM/CosyVoice/blob/main/vllm_example.py |
| `runtime/triton_trtllm/README.Cosyvoice3.md` | Triton+TRT-LLM para CV3: stages export, docker `soar97/triton-cosyvoice:25.06`, benchmarks L20 (streaming p50 740 ms, offline RTF 0.05–0.11) | https://github.com/FunAudioLLM/CosyVoice/blob/main/runtime/triton_trtllm/README.Cosyvoice3.md |
| `async_cosyvoice` README | vLLM 0.7.3 para CV2, FastAPI/gRPC, streaming 150–250 ms, RTF 0.10–0.15, 10 concurrentes 4070 | https://github.com/qi-hua/async_cosyvoice |
| `FlashCosyVoice` README | vLLM from-scratch CV2, LLM+Flow acelerados, offline batch, H800 RTF 0.055 (9×), TODO CV3/LoRA/streaming | https://github.com/xingchensong/FlashCosyVoice |
| `ayousanz/cosy-voice3-onnx` | 14 ONNX full pipeline, CPU RTF ~0.8, GPU RTF ~0.15, sin LoRA/streaming | https://huggingface.co/ayousanz/cosy-voice3-onnx |
| PEFT LoRA issue #281 | Community wrapper `peft.LoraConfig(r=64)` en Qwen2.5-0.5B, fp16, grad checkpointing, ~7 GB VRAM T4 | https://github.com/FunAudioLLM/CosyVoice/issues/281 |

---

## 11. Cómo Mantener Este Plan Vivo

1. **Cada experimento de training** → actualizar §4 (hiperparámetros reales, steps, métricas) y §6 (DoD cumplido/no).  
2. **Cada benchmark de inferencia** → actualizar §5 (tabla comparativa con números medidos).  
3. **Cada decisión de stack** → añadir entrada en `INFERENCE_STACK_DECISION.md` con fecha, métricas, trade-offs.  
4. **Cada paper/repo nuevo relevante** → añadir en §10 con columna "Por qué importa para VozLatam".  
5. **Revisión programada:** Post fase 3 (LoRA hybrid v1) — confirmar gate MOS ≥ 4,0 antes de ir a producción.

---

> **Este plan es ejecutable hoy con recursos gratis (Colab/Kaggle T4) y decisiones basadas solo en fuentes primarias verificadas.**  
> **Fuente de verdad:** `github.com/vozlatam/vozlatam` → `PLAN_MAESTRO_VOZLATAM.md`  
> **Última actualización:** Nov 2026 — Equipo VozLatam