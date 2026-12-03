# PLAN MAESTRO VOZLATAM — v2.4 (MVP medible, spikes go/no-go)

> **Fecha:** 02-dic-2026. **Sustituye a:** v2.3 (01-dic), v2.2 (30-nov), v2.1 (29-nov), v2.0 (28-nov) y v1.0 (`docs/legacy/PLAN_MAESTRO_VOZLATAM_v1.md`).
> **v2.4 (kit de entrenamiento, 02-dic):** se construyó `kit/` para ejecutar Fase 2 en Colab/Kaggle — `build_dataset.py` (manifiestos → 24 kHz → features → parquet), `conf/cosyvoice3_lora.yaml`, `train_lora.py` (LoRA con `peft` + export fusionado), `eval_protocol.py` (eval pre-registrada) y dos notebooks (S1+entrenamiento, baseline Fase 0). **Hallazgos verificados en el código oficial** que cambian el plan: (a) `CosyVoice3LM.forward` exige `instruct_token` → el parquet necesita columna `instruct`; (b) al inferir, `prompt_text` debe contener `<|endofprompt|>` (assert en `llm.py:587`), convención `"You are a helpful assistant.<|endofprompt|>" + transcripción`; (c) el filtro oficial descarta <1 s: con `min_length: 25` se pierden 27 clips en vez de 397; (d) `Matcha-TTS` es submódulo y hay que instalarlo; (e) `73/Deje_18.wav` es AIFF-C con duración vacía en `metadata.csv` (train 32,87 min) y `44/Dat_2.wav` está duplicado en dev (161 clips únicos); (f) la inyección LoRA debe envolver **`model.llm.model.model` (`Qwen2Model`)**, no el `Qwen2ForCausalLM`: `CosyVoice3LM` hereda de `Qwen2LM` y su `forward` usa `self.llm.model.model.embed_tokens` (`llm.py:366/390`), y envolver el ForCausalLM desplaza esa cadena. Ver `kit/README.md` (tabla verificado / NO VERIFICADO).  
> **v2.3 (ejecución de Fase 0, 01-dic):** **licencia de pesos CV3 RESUELTA** — la model card declara `license: apache-2.0` (API HF + README verificados 01-dic; antes se creía no declarada); **manifiestos regenerados** desde `metadata.csv` (`manifests/` train 1.194/41 spk, dev 162/7 spk, eval 145/6 spk; 0 audios faltantes); **dev split ejecutado** con regla rev.3 (7 speakers/162 clips, semilla 42); nomenclatura infiltrados corregida (12 códigos a nivel PDF vs 2 speakers/14 clips en metadata); `DTset_organizado/None/` eliminado (28/28 gemelos byte-idénticos, 0 referencias); inventario textual (6,1 % con dígitos, 3,1 % con marcas `< >`); entregables `EVAL_PROTOCOL.md`, `DATA_QC_REPORT.md`, `LICENSE_ANALYSIS.md`, `PLANTILLA_PATRIAE.md`. **Patriae re-verificado:** el repo `Patriae/patriae-cuban-dialect-model` es un LLM de texto; el TTS real (`somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`) es gated y **CC-BY-NC-SA-4.0** (corrige la premisa "MIT"); el audio `cuban-voices-dataset` no es público.  
> **v2.2 añade (tras verificación en código fuente):** normalizador de texto del frontend usa `inflect` en inglés para números no chinos → auditoría TN en S1 y QC de patrones textuales; `add_zero_shot_spk()` verificado → referencias eval deterministas con caché de perfil; **manifiestos train.csv/eval.csv rotos** (rutas absolutas a `D:\Marcos\Prog\TTS\...` inexistente) → regeneración es BLOQUEANTE; hallazgo de datos: **361 clips / 9,76 min / 24,1 % con edades 100–121** (verificar 3–4 contra el PDF); test de sign-flip como co-primario del gate (bootstrap percentil degenera con n=6); WER floor del ASR en Fase 0; SIM dual ECAPA + CAMPPlus; DNSMOS primaria / UTMOS solo comparativa; `instruct2` en español = mini-spike, no baseline asumido; experimento de concatenación de utterances contiguas en S1; `pip freeze` en manifiesto; sintético generado con base CV3 = no-redistribuible por defecto hasta licencia; solicitud Patriae con plazo de 5 días; reclutamiento del panel humano inicia semana 1.
> **v2.1 añade:** regla de decisión pre-registrada con bootstrap por speaker y MDE (§3.2), dev split obligatorio desde el día 1 (§2.3), presupuesto de GPU-horas por fase (§4), pool de los 4.815 textos sin audio para sintético (Fase 3), varianza por seed en la corrida final (Fase 2), nomenclatura infiltrados 12 hablantes / 14 clips (§2), licencia de pesos CV3 como **BLOQUEANTE** para redistribución (§6) y `SupportsLoRA` verificado en la clase vLLM de CosyVoice (§1).  
> **Objetivo MVP (2 semanas):** demostrar, con evaluación speaker-disjoint y baseline previo, si un **CosyVoice 3 0.5B + adaptación LoRA del LLM** supera al modelo base en español santiaguero usando recursos gratuitos o <30 USD. La web multi-vertical queda **fuera del camino crítico** (`ARQUITECTURA_WEB_VOZLATAM.md`).

