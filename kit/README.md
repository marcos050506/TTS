# kit/ — entrenamiento LoRA de CosyVoice 3 con el corpus real (Fase 2)

Este directorio convierte el corpus santiaguero en un entrenamiento reproducible
de **LoRA sobre el LLM de Fun-CosyVoice3-0.5B** y deja un `llm.pt` fusionado que
se sirve con el repo oficial *sin* `peft`.

Todo lo que hay aquí se ejecuta en **Colab / Kaggle** (GPU). En este repo no hay
GPU ni se entrena: aquí se prepara el kit y se audita el código oficial.

## Contenido

| Archivo / Carpeta | Qué hace |
|---|---|
| `build_dataset.py` | Convierte `data/manifests/{train,dev,eval}.csv` + `data/raw/DTset_organizado/` → audio 24 kHz mono PCM16 → features (campplus + speech_tokenizer_v3) → parquet + `data.list` + `refs.csv`. Flags: `--reuse-audio` (idempotente), `--min-frames 25` (0,25 s), política `strip_angle` (quita `<>`). 17 tests stdlib. |
| `conf/cosyvoice3_lora.yaml` | Config derivada del repo oficial: `min_length: 25`, `max_frames: 1200`, `accum_grad: 4`, `max_epoch: 30`, `lr: 1e-5`. Cambios marcados `[VozLatam]`. |
| `train_lora.py` | Fork de `cosyvoice/bin/train.py` con **solo LoRA**: inyecta `peft` sobre `model.llm.model.model` (**Qwen2Model**, no `Qwen2ForCausalLM`). Congela el resto. Checkpoints por epoch **solo pesos LoRA** (~MB). Export `merge_and_unload()` → `llm.pt` fusionado con nombres originales (cargable `strict=True` sin `peft`). `--resume_lora` real (restaura optimizador/scheduler/epoch). Selección checkpoint por epoch (no mtime). GradScaler API nueva. |
| `eval_protocol.py` | Eval pre-registrada (`EVAL_PROTOCOL.md` rev.4): `prepare` (154 dev / 139 eval targets, dedupe audio), `synthesize`, `score` (SIM ECAPA/CAMPPlus, WER Whisper, DNSMOS, UTMOS=null), `floor` (WER real), `compare` (bootstrap + sign-flip exacto 1/2⁶ → GO/NO-GO/INCONCLUSO). `--selftest` llama al `compare` real. |
| `make_serve_dir.py` | Crea dir de serving para un `llm.pt` concreto: enlaza el resto de pesos (flow/hift/campplus/tokenizer) sin copiar ~3 GB. Rehace symlinks rotos. |
| `test_build_dataset.py` | 17 tests stdlib (sin torch): `make_utt_id`, `clean_text`, `dedupe_rows`, `read_manifest`, `write_refs`, `write_kaldi`. |
| `requirements-kit.txt` | Deps extra: `peft>=0.13.0` (exacta a definir tras S1), `faster-whisper`, `speechbrain`, `speechmos`, `tensorboard`, etc. |
| `notebooks/01_entrenamiento_lora.ipynb` | **Pipeline completo en Colab/Kaggle**: setup → clona CosyVoice (074ca6d) + Matcha-TTS → descarga pesos `Fun-CosyVoice3-0.5B-2512` → `build_dataset --precompute` → **S1** (10 pasos, 40 batches × accum 4) → valida loss, % params entrenables, export fusionado → escucha 3 textos (tildes/ñ/dígitos/montos) + inspección TN → entrenamiento 30 epochs → persistencia compatible Kaggle (`WORK/runs`) y Drive → celda de reanudación (`--resume_lora`). |
| `notebooks/02_baseline_fase0.ipynb` | Baseline zero-shot CV3 (54 refs) + WER floor + MDE + compare vs LoRA. Llena `BASELINE_ZEROSHOT.md`. |



## Orden de ejecución

1. `01_entrenamiento_lora.ipynb`: setup, descarga del modelo, datos, **S1**.
   S1 responde a las preguntas abiertas del plan antes de gastar GPU:
   - ¿pasan los clips cortos por el filtro? (con `min_length: 25`, solo caen
     los < 0.25 s)
   - ¿la inyección LoRA encuentra los módulos y entrena? (loss finito, % de
     parámetros entrenables ≈ 1–2 %)
   - ¿la normalización de texto maneja dígitos y montos en español?
   - ¿el `llm.pt` fusionado se sirve con `CosyVoice3` y suena?
2. Entrenamiento completo (30 epochs, ~1 GPU T4) y export.
3. `02_baseline_fase0.ipynb` primero con el modelo **base** (baseline
   pre-registrado) y después con el fusionado (mismo plan de eval, mismos
   perfiles cacheados).
4. Decisión con `eval_protocol.py compare` **solo sobre dev**. Los speakers de
   eval no se tocan hasta el gate final.

## Evidencia de las decisiones (código oficial, HEAD `074ca6d`)

- **El `train.py` oficial no tiene LoRA**: solo `--model {llm,flow,hifigan}` y
  Adam sobre el modelo completo (`cosyvoice/bin/train.py:181-190`,
  `cosyvoice/utils/train_utils.py:111-118`). Por eso existe `train_lora.py`.
- **El filtro cuenta frames de 10 ms**: `num_frames = samples / sr * 100`
  (`cosyvoice/dataset/processor.py:88`) con `min_length: 100` en el yaml
  oficial ⇒ descarta todo clip < 1 s. Con nuestro corpus (mediana 1,34 s) eso
  serían **397 de 1.194 clips de train**; con `min_length: 25` solo caen los
  27 clips < 0.25 s.