## 0. Correcciones principales respecto a v1

1. **Baseline antes de entrenar.** Sin WER/SIM/UTMOS/RTF del base zero-shot no hay forma de probar mejora.
2. **Nada de HF `Trainer` como receta principal.** Se parte de `cosyvoice/bin/train.py` + `examples/libritts/cosyvoice3/run.sh`; LoRA es un spike, no una integración asumida.
3. **Hiperparámetros anclados al YAML oficial**, no a cifras de blogs: `llm_input_size=896`, `speech_token_size=6561`, 24 kHz, batch dinámico por frames (`max_frames_in_batch=2000`), `accum_grad=2`, `lr=1e-5` para entrenamiento completo.
4. **Batch/steps corregidos.** El entrenamiento usa **1.194 clips train** (1.356 menos los 162 de dev), no 1.501. No se afirma “4k steps = 4–6 épocas”: con batch efectivo 16 serían ~24 épocas/2k steps. Se decide por curva de **dev** (split obligatorio, ver §2.3), no por un número mágico.
5. **Sin promesas de RTF/latencia.** Los números de async_cosyvoice/FlashCosyVoice son de **CosyVoice 2**; los de Triton CosyVoice 3 son de **L20**, no T4. Todo valor VozLatam se medirá.
6. **Capacidades no verificadas retiradas del núcleo:** “Voice Design nativo”, “Emotion Vector 8D”, “multi-speaker 1-pass”, “STS” y “32k contexto” no se dan por confirmados. La documentación oficial consultada sí confirma zero-shot, cross-lingual, `inference_instruct2` (idioma/dialecto/emoción/velocidad/volumen) y bi-streaming con latencia anunciada de hasta 150 ms.
7. **Licencias corregidas (Patriae re-verificado 01-dic-2026):** F5-TTS = **código MIT, pesos preentrenados CC-BY-NC** por Emilia. Patriae: el modelo TTS (`patriae-cuban-speech-tts-model`) declara **`cc-by-nc-sa-4.0`** y es **gated** — la afirmación previa de "MIT" aplicaba a código, **no** al modelo; el dataset de audio (`cuban-voices-dataset`) **no es público**. NC-SA = sin vía comercial sin permiso escrito (ver `LICENSE_ANALYSIS.md` §4b).
8. **Watermarking:** SynthID-Audio no está disponible como librería abierta general. Se usa **AudioSeal** (código y pesos MIT según README oficial, streaming desde 0.2) + **C2PA** cuando se implemente esa fase.
9. **Anti-fuga explícita:** los 6 speakers y textos de eval no participan en entrenamiento, generación sintética, selección de referencias de entrenamiento ni calibración de umbrales.
10. **Privacidad:** audio/transcripciones reales privadas solo se procesan localmente/Colab con herramientas propias; no se envían a Groq, Gemini, NIM u otras APIs.

---

## 1. Hechos verificados y límites del conocimiento

| Tema | Confirmado en fuente primaria | Pendiente / no asumir |
|---|---|---|
| Modelo | `FunAudioLLM/Fun-CosyVoice3-0.5B-2512`; repo `FunAudioLLM/CosyVoice` | **Licencia RESUELTA (01-dic-2026): `apache-2.0`** — verificado en la API de HF (`cardData.license`) y en el README crudo, sin términos adicionales sobre los pesos. Redistribución de merged/LoRA/servicio **permitida** con atribución + NOTICE. Evidencia y residuales en `LICENSE_ANALYSIS.md` §1 |
| Código | Repo con `LICENSE` Apache 2.0 | Apache del código no prueba licencia de todos los checkpoints |
| Entrenamiento | `examples/libritts/cosyvoice3/run.sh`: prepara datos, entrena por separado `llm`, `flow`, `hifigan`; promedia checkpoints; exporta JIT/ONNX | No hay receta LoRA oficial CosyVoice 3 |
| YAML CV3 | 24 kHz; LLM 896→896; `speech_token_size=6561`; batch dinámico; `max_frames_in_batch=2000`; `accum_grad=2`; Adam `lr=1e-5`; warmup 2500; `max_epoch=200` | VRAM real en T4 con LoRA y dynamic batch; los valores exactos del YAML se validan **de facto en S1** al clonar el repo (si difieren, se actualiza esta fila) |
| vLLM | `vllm_example.py`: `AutoModel(..., load_vllm=True)` para CV2/CV3; README indica vLLM 0.11.x+ V1 y 0.9 legacy. **Verificado además:** la clase `CosyVoice2ForCausalLM` declara `SupportsLoRA` (`cosyvoice/vllm/cosyvoice2.py`, línea 33) | El ejemplo **no carga LoRA**. Compatibilidad T4/LoRA/multi-LoRA = spike, pero **con prior a favor** (ver S4) |
| Triton/TRT-LLM | `runtime/triton_trtllm` sí tiene solución CosyVoice 3 con LLM TRT-LLM + módulos Triton; benchmarks L20: offline RTF 0,1091 (batch 1)→0,0501 (batch 16); streaming 4 tareas first chunk p50 740 ms | No extrapolar a T4; probar solo en GPU de producción candidata |
| async_cosyvoice | CosyVoice 2, vLLM 0.7.3; RTF 0,25–0,30→0,10–0,15; first pack 150–250 ms | **No es evidencia para CosyVoice 3**; port fuera del MVP |
| FlashCosyVoice | CosyVoice 2, offline batch; H800 RTF 0,055 (LLM bf16 + flow fp16); CV3 en TODO | Fuera del MVP |
| F5-TTS / Patriae | F5: código MIT, pesos CC-BY-NC. Patriae: **verificado 01-dic — `cc-by-nc-sa-4.0` y gated** (no MIT), base `F5TTS_Base`, ~5 h/2.820 muestras | NC-SA bloquea uso comercial del modelo; audio no público → solicitud con plazo de 5 días |
| AudioSeal | Watermark localizado para audio, detector, streaming 0.2; README: cambio a **MIT completo incluidos pesos** (12-abr-2024) | Integrar y medir robustez cuando exista API pública |
| Frontend/TN | Verificado en código: `cosyvoice/cli/frontend.py` usa `ttsfrd` si existe o fallback, y **`inflect` en inglés** (`spell_out_number` → `number_to_words`) para números no chinos; `inflect==7.3.1` en requirements | **No hay normalizador español confirmado**: textos con números/montos/abreviaturas del corpus pueden degradarse → auditoría en S1 + QC de patrones |
| API referencias | Verificado: `CosyVoice.add_zero_shot_spk(prompt_text, prompt_wav, spk_id)` + `save_spkinfo()` (`cosyvoice/cli/cosyvoice.py`) | Perfil de speaker cacheable → referencias eval deterministas y reproducibles entre sistemas |

**Regla de evidencia:** toda cifra no medida por VozLatam se etiqueta como “referencia externa” o “objetivo de diseño”, nunca como resultado esperado garantizado.

---

## 2. Datos: estado, limpieza y protocolo anti-fuga

### 2.1 Estado medido

- 1.501 filas de metadata = **1.500 clips únicos**, 41,52 min; mediana 1,33 s; 88 % <3 s; clips ≥1,5 s = 28,9 min. Un archivo es AIFF-C con extensión `.wav` (`73/Deje_18.wav`, 2,58 s, duración vacía en metadata) y `44/Dat_2.wav` tiene dos filas.
- 54 speakers; split operativo tras regenerar manifiestos: **train 1.194 clips / 41 speakers / 32,87 min**, **dev 161 clips únicos (162 filas) / 7 speakers / 4,17 min**, **eval 145 clips / 6 speakers / 4,52 min** (berta, cecilia, concepcion, idalberto, marlen, sergio). 0 audios faltantes.
- Infiltrados (corregido 01-dic): `infiltrados.json` lista **12 códigos a nivel PDF** (etiquetas por-grabación `b`, `c`, `d`… o valores ambiguos; celia, graciela, aimee, berta, alina, fátima, domitila, hugo, eduardo, caridad, maría, jazmín). En metadata, `es_infiltrado=True` marca **2 speakers / 14 clips** (berta 13 + fátima 1) = exactamente los clips sin edad numérica. ⚠️ **berta es speaker de eval** — no afecta el gate (edad no entra en SIM/WER), pero su identidad queda a verificar por escucha en Fase 0. Nomenclatura fija en `DATA_QC_REPORT.md`: *12 códigos-infiltrados a nivel PDF, 2 speakers/14 clips afectados en metadata*.
- 4.815 utterances sin audio: solo texto, no son horas extra de entrenamiento TTS.

### 2.2 Fase de QC (antes de entrenar)

1. **Manifiestos — RESUELTO (01-dic):** los `train.csv`/`eval.csv` viejos eran formato F5 con **rutas absolutas a `D:\Marcos\Prog\TTS\DTset_organizado\...`** (inexistente aquí), sin `speaker_id` y con mojibake. Regenerados desde `metadata.csv` con `scripts/regenerar_manifiestos_qc.ps1` → `manifests/train.csv|dev.csv|eval.csv` (pipe, rutas relativas, UTF-8 sin BOM). Verificación: 1.501/1.501 audios existen, eval reconstruido 145/145. `DTset_organizado/None/` eliminado (28/28 gemelos byte-idénticos de `unknown/`, 0 referencias).
2. Borrar solo `DTset_organizado/None/` tras verificar hashes contra `unknown/`; decidir por política si los 14 clips infiltrados quedan fuera del entrenamiento principal (nomenclatura: 12 hablantes, 14 clips).
2b. **Inventario de patrones textuales** (dígitos, montos, %, siglas, abreviaturas conversacionales): alimentan la auditoría TN de S1 y deciden si hace falta normalización propia antes de entrenar.
2c. **Verificar edades extremas contra el PDF:** **361 clips / 9,76 min / 24,1 %** del corpus tiene edades 100–121 (liuba 103a×115, nelson 104a×104, puchunga 106a×39, patricia 111a×33, vilma 110a×23, fonseca 121a…). Los valores vienen de la fuente (`valor_edad_original` coincide), no del parser: verificar 3–4 casos contra el PDF. Importa para la interpolación (edad, sexo) del producto y para estratificar dev.
2. Regenerar manifiestos desde `metadata.csv` como fuente única; corregir `README.md` y `TTS_DATASET_SUMMARY.txt` (valores antiguos 1.369/132/5 voces).
3. Validar pares: WAV legible, mono/canales, duración coherente, texto no vacío, caracteres raros y transcript normalizado.
4. QC local: VAD/recortes y SNR si hay herramienta disponible; `faster-whisper large-v3` local para marcar discrepancias texto-audio (no borrar automáticamente por un umbral arbitrario); revisión manual de una muestra estratificada.
5. Elegir **1–2 referencias limpias de 3–10 s por speaker train**; registrar `refs_train.csv`. Para speakers sin referencia larga, marcar calidad baja en vez de inventar audio.
6. Normalizar texto para WER y generación: minúsculas, puntuación, números y espacios con una función versionada; guardar texto crudo y normalizado.