- **`instruct` es obligatorio en CosyVoice 3**: `CosyVoice3LM.forward` hace
  `batch['instruct_token']` sin comprobar (`cosyvoice/llm/llm.py:388`). El
  parquet debe traer la columna `instruct`; se usa el mismo prefijo que el
  `run.sh` oficial: `You are a helpful assistant.<|endofprompt|>`.
- **El prefijo `<|endofprompt|>` también es obligatorio al inferir**: el LLM
  hace `assert 151646 in prompt_text` (`cosyvoice/llm/llm.py:587`). Convención
  oficial: `prompt_text = "You are a helpful assistant.<|endofprompt|>" +
  transcripción del clip de referencia`
  (`runtime/triton_trtllm/model_repo_cosyvoice3/cosyvoice3/1/model.py:260`).
  `text_normalize` no toca la cadena porque detecta `<|...|>` y desactiva el
  frontend (`cosyvoice/cli/frontend.py`, `text_normalize`).
- **El checkpoint base se carga antes de inyectar LoRA**: `peft` renombra las
  matrices (`q_proj.base_layer.weight`), así que cargar después perdería los
  pesos preentrenados en silencio. `train_lora.py` carga `llm.pt` primero y
  luego envuelve **`model.llm.model.model`** (`Qwen2Model`), no el
  `Qwen2ForCausalLM`: `CosyVoice3LM` hereda de `Qwen2LM` y su `forward` accede a
  `self.llm.model.model.embed_tokens` (`llm.py:366` y `:390`); envolver el
  ForCausalLM desplaza esa cadena un nivel y falla con `AttributeError`.
- **`save_model` oficial escribe ~2 GB por epoch** (`model.module.state_dict()`,
  `cosyvoice/utils/train_utils.py:195-202`). `train_lora.py` sustituye la
  función dentro de `cosyvoice.utils.executor` y guarda solo claves `lora_*`.
- **`online_feature` se decide al importar** `cosyvoice/utils/onnx.py` a partir
  de `os.environ['onnx_path']`; `train.py` lo define antes de cargar el yaml
  (por eso funciona). `train_lora.py` respeta ese orden.
- **Matcha-TTS es un submódulo vacío** en un clone normal: hace falta
  `git submodule update --init --recursive` y `pip install -e
  third_party/Matcha-TTS --no-deps`, si no `import matcha...` falla.
- **Un clip del corpus es AIFF-C con extensión `.wav`** (`73/Deje_18.wav`,
  cabecera `FORM/AIFF`) y su duración venía vacía en `metadata.csv`.
  `build_dataset.py` normaliza todo a PCM16 24 kHz, así que el formato de origen
  deja de importar (y el filtro mide exacto).

## Hardware y dtype

- `--dtype fp32`: por defecto. Cabe en T4 16 GB con
  `max_frames_in_batch: 1200`.
- `--dtype fp16`: T4/P100, activa `GradScaler` + autocast fp16.
- `--dtype bf16`: solo Ampere+ (A100/L4/40xx). **En T4 no usar bf16.**
- Si hay OOM: `--max_frames 800` (no hace falta editar el yaml).

## Lo que este kit NO hace (a propósito)

- No entrena `flow` ni `hift`: el MVP es dialecto/entonación sobre el LLM, y
  los pesos de flow/hift se reutilizan tal cual.
- No usa datos sintéticos (Fase 3, maestro-alumno, en pausa).
- No mide el gate final: los speakers de eval (`berta, cecilia, concepcion,
  idalberto, marlen, sergio`) solo se sintetizan en el gate, con el protocolo
  ya pre-registrado en `EVAL_PROTOCOL.md`.
- No sube nada a APIs externas.

## Estado de verificación

| Afirmación | Estado |
|---|---|
| Inyección LoRA sobre `model.llm.model.model` (`Qwen2Model`), cadena `embed_tokens` y `merge_and_unload` | **NO VERIFICADO en ejecución** (S1 lo valida; auditado por lectura del código: envolver el `Qwen2ForCausalLM` rompería `llm.py:366/390`) |
| `make_utt_id`/`clean_text`/`dedupe_rows`/`read_manifest`/`write_refs`/`write_kaldi` | **Verificado**: `python kit/test_build_dataset.py` → 17 tests OK (stdlib, sin GPU) |
| Filtro oficial 1 s / 6000 frames; el kit lo baja a 25 (0,25 s) | Verificado en código y yaml |
| 397 clips < 1 s, 27 clips < 0.25 s en train | Verificado sobre `manifests/train.csv` tras corregir la duración del clip AIFF |
| `instruct` obligatorio y prefijo `<|endofprompt|>` | Verificado en código |
| Necesidad del submódulo Matcha-TTS | Verificado (`.gitmodules`, submodule vacío en el clone) |
| `eval_protocol.py prepare` reproduce el split congelado | **Verificado**: dev 154 targets / 7 refs / 1 duplicado; eval 139 / 6 / 0; los 293 audios de target y 13 de referencia existen |
| Regla GO/NO-GO/INCONCLUSO en `cmd_compare` | **Verificado**: `--selftest` ejecuta `cmd_compare` real y pasa los tres escenarios (GO, NO-GO, INCONCLUSO); p de sign-flip exacto = 1/2^n (EVAL_PROTOCOL §4.2) |
| SIM ECAPA / DNSMOS / UTMOS en ejecución | **NO VERIFICADO** aquí (speechbrain/speechmos no instalados); API revisada contra docs (`dnsmos.run(x, sr=16000)`, `SpeakerRecognition.from_hparams` + `encode_batch`). UTMOS queda null: `speechmos` no lo incluye |
| Tiempos de entrenamiento en T4 | **NO VERIFICADO** (depende de la GPU asignada) |
| `pip freeze` reproducible en Colab | **NO VERIFICADO** hasta la primera ejecución (el notebook lo guarda) |