### 2.3 Anti-fuga (obligatorio)

- Sintético solo con los **41 speakers de entrenamiento** (48 train **menos los 7 speakers apartados para dev** — usar referencias de un speaker de dev en generación contaminaría las decisiones de sweep igual que contaminaría eval) y textos externos o de train.
- Dedup de texto normalizado entre train/sintético y eval: intersección vacía.
- Los speakers eval solo aparecen en inferencia de evaluación; su audio de referencia debe ser distinto de la utterance objetivo.
- **Dev split — EJECUTADO (01-dic), 7 speakers / 162 clips:** amalia, adelaida, liliana, sucel, martinez, pedro@Hoy, saldivar (semilla 42, estratificado por sexo, 15–60 clips, sin infiltrados, edad < 100; regla rev.3 en `scripts/regenerar_manifiestos_qc.ps1` y `EVAL_PROTOCOL.md` §1). Los 8 speakers grandes (>60 clips: helena 206, ivon 129, liuba 115, ruben 110, nelson 104, jimena 97, carlos@Coo 88, orlando 73) se quedan en train. Los 6 speakers de eval solo se miden en el gate final. Train operativo: 41 speakers / 32,87 min.

---

## 3. Baseline y evaluación (`EVAL_PROTOCOL.md` a crear)

### 3.1 Baselines en el mismo protocolo

1. **CosyVoice 3 base zero-shot** con referencias reales, sin entrenamiento.
2. **Patriae zero-shot** solo como comparador de investigación (pesos TTS NC-SA verificados 01-dic, gated); **nunca** baseline comercial sin permiso escrito.
3. **Mini-spike (15 min), no baseline asumido:** base CosyVoice 3 con `instruct2` de acento/dialecto **en español**. Los ejemplos oficiales de instruct2 están en chino (dialecto/velocidad); no hay instrucción de acento en español validada. Si no funciona, se retira y **no cuenta como palanca del Plan B #1**.

Generar las 145 utterances eval (o un subconjunto fijo documentado para iteración rápida) con seed/config fijas. Guardar audio, logs y commit del código.

### 3.2 Métricas

| Métrica | Protocolo mínimo | Uso |
|---|---|---|
| WER | `faster-whisper large-v3`, `language=es`, config fija; texto normalizado idéntico para hipótesis/referencia; reportar global y por speaker | Inteligibilidad |
| Speaker SIM | ECAPA-TDNN o WavLM fijo; referencia limpia y disjunta del clip objetivo; coseno global y por speaker | Identidad de voz |
| UTMOS/DNSMOS | Versión y configuración fijadas; no mezclar escalas | Naturalidad automática |
| Datos técnicos | Duración, silencios, clipping, tasa de fallos | Detectar degeneración |
| Inferencia | RTF, tiempo a primer chunk, VRAM pico, concurrencia 1/2/4, cold/warm | Viabilidad T4/producción |
| Humana | Panel ciego de nativos cubanos; muestras aleatorias; misma escala; reportar IC/bootstrap, no solo media | Decisión final, no early stopping diario |

**Regla de decisión pre-registrada** (se fija **antes** de medir el baseline y va en `EVAL_PROTOCOL.md`):

Con 145 clips / 6 speakers, una diferencia de SIM 0,72→0,74 puede ser ruido. Por eso la decisión no es "parece que sí":

1. **Comparación pareada por speaker:** para cada speaker eval, Δ = sistema − baseline en SIM y WER.
2. **Co-primarios con n=6:** (a) **bootstrap por speaker** (10.000 remuestreos, IC 95 %) — grueso a propósito, hace visible la incertidumbre; (b) **test de sign-flip exacto** sobre los 6 Δ pareados: con n=6, el p mínimo de dos colas es ≈ **0,016** (1/2^6) y no depende de remuestrear 6 valores. El gate usa ambos; discrepancia entre ellos = INCONCLUSO.
3. **GO** si el IC del ΔSIM excluye 0 hacia arriba **y** el IC del ΔWER no excluye 0 hacia arriba (que el WER empeore). **NO-GO** si el IC de ΔSIM incluye 0 o excluye 0 hacia abajo. **INCONCLUSO** es un resultado válido y se documenta como tal — no se fuerza un go.
4. **MDE (efecto mínimo detectable):** se calcula en Fase 0 a partir de la varianza entre speakers del baseline. Con n=6 el MDE práctico será grande (orden de ~0,05 de SIM o más). **Coste de ampliar eval, pre-registrado:** cada speaker eval adicional son **~24–30 clips quitados a train**; pasar de 6→10 eval deja train en ~37–38 speakers y ~25 min de los 29 útiles. Ese tradeoff se decide aquí, no a mitad de experimento.
5. **Métricas de naturalidad:** **DNSMOS primaria** (UTMOS está entrenado en inglés/BVCC y puede sesgar en español); **UTMOS solo comparativo entre sistemas**, nunca como número absoluto.
6. **SIM dual:** reportar con **ECAPA (externo)** y **CAMPPlus (interno, `campplus.onnx` del repo)** para evitar que el sistema optimice su propio espacio de embeddings sin ganancia real de identidad.
7. **Referencias eval deterministas:** regla fija por script (p. ej., clip más largo limpio por speaker) + **caché de perfil con `add_zero_shot_spk()` + `save_spkinfo()`** (verificado, §1) para que el baseline sea exactamente reproducible entre sistemas.
8. **Anclaje en git:** esta regla pre-registrada vale porque el plan está commiteado. Cambiar la regla tras medir = nuevo commit con justificación explícita; el commit deja de ser higiene y es parte del método.
9. UTMOS y escucha humana son **secundarios**: no pueden convertir un no-go en go, solo vetar.

Los antiguos targets (WER≤8 %, SIM≥0,75, MOS≥4,0, RTF≤0,18) quedan como **aspiraciones**, no DoD garantizado.

---

## 4. Roadmap con spikes go/no-go

### Fase 0 — Baseline, QC y licencias (día 1–2)

**Entregables:** `DATA_QC_REPORT.md`, `BASELINE_ZEROSHOT.md` (incluye **WER floor**: transcribir los 145 clips reales con faster-whisper y comparar contra transcripciones humanas — si el WER sobre audio real ya es >10 %, la métrica está limitada por el ASR, no por el TTS, y el gate se lee distinto), `EVAL_PROTOCOL.md`, `LICENSE_ANALYSIS.md` (+ **solicitud de licencia Patriae enviada** con plantilla y plazo), referencias de entrenamiento (tras el carve del dev split) y manifiestos limpios. **En paralelo desde semana 1:** reclutamiento del panel humano cubano — tiene lead time de días y arranca antes de que el gate lo necesite.  
**Go:** pipeline de inferencia base reproduce audio **y** el baseline queda medido con la regla de decisión pre-registrada (§3.2), con MDE calculado y registrado en `EVAL_PROTOCOL.md`.  
**No-go:** si el base zero-shot ya supera los objetivos, priorizar producto con selección de referencias y no entrenar por defecto. También si el MDE calculado es tan grande que ninguna mejora razonable sería detectable → ampliar dev/eval antes de gastar GPU en training.

### Fase 1 — Spikes técnicos (día 2–3, una sesión corta cada uno)

| Spike | Prueba | Go | No-go / acción |
|---|---|---|---|
| S1 Datos CV3 | Convertir una muestra a formato oficial; online y offline feature extraction; **auditar TN** generando 5 textos del corpus con números/montos/abreviaturas y escuchando/leyendo la salida del frontend (`inflect` en inglés — ver §1); **experimento de concatenación** de utterances contiguas del mismo speaker en muestras 3–10 s vs clips sueltos; **confirmar bounds reales del filtro** (el YAML muestra `min_length:100 / max_length:6000` con unidades por aclarar) | `train.py` lee datos y hace 10 steps; TN no degrada los 5 textos de prueba; decisión concatenar sí/no tomada por dev | Corregir esquema; si TN degrada, normalización propia antes de entrenar; bounds anotados en esta fila |
| S2 LoRA LLM | Inyectar PEFT **solo en el LLM**, flow/vocoder fuera del run; 50–200 steps | forward/backward + checkpoint + recarga idéntica | Probar rank 16/32, menos módulos; documentar diff |
| S3 Memoria T4 | fp16, dynamic batch reducido, `accum_grad`, grad checkpointing si está soportado | entrena estable y mide VRAM pico | Reducir frames/rank o alquilar 24 GB |
| S4 Servir LoRA | `merge_and_unload()` sobre LLM y export/recarga en inferencia oficial; **probar además** `load_vllm=True` con el adapter (la clase vLLM de CosyVoice declara `SupportsLoRA`, ver §1) | salida equivalente al modelo con adapter; ruta vLLM cargando LoRA sin OOM en T4 | Merge como ruta primaria; vLLM LoRA como aceleración opcional, nunca dependencia del MVP |

**Importante:** no ejecutar un entrenamiento largo hasta completar S1–S4. El “patch PEFT” debe guardarse en `scripts/` con test de recarga; no se presupone que una clase llamada `CosyVoice3ForCausalLM` incluya flow/vocoder ni una loss combinada.

### Fase 2 — Adaptación con datos reales (día 3–6)

- Componente: **LLM únicamente**; flow/vocoder congelados y fuera del entrenamiento MVP.
- Config base: YAML oficial ajustado a T4; fp16 en T4; batch dinámico reducido de forma medida; `accum_grad` para mantener estabilidad.
- LoRA inicial: rank 32 (no 64 por defecto), alpha 64, dropout 0,05–0,1; primero atención (`q/k/v/o`); añadir MLP o subir a rank 64 solo si underfitting y VRAM lo permiten.
- LR: pequeño sweep documentado `{1e-5, 1e-4}`; el `1e-5` oficial corresponde a entrenamiento completo y no necesariamente a LoRA.
- Duración: corridas cortas (p. ej. 200/500 steps) y extensión solo si mejora dev; early stopping por dev + evaluación periódica offline, **no Whisper large-v3 dentro de cada step**.
- Checkpoint cada 250–500 steps en Drive + último estado de optimizador si se necesita resume; promediar checkpoints solo después de comprobar que ayuda.
- **Varianza por seed:** con ~29 min útiles de audio, el resultado de LoRA varía por seed. La corrida final (config elegida) se repite con **2 seeds** (p. ej. 42/43) y se reporta media ± rango de las métricas de dev. Si solo hay presupuesto para una, se reporta la varianza entre los últimos N checkpoints como proxy. La decisión gate nunca se toma con un único run si la diferencia está dentro del rango entre seeds.

**Gate:** si no hay mejora clara frente a baseline en dev, no generar miles de sintéticos todavía: revisar datos, referencias, target_modules, LR y longitud de clips.

**Estado del kit (v2.4, 02-dic):** `kit/README.md` documenta los cinco artefactos y su estado de verificación. Decisiones operativas ya fijadas en código:
- El checkpoint base se carga **antes** de inyectar `peft` (si no, se perderían los pesos al renombrarse `q_proj` → `q_proj.base_layer`). La inyección envuelve `model.llm.model.model` (`Qwen2Model`); envolver el `Qwen2ForCausalLM` rompería `CosyVoice3LM.forward` (`llm.py:366/390`).
- Los checkpoints por epoch guardan **solo adaptadores** (`lora_*`); el `llm.pt` fusionado se genera una vez al final con `merge_and_unload()` y conserva los nombres originales (servible sin `peft`).
- `dtype`: `fp32` por defecto en T4 (`fp16` si hace falta memoria; `bf16` solo Ampere+).
- Política de texto de entrenamiento: `strip_angle` (se eliminan `<` y `>`, artefactos del transcriptor; 44 clips en train).
- El filtro se baja a `min_length: 25` (0,25 s) en el config del kit, en lugar de concatenar utterances: se conserva el 97,7 % de los clips de train sin inventar audio.
- S1 debe confirmar en ejecución lo que aún es **NO VERIFICADO**: que `peft` engancha en `Qwen2Encoder.model`, que `merge_and_unload()` produce un `llm.pt` cargable y que la TN del frontend pronuncia bien dígitos/montos en español.

### Fase 3 — Sintético solo si aporta (día 6–10)

**Teacher por orden de preferencia:**

1. **CosyVoice 3 base zero-shot** con referencias de los 41 speakers de entrenamiento (excluye dev y eval; self-distillation con anclaje real): la licencia Apache-2.0 de los pesos ya está confirmada, evita la cadena F5 CC-BY-NC.
2. **Patriae** solo para experimento de investigación: pesos TTS **NC-SA verificados** (01-dic) → bloqueo comercial de facto, no solo "pendiente de aclarar".
3. Otro teacher multilingüe con licencia claramente permisiva, si se valida calidad cubana.

**Pipeline:** textos deduplicados → generación con referencias de los 41 speakers de entrenamiento (excluye dev y eval) → filtrado local (WER, SIM, UTMOS, duración, silencios/clipping) → revisión de una muestra humana → dataset versionado.  
**Pool de textos:** los **4.815 utterances sin audio** son prompts de generación perfectos y gratis — son transcripciones reales santiagueras, in-domain por definición. Filtrar a los speakers de entrenamiento (excluye dev y eval), dedup normalizado vs eval (§2.3), QC de longitud/idioma/ruido textual, y usarlos como corpus principal de prompts; complementar con textos externos solo si el pool filtrado queda corto.  
**Umbrales:** se calibran sobre distribuciones reales y una muestra escuchada; WER≤8 %/SIM≥0,85/UTMOS≥4,0 son puntos de partida experimentales, no “estándar probado”.  
**Mezcla:** real siempre presente con oversampling; comenzar con una fracción pequeña de sintético (p. ej. 25–30 % de batches) y subir solo si dev mejora. Máximo 2 rondas; parar si baja SIM o se homogeniza prosodia.

### Fase 4 — Inferencia y decisión de serving (día 10–12)

1. **MVP:** `AutoModel` oficial PyTorch con LoRA fusionado; benchmark warm/cold, streaming y RTF en T4.
2. **Spike opcional:** `load_vllm=True` con pesos fusionados; no hacer del hot-swap LoRA una dependencia.
3. **Producción:** comparar vLLM/PyTorch vs Triton TRT-LLM en la GPU real candidata (no en L20 por proxy). `async_cosyvoice`/FlashCosyVoice solo como referencias de diseño o proyecto posterior.
4. **ONNX/edge:** después de validar el modelo; exportar pesos fusionados y comprobar paridad de calidad.

### Fase 5 — Producto (después del gate ML)

Primero un solo flujo end-to-end: seleccionar voz/referencia → texto → audio streaming → descarga. Voice Banking, Audio Description, Interview Simulator, Streamer Tools y Synthetic Data no bloquean este MVP. La especificación está en `ARQUITECTURA_WEB_VOZLATAM.md`, que deberá simplificarse a este primer flujo.

### Presupuesto de GPU-horas por fase (estimación; se recalibra con lo medido)

El riesgo #1 de un plan de 2 semanas es la **cuota**, no la técnica. Colab free es limitado y caduca; **Kaggle (30 GPU-h/semana)** es el fallback inmediato. Estimación con supuestos explícitos:

| Fase | Actividad | Estimación GPU-h (T4) | Supuestos |
|---|---|---|---|
| 0 | Baseline: 145 utts × 3 sistemas + carga de modelos | **1,5–3 h** | ~2–5 s/utt inferencia; una sesión por sistema |
| 1 | Spikes S1–S4 (10–200 steps, probing VRAM) | **3–6 h** | una sesión corta por spike |
| 2 | LoRA real-only: 200 + 500 + 2k steps | **2–4 h** | ~1,5–3 s/step con dynamic batch reducido |
| 3 | Sintético: generar ~5k utts + filtrado (Whisper/SIM/UTMOS) | **6–12 h** | ~4–8 s/utt generación; ~1–3 s/clip filtrado |
| 2+3 | Corrida final 2 seeds × (4k–6k steps) | **4–8 h** | 2 runs × 2–4 h |
| 4 | Benchmark inferencia (RTF/latencia/concurrencia) | **1–2 h** | scripts listos |
| **Total** | | **~18–35 GPU-h** | con holgura para reintentos |

**Reglas operativas:** cada sesión larga deja checkpoint en Drive antes de cortar; si Colab se agota, se pasa a Kaggle sin replantear nada; Colab Pro+ ($52/mes) solo si free + Kaggle se quedan cortos. Las horas **medidas** se registran en `GPU_HOURS_LOG.md` y recalibran esta tabla en la primera revisión.

---

## 5. Optimización del notebook de entrenamiento (sin falsas garantías)

- Drive montado + checkpoints numerados + manifiesto de config/commit/seed + script de resume probado de verdad.
- `torch.utils.data` con workers/prefetch/pin_memory medidos; cache local de features para iterar, y pre-cómputo offline para corrida final si online es cuello de botella.
- fp16 en T4; no asumir bf16 rápido en Turing. Gradient checkpointing solo si el código CosyVoice lo admite sin romper streaming/cache.
- Dynamic batch por frames: bajar `max_frames_in_batch` antes que bajar arbitrariamente épocas; registrar `torch.cuda.max_memory_allocated()`.
- AdamW 8-bit como opción a comparar, no requisito; clipping y `accum_grad` coherentes con el YAML.
- Logging local/WandB offline: loss, LR, grad norm, frames/s, VRAM; eval pesada solo en checkpoints.
- **Congelar entorno en el manifiesto:** `pip freeze` (y versiones de `ttsfrd`/`matcha`/`onnxruntime` si aplica) guardado junto al checkpoint y al commit del código. Las deps de CosyVoice son notorias — sin freeze, un resume en Kaggle no reproduce el run de Colab.
- `empty_cache` solo si hay fragmentación demostrada; no `torch.compile` en el primer spike; seed fija pero sin prometer determinismo total CUDA.
- Colab/Kaggle para experimentos, **no producción**; ngrok solo demo temporal.

---

## 6. Legal, ética y privacidad

1. **CosyVoice:** código Apache 2.0 confirmado. **Pesos: `apache-2.0` declarado en la model card** (verificado 01-dic-2026 en la API de HF y el README crudo; antes se creía no declarada). Redistribución de modelo fusionado, LoRA y servicio comercial **permitida** con atribución + NOTICE. Evidencia y residuales en `LICENSE_ANALYSIS.md` §1; snapshot de la declaración registrado con fecha.
1b. **Dataset sintético (actualizado 01-dic):** con los pesos bajo Apache-2.0, el sintético generado con el base CV3 **hereda la cadena Apache-2.0** — sin la restricción conservadora que aplicaba cuando la licencia era desconocida. Se mantienen atribución/NOTICE. La anti-fuga (teacher excluye dev y eval) sigue siendo independiente de la licencia.
1c. **Patriae operacionalizado (verificado 01-dic):** sus artefactos públicos son todos **CC-BY-NC-SA-4.0**; el TTS es gated y el audio (`cuban-voices-dataset`) no es público. Plantilla actualizada en `PLANTILLA_PATRIAE.md` (pregunta por pesos, corpus y uso de su texto como prompts) + issue en GitHub + **plazo de 5 días hábiles**; sin respuesta → fuera del MVP y el teacher pasa a la opción 1 o 3 (§4, Fase 3).
2. **F5-TTS:** código MIT, pesos base CC-BY-NC. Por tanto, “entrenar un teacher propio desde F5TTS_Base” **no** es una ruta comercial limpia automáticamente.
3. **Patriae (corregido 01-dic):** el modelo TTS declara **CC-BY-NC-SA-4.0** (gated) y el dataset de audio no es público; la referencia a MIT no aplica al modelo. Pedir aclaración escrita a autores; documentar respuesta. El sintético generado con su modelo NC-SA **sí arrastra la cadena NC-SA** (a diferencia del base CV3, Apache-2.0): no mezclar ambos casos.
4. **Dataset santiaguero:** privado y con consentimiento; verificar que el consentimiento cubre fine-tuning, síntesis derivada, inferencia en terceros y distribución de LoRA. No subir audio real a APIs externas.
5. **Distribución:** preferir LoRA + instrucciones de fusión, separando licencias por componente. Un merge para serving interno no implica permiso de redistribuir el merged.
6. **Provenance:** AudioSeal (MIT, incluidos pesos) y C2PA en fase de producto; medir impacto en calidad y robustez. Revocación = impedir generación futura y borrar embeddings/modelos bajo control; no se puede retirar audio ya descargado.

---

## 7. Plan B (si no hay mejora o la licencia bloquea)

1. **No entrenar:** mejorar baseline con selección/ranking de referencias reales, normalización textual e instruct prompts — **condicional al mini-spike de `instruct2` en español (§3.1)**: si la instrucción de acento no funciona en español, esta palanca se reduce a selección de referencias + normalización; puede ser suficiente para el primer producto.
2. **Cambiar adaptación:** rank/target_modules distintos; LoRA sobre flow solo tras spike y con GPU adecuada.
3. **Full fine-tune del LLM** en una GPU 24 GB alquilada por horas, manteniendo flow/vocoder congelados; comparar costo/beneficio con LoRA.
4. **Cambiar de teacher/base** por uno con licencia permisiva verificada, antes de invertir en más sintético.
5. **Parar el fine-tuning:** si dev no mejora tras dos correcciones fundamentadas, documentar resultado negativo y no escalar a las ocho verticales.

---

## 8. Artefactos y próximas acciones

| Prioridad | Artefacto | Estado |
|---|---|---|
| P0 | `EVAL_PROTOCOL.md` | **Hecho** (v1, pre-registrado; rev. 4 corrige recuentos) |
| P0 | `BASELINE_ZEROSHOT.md` + audios/config | Pendiente (lo produce `kit/notebooks/02_baseline_fase0.ipynb`) |
| P0 | `DATA_QC_REPORT.md`, manifiestos limpios | **Hecho**; `refs_train.csv` pendiente (lo genera S1/eval) |
| P0 | `LICENSE_ANALYSIS.md` | **Hecho** (CV3 apache-2.0; Patriae CC-BY-NC-SA) |
| P0 | `kit/build_dataset.py` (manifiestos → formato CV3 → parquet) | **Hecho**, pendiente de ejecución real |
| P0 | `kit/train_lora.py` + `kit/conf/cosyvoice3_lora.yaml` | **Hecho**, pendiente de S1 en GPU |
| P0 | `kit/eval_protocol.py` | **Hecho**, pendiente de ejecución real |
| P1 | `kit/notebooks/01_entrenamiento_lora.ipynb`, `02_baseline_fase0.ipynb` | **Hechos**; sustituyen a los `notebooks/00/01/02` previstos |
| P1 | `INFERENCE_BENCHMARK.md` | Tras fase 4 |
| P2 | `MODEL_CARD_LORA.md` + licencias/limitaciones | Solo si hay modelo que supere baseline |

**Orden inmediato:** ejecutar S1 en GPU (10 pasos + escucha) → baseline Fase 0 con `02_baseline_fase0.ipynb` → decisión go/no-go sobre **dev** → real-only completo → sintético condicionado → benchmark → primer flujo web.

---

## 9. Fuentes primarias consultadas

- CosyVoice README: https://github.com/FunAudioLLM/CosyVoice
- Modelo CV3: https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512
- Training CV3: https://github.com/FunAudioLLM/CosyVoice/blob/main/examples/libritts/cosyvoice3/run.sh
- Config real CV3: https://github.com/FunAudioLLM/CosyVoice/blob/main/examples/libritts/cosyvoice3/conf/cosyvoice3.yaml
- vLLM oficial: https://github.com/FunAudioLLM/CosyVoice/blob/main/vllm_example.py
- Triton CV3: https://github.com/FunAudioLLM/CosyVoice/blob/main/runtime/triton_trtllm/README.Cosyvoice3.md
- async_cosyvoice (CV2): https://github.com/qi-hua/async_cosyvoice
- FlashCosyVoice (CV2): https://github.com/xingchensong/FlashCosyVoice
- F5-TTS licencias: https://github.com/SWivid/F5-TTS
- Patriae: https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model
- AudioSeal: https://github.com/facebookresearch/audioseal
- SynthID (alcance por modalidad): https://deepmind.google/models/synthid

> **v2.0 cambia la pregunta:** no “cómo entrenar 6k steps y desplegar ocho verticales”, sino **“¿qué evidencia mínima demuestra que entrenar mejora el base y merece más inversión?”**
