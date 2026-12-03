# Auditoría del kit de entrenamiento/evaluación — VozLatam

> **Fecha:** 02-dic-2026
> **Alcance:** `kit/` (build_dataset, train_lora, eval_protocol, make_serve_dir,
> test_build_dataset, conf, README, requirements-kit), `kit/notebooks/`,
> documentos raíz (PLAN_MAESTRO, EVAL_PROTOCOL, DATA_QC_REPORT, LICENSE_ANALYSIS,
> PLANTILLA_PATRIAE, BASELINE_ZEROSHOT) y `manifests/`.
> **Método:** lectura completa de cada archivo + verificación ejecutable de los
> datos (conteos, speakers, duraciones, encoding, diff git contra `HEAD`).
> **Estado:** **solo auditoría. No se ha corregido nada.** Este documento es el
> único artefacto creado.
> **Convención de severidad:** Bloqueante · Alto · Medio · Bajo · Cosmético.

---

## 0. Resumen ejecutivo

El hallazgo dominante es único y contamina todo lo demás:

> **`kit/eval_protocol.py` tiene una modificación SIN COMMITEAR en el árbol de
> trabajo que es una regresión completa respecto a `HEAD`** (`git diff --stat`:
> 244 inserciones / 250 borrados). El `HEAD` committed es el correcto; el archivo
> en disco es una versión rota. Casi todos los bloqueantes de este informe son,
> literalmente, ese revert.

Consecuencias verificadas de ese estado:

- `compare` **siempre lanza `NameError`** (`split` no definido) → la comparación
  GO/NO-GO nunca puede producir resultado.
- `--floor` (WER floor sobre audio real) fue **borrado** pero sigue anunciado en
  el CLI y usado por el notebook 02 → Fase 0 produce ruido.
- La evaluación de hablante ECAPA está **completamente rota** (clase inexistente,
  variables indefinidas, y comparación del embedding de referencia consigo mismo).
- `compare` **dejó de usar ECAPA**: la regla pre-registrada (SIM **dual**) ya no
  se implementa.
- Hashes/versión de síntesis se calculan **dentro del bucle** con guardas
  frágiles → reproducibilidad rota.

Todo lo demás (build_dataset, train_lora, manifests, docs) tiene problemas reales
pero de menor calibre: inconsistencias numéricas entre documentos, rutas de datos
faltantes, manejo de errores incompleto y dependencias de API mal usadas.

### Tabla de bloqueantes y altos

| ID | Sev | Archivo | Problema |
|---|---|---|---|
| E-01 | **Bloqueante** | `eval_protocol.py:924` | `cmd_compare` usa `split` sin definir → `NameError`, `compare` no corre nunca |
| E-02 | **Bloqueante** | `eval_protocol.py:399,1182` | `--floor` aceptado pero su implementación fue eliminada |
| E-03 | **Bloqueante** | `eval_protocol.py:802-931` | `compare` abandonó la SIM dual (ECAPA); viola `EVAL_PROTOCOL.md §3-4` |
| E-04 | **Bloqueante** | `eval_protocol.py:526-545` | ECAPA con `ECAPAModel` inexistente y `torch_imported`/`torch_transformed` indefinidos |
| E-05 | **Bloqueante** | `eval_protocol.py:594-616` | SIM ECAPA compara la referencia consigo misma; el embedding sintético no se usa |
| E-06 | Alto | `eval_protocol.py:552` | Carga Whisper aunque `--skip wer` (OOM/VRAM innecesaria) |
| E-07 | Alto | `eval_protocol.py:326-330,350-378` | Hashes/versión dentro del bucle; `UnboundLocalError` en fallo temprano |
| E-08 | Alto | `eval_protocol.py:857-861` | Bootstrap con `k=n_speakers` sobre lista posiblemente menor / vacía → varianza inflada o `StatisticsError` |
| E-09 | Alto | `eval_protocol.py:895-899` | Rama `nn≠6` usa `np_` no definido → `NameError` |
| E-10 | Alto | `eval_protocol.py:228-233` | `COSYVOICE_REPO` con ruta absoluta hardcodeada de una máquina; `sys.path.insert` sin `isdir` |
| E-11 | Alto | `eval_protocol.py:647,659` | `speechmos.dnsmos`/`speechmos.utmos` no son la API → DNSMOS/UTMOS siempre `null` |
| E-12 | Alto | `eval_protocol.py:949-1149` | `--selftest` ya no invoca el `cmd_compare` real (README §111 queda falso) |
| D-01 | Alto | `build_dataset.py:365,372,376` | Un audio faltante o un feature ausente aborta la construcción **completa** del parquet |
| D-02 | Alto | `build_dataset.py:282-286` | Clips > 30 s producen `speech_token` vacío (tokens = []) silenciosamente |
| DOC-01 | Alto | DATA_QC_REPORT / PLAN | Duraciones stale: train 32,82 vs 32,87; dev 4,18 vs 4,17; "1.501 clips" vs 1.500 únicos |
| DOC-02 | Alto | `infiltrados.json` | Archivo referenciado por DATA_QC §4 **no existe** (y `*.json` está en `.gitignore`) |

---

## 1. `kit/eval_protocol.py` — **el problema central**

El archivo en disco ≠ `HEAD`. Estado del repo:

```
$ git diff --stat -- kit/eval_protocol.py
 kit/eval_protocol.py | 494 +++++++++++++++++++++----------------
 1 file changed, 244 insertions(+), 250 deletions(-)
```

**El `HEAD` es correcto para todos los hunks; el árbol de trabajo es la
regresión.** Recomendación de dirección (no aplicada): `git checkout HEAD --
kit/eval_protocol.py` restaura prácticamente todos los bloqueantes de esta
sección. A continuación el detalle verificado leyendo ambos (disco y
`git show HEAD:...`).

### E-01 · Bloqueante — `compare` referencia `split` inexistente

`cmd_compare` termina construyendo `output = { "split": split, ... }` pero
`split` no se define en ningún punto de `cmd_compare`.

```
lee la línea 924:            "split": split,
```
`HEAD` sí definía, al inicio de `cmd_compare`:
```
git show HEAD:kit/eval_protocol.py →  split = baseline.get("split") or system.get("split") or "unknown"
```
**Impacto:** `python eval_protocol.py compare ...` **siempre** termina en
`NameError: name 'split' is not defined`. El gate pre-registrado no se puede
ejecutar. Es el bug más directo y verificable del repo.

### E-02 · Bloqueante — `--floor` eliminado pero aún expuesto y usado

- El CLI sigue aceptando la bandera (línea 1182: `sc.add_argument("--floor", action="store_true")`).
- Se lee `do_floor = args.floor` (línea 399) y **nunca se usa**.
- El bloque `if do_floor:` que transcribía los clips reales y escribía
  `floor.json` **desapareció** (en `HEAD` ocupaba ~54 líneas).
- El docstring de cabecera (línea 8) sigue anunciando `[--floor]`.
- El notebook `02_baseline_fase0.ipynb` §5 llama `score ... --floor --synth-dir floor_eval`
  sobre un directorio **sin wavs sintetizados**.

**Impacto:** Fase 0 no produce el WER floor (diagnóstico co-primario según
`EVAL_PROTOCOL.md §3`). Peor: al ignorarse `--floor`, el notebook puntúa un
directorio vacío y deja todo en `null` sin avisar. La coherencia del gate con la
cota del ASR se pierde.

### E-03 · Bloqueante — `compare` dejó de usar la SIM dual (ECAPA)

`HEAD` calculaba `delta_ecapa`, su IC bootstrap (`ec_ci`), su p de sign-flip
(`ec_p`), y combinaba ambos estados SIM:
```
HEAD: sim_statuses = [st for st in (cp_status, ec_status) if st != "unavailable"]
```
El árbol de trabajo solo usa CAMPPlus (`cp_deltas`, `cp_ci`, `cp_signs`) y jamás
extrae deltas de ECAPA (líneas 819-931). `extract_metrics` sí lee
`avg_sim_ecapa`, pero nunca se procesa.

**Impacto:** `EVAL_PROTOCOL.md §3` y `§4.3` exigen SIM **dual** ("ambas métricas
… o la mayoría consistente") precisamente para que el sistema no optimice su
propio espacio de embeddings (CAMPPlus es interno del repo). El árbol de trabajo
degrada el gate a una única métrica interna → sesgo y regla pre-registrada
incumplida.

### E-04 · Bloqueante — Bloque ECAPA con clase inexistente y variables indefinidas

```
526:  ecapa_session = sb.pretrained.interfaces.ECAPAModel.from_hparams(
527:      source="speechbrain/spkrec-ecapa-voxceleb",
528:      savedir=None,
529:  )
...
534:  audio_tensor, sr = torch_imported.load(audio)
536:  resampler = torch_transformed.Resample(orig_freq=sr, new_freq=16000)
```

- `sb.pretrained.interfaces.ECAPAModel` **no existe** en SpeechBrain (la interfaz
  de inferencia de hablante es `SpeakerRecognition` / `EncoderClassifier`; la
  clase interna `ECAPAModel` vive en `speechbrain.lobes.models`, no bajo
  `pretrained.interfaces`). El `except` (línea 543) **solo captura `ImportError`**,
  así que un `AttributeError` aquí **aborta** `score`.
- `torch_imported` y `torch_transformed` **no están definidos** en ese punto
  (`torch_imported` solo se importa más abajo, línea 553). El `except Exception`
  (línea 541) los traga → quedan **cero** embeddings de referencia → SIM ECAPA
  siempre `null`.

`HEAD` usaba `SpeakerRecognition.from_hparams(..., savedir=<cache>)` y `savedir`
para cachear el modelo; el árbol de trabajo además usa `savedir=None` → descarga
el modelo cada run (falla offline).

### E-05 · Bloqueante — La SIM ECAPA compara la referencia consigo misma

```
601:  ref_emb = ecapa_embeddings[spk]
603:  ref_tensor = torch_imported.tensor(ref_emb, dtype=torch_imported.float32)
604:  synth_tensor = torch_imported.tensor(ecapa_embeddings[spk] if spk in ecapa_embeddings else [0.0]*512, ...
605:  # Actually use the cached ref embedding
606:  ref_emb_cached = ecapa_embeddings[spk]
607:  sim = float(torch.dot(synth_tensor, ref_emb_cached) / (...))
```

`synth_tensor` se construye a partir del embedding **de la referencia**
(`ecapa_embeddings[spk]`), no del audio sintetizado. El tensor del audio
sintetizado (`synth_wav_tensor`, línea 597) **se calcula y no se usa**. Aunque el
bloque llegara a ejecutarse, la similitud sería 1.0 para toda utterance. Los
comentarios del propio código (`# Actually use the cached ref embedding`) delatan
que es un stub a medio escribir.

### E-06 · Alto — Whisper se carga aunque se pida `--skip wer`

```
552:  if FWHISPER_AVAILABLE:
553:      import torch as torch_imported
558:      whisper_model = WhisperModel(asr_model_name, device=device_torch, compute_type="float32")
```
`HEAD` lo condicionaba con `if "wer" not in skip_flags and FWHISPER_AVAILABLE:`.
Con `--skip wer` igual se cargan ~1.5 GB de modelo → VRAM y tiempo desperdiciados,
riesgo de OOM si el objetivo era liberar memoria.

### E-07 · Alto — Hashes y versión dentro del bucle con guardas `dir()`

```
326:  llm_pt_path = os.path.join(model_dir, "llm.pt")
327:  llm_hash = sha256_file(...)
329:  plan_hash = sha256_str(json.dumps(plan, ...))
330:  torch_version = torch.__version__
```
Están **dentro** del `try` por utterance. Consecuencias:
- En la rama `except StopIteration` (líneas 344-353) se referencian `plan_hash`,
  `llm_hash`, `torch_version`. Si **la primera** utterance lanza `StopIteration`
  (línea 305, antes de las líneas 326-330), esas variables no están ligadas →
  `UnboundLocalError`. Si una previa sí las ligó, arrastra valores de la iteración
  anterior.
- El metadato final usa guardas frágiles:
  ```
  376:  "plan_sha256": plan_hash if "plan_hash" in dir() else sha256_str(...),
  377:  "llm_checksum": llm_hash if "llm_hash" in dir() else None,
  378:  "torch_version": torch_version if "torch_version" in dir() else None,
  ```
  Si el bucle nunca llega a esas líneas, `llm_checksum` y `torch_version` quedan
  `null`.

`HEAD` calculaba las tres **antes** del bucle. `BASELINE_ZEROSHOT.md §2` y el
notebook 02 §3 exigen registrar estos hashes "porque hacen la medición
reproducible": el árbol de trabajo la rompe.

### E-08 · Alto — Bootstrap mal dimensionado

```
850:  n_speakers = len(all_speakers)
852:  cp_deltas = [delta_campplus[s] for s in all_speakers if delta_campplus[s] is not None]
860:  cp_bootstrap.append(statistics.mean(random_mod.choices(cp_deltas, k=n_speakers)))
861:  wer_bootstrap.append(statistics.mean(random_mod.choices(wer_deltas, k=n_speakers)))
```
- El bucle corre **sin** comprobar `has_cp`/`has_wer`. Si `cp_deltas` o
  `wer_deltas` quedan vacíos (todos `None`), `statistics.mean([])` lanza
  `StatisticsError` → `compare` aborta.
- Si una lista tiene menos de `n_speakers` elementos, `random.choices(..., k=n_speakers)`
  remuestrea con reemplazo **desde una población menor** → varianza artificialmente
  inflada. `HEAD` usaba `k=len(vals)`.

### E-09 · Alto — Rama `sign-flip` con `nn≠6` usa `np_` indefinido

```
884:  if nn == 6:
885:      np_ = sum(1 for s in nz if s > 0)
...
895:  else:
898:      total = sum(math.comb(nn, k) for k in range(np_ if nn > 0 else 0, nn + 1))
```
`np_` solo se define dentro del `if nn == 6`. Si algún speaker tiene delta `None`
(o el número de speakers no es 6), la rama `else` lanza `NameError`. Además, la
fórmula de p de dos colas con `np_` (número de positivos) como cota inferior no es
la del test exacto de signos.

### E-10 · Alto — Ruta de repo CosyVoice hardcodeada de una máquina

```
228:  cosyvoice_repo = os.environ.get(
229:      "COSYVOICE_REPO",
230:      "C:\\Users\\Dioni's Laptop\\AppData\\Local\\Temp\\opencode\\CosyVoice",
231:  )
232:  if cosyvoice_repo not in sys.path:
233:      sys.path.insert(0, cosyvoice_repo)
```
Hay una ruta absoluta de la máquina del desarrollador como valor por defecto.
`HEAD` solo usaba la variable de entorno y validaba `os.path.isdir(...)` antes de
insertar en `sys.path`. Rompe portabilidad (el notebook define el repo en
`work/CosyVoice` y no exporta `COSYVOICE_REPO`).

### E-11 · Alto — API de `speechmos` mal usada (DNSMOS/UTMOS siempre `null`)

```
647:  dnmos_val = speechmos.dnsmos(synth_wav, sample_rate=16000)  # simplified
659:  utmos_val = speechmos.utmos(synth_wav, sample_rate=16000)   # simplified
```
La API real es `from speechmos import dnsmos; dnsmos.run(x, sr=...)`. `speechmos.dnsmos`
es un submódulo (no llamable) → `TypeError`; `speechmos.utmos` no existe →
`AttributeError`. Ambos los traga el `except Exception` (649/661) → las métricas
quedan `null`. El propio `kit/README.md` (§112) declara la API correcta
(`dnsmos.run(x, sr=16000)`), es decir, el árbol de trabajo se desvió de lo que el
propio repo documenta como verificado. `DNSMOS` es **métrica primaria de
naturalidad** según `EVAL_PROTOCOL.md §3`.

### E-12 · Alto — `--selftest` ya no prueba el `cmd_compare` real

`HEAD` ejecutaba `cmd_compare` con tres escenarios (GO / NO-GO / INCONCLUSO) y
verificaba las decisiones. El árbol de trabajo **reimplementa** inline el
bootstrap y el sign-flip (líneas 1077-1148), con marcadores placeholder
(`we_ex = False # placeholder`, línea 1100) y asignaciones muertas
(`bs_e = bs = {...}`, líneas 1061-1062). Por eso el `--selftest` **no detecta
E-01** (el `NameError` de `compare`).

`kit/README.md` §111 afirma: *"Regla GO/NO-GO/INCONCLUSO en `cmd_compare` |
**Verificado**: `--selftest` ejecuta `cmd_compare` real y pasa los tres
escenarios"* → **afirmación falsa** en el estado actual.

### E-13 · Medio — `configs`/versiones y otros restos

- `versions` (línea 705) usa `WhisperModel._model_type` como "versión de
  faster-whisper" (no lo es) y `"available"` como versión de speechbrain/speechmos
  (línea 707-708). Las detecciones por `"torch" in dir()` / `"onnxruntime" in dir()`
  (línea 701/706) son frágiles → las versiones pueden quedar `null` o `"available"`.
  `HEAD` importaba cada módulo y leía `__version__`.
- `cmd_prepare` cambió la semántica de `n_duplicates_removed`: ahora solo cuenta
  los duplicados **no** conservados (líneas 115-118); `HEAD` contaba todos.
- `cmd_prepare` (línea 87) hace `f.readline()` asumiendo cabecera incondicionalmente;
  un manifiesto sin cabecera pierde la primera fila.
- `compute_wer` (línea 493) usa `edit_distance / max(m, 1)`; lo estándar es
  `edit_distance / m`. La rama es inalcanzable con `m > 0` (ya hay guardas), pero
  refleja una definición no estándar.
- Docstring de cabecera (línea 12) es circular: *"See the file header for full
  documentation"* (es el propio header).
- `--floor`/`do_floor` quedan como código muerto (ver E-02).

---

## 2. `kit/train_lora.py`

Verificado: la inyección LoRA sobre `model.llm.model.model` (línea 224) **es
correcta** (ver §5, falsa alarma). Conserva la carga del checkpoint base antes de
inyectar (195-206), reemplaza `save_model` por adaptadores (246-256) y exporta con
`merge_and_unload()` (325-331). Problemas y riesgos:

- **T-01 · Medio (latente) — export sin guarda de rango.** El guardado del
  adaptador está protegido por rango (línea 248), pero el export fusionado
  `torch.save(sd, out)` (línea 331) y `merge_and_unload()` (326) se ejecutan en
  **todos** los procesos. Con `--nproc_per_node>1` hay escritura concurrente del
  mismo fichero. En el MVP (1 GPU) no se manifiesta.
- **T-02 · Medio — `--resume_lora` con `strict=False` sobre el modelo completo**
  (líneas 237-240). Los nombres `lora_*` pueden no coincidir según el punto del
  wrap → el resume puede ser un no-op silencioso. Tampoco se reanuda optimizador
  ni scheduler. `README`/PLAN §5 prometen "resume probado de verdad"; no lo está.
- **T-03 · Bajo — sobreescritura de `train_conf`.** `configs["train_conf"].update(vars(args))`
  (línea 169) inyecta todos los argumentos CLI (rutas, `model`, `lora_targets`
  como string, etc.) en la config que luego `check_modify_and_save_config`
  persiste → config guardada con ruido.
- **T-04 · Bajo — `dtype` se fija después de guardar la config.** Línea 191
  asigna `configs["train_conf"]["dtype"]` **después** de
  `check_modify_and_save_config` (línea 190) → el YAML guardado no refleja el
  `dtype` real del run.
- **T-05 · Bajo — override de `--max_frames`/`--min_frames` solo captura
  `AttributeError`** (líneas 178-184). Si la estructura de `partial.keywords` no
  es la esperada, el override se pierde sin aviso (un `TypeError`/`KeyError`
  pasaría).
- **T-06 · Medio (riesgo abierto) — firma de `save_adapter_only`.** Se parchea
  `executor_mod.save_model = save_adapter_only` (línea 256) asumiendo una firma
  `(m, model_name, info_dict)`. No verificable sin el repo CosyVoice; si la firma
  difiere, `TypeError` en cada epoch.

Riesgos NO VERIFICADOS (no son bugs probados, sí cosas que S1 debe ejercitar): que
`merge_and_unload()` produzca un `llm.pt` cargable por el repo oficial; que el
parcheo de `save_model` sea efectivo; que `task_type="CAUSAL_LM"` sobre un
`Qwen2Model` "pelado" no cause avisos/errores de PEFT.

---

## 3. `kit/conf/cosyvoice3_lora.yaml`

- **Y-01 · Medio (supuesto clave, no verificable aquí).** El comentario (líneas
  7-9) y `README §45-49` afirman que `filter.min_length` cuenta **frames de 10 ms**
  (`num_frames = samples / sr * 100`) y que `min_length: 25` = 0,25 s. Toda la
  premisa "pasan los clips cortos" depende de esa equivalencia. `README` cita
  `cosyvoice/dataset/processor.py:88`, pero **el repo CosyVoice no está en este
  workspace**, así que no se puede re-verificar aquí. **Coincidencia comprobada:**
  el corpus da exactamente `27` clips <0,25 s y `397` <1,0 s en train, lo que es
  consistente con la lectura del README; aun así, conviene re-confirmar la unidad
  (`min_length` sobre *frames* de 10 ms vs *tokens* a 25 Hz vs *mel-frames*) — si
  fuera 25 Hz, `min_length: 25` descartaría ~1 s.
- **Y-02 · Cosmético.** `READY` mezcla unidades: `EVAL_PROTOCOL`/`DATA_QC` hablan de
  "1 s / 6000 frames" mientras el yaml tiene `min_length: 25`. La fila de
  verificación del README ("Filtro de 1 s / 6000 frames") no coincide con el valor
  realmente activo (0,25 s).
- **Y-03 · Bajo.** `truncate.truncate_length: 24960` (línea 155) solo se usa en
  `data_pipeline_gan`, que el MVP no ejecuta; sin impacto, pero invita a confusión
  de unidades.
- **Y-04 · Bajo.** `accum_grad: 4` fijo con batching dinámico por frames
  (`max_frames_in_batch: 1200`) → el batch efectivo varía con la longitud de los
  clips; reproducibilidad y dinámica de optimización menos predecibles (ya
  señalado en PLAN §5).

El resto del yaml es coherente con lo documentado (24 kHz, `speech_token_size=6561`,
`use_spk_embedding: False`, `save_per_step: -1`).

---

## 4. `kit/build_dataset.py`

- **D-01 · Alto — Un solo fallo aborta el parquet completo.**
  ```
  365:  df["audio_data"] = [open(utt2wav[u], "rb").read() for u in chunk]
  372:  df["utt_embedding"] = [utt2emb[u] for u in chunk]
  376:  df["speech_token"] = [utt2tok[u] for u in chunk]
  ```
  Un `wav` ausente → `FileNotFoundError` y se pierde **todo** el progreso de
  parquet. Peor: si `--precompute` tuvo fallos parciales, las utterances fallidas
  siguen en `wav.scp` pero **no** en `utt2embedding.pt`/`utt2speech_token.pt`
  (`precompute_features` las salta, líneas 299-303) → `KeyError` al construir el
  parquet. No hay `try/except` por fila ni mensaje claro.
- **D-02 · Alto — Clips > 30 s quedan sin tokens silenciosamente.**
  ```
  283:  if audio.shape[1] / 16000.0 > 30.0:
  284:      tokens = []
  ```
  Se guarda `speech_token` vacío; solo se reporta en `empty_speech_token`
  (línea 312-316). El yaml tiene `filter.max_length: 6000` (600 s), así que el
  pipeline de entrenamiento **no** filtraría esos clips; con token vacío el
  entrenamiento puede romper o degradarse.
- **D-03 · Medio — `read_manifest` no maneja BOM.** `open(..., encoding="utf-8")`
  (línea 58) no elimina `\ufeff`. Hoy los manifiestos son UTF-8 **sin BOM**
  (verificado), así que no se dispara; pero un editor Windows que añada BOM mete
  el carácter en la primera ruta. Solución típica: `encoding="utf-8-sig"`.
- **D-04 · Medio — Dedupe empata conservando la primera.** `if len(r["text"]) > len(prev["text"])`
  (línea 121) usa `>` estricto: con textos de igual longitud se queda con el
  primero, en silencio. El comportamiento documentado ("conserva el más largo") no
  define el empate.
- **D-05 · Medio — Drops por fallo de audio no se avisan.** `normalize_audio`
  captura toda excepción (línea 161) y la lista `failures` queda en el reporte,
  pero en `main` las filas se filtran por `durations` (línea 446) **sin** imprimir
  cuántos clips se perdieron por normalización (solo por filtro/duplicado/vacío).
- **D-06 · Medio — `precompute_features` sin padding de mel.** Pasa
  `whisper.log_mel_spectrogram(...)` directo al ONNX (líneas 282-292) sin el
  padding a 30 s que usan los scripts oficiales; **no verificable aquí** si el
  tokenizador v3 lo tolera. Riesgo de features distintas a las del pipeline
  online.
- **D-07 · Bajo — `|` en el texto rompe el manifiesto.** `line.split("|")` +
  validación `len(parts) != 4` (líneas 66-68) rechaza cualquier texto con `|`. La
  documentación de cabecera lo asume pero no lo protege.
- **D-08 · Bajo — `write_kaldi` rechaza rutas con espacios** (líneas 172-175,
  intencional por Kaldi). En Windows muchos usuarios tienen espacios en la ruta →
  falla dura sin ofrecer alternativa.
- **D-09 · Bajo — `make_utt_id` solo quita extensiones de una lista fija**
  (línea 83: `.wav/.WAV/.flac/.mp3/.m4a`). Otras extensiones quedarían dentro del
  `utt`.
- **D-10 · Cosmético.** El docstring (línea 14) documenta el campo como
  `duration_seconds` pero los manifiestos usan `duracion`; y los manifiestos se
  llaman `.csv` pero son **pipe-delimited**. Nombre de fichero `refs.csv` también
  pipe-delimited (línea 221).
- **D-11 · Bajo — `report` sin hashes de entrada.** `dataset_report.json` no
  registra SHA-256 de los manifiestos → reproducibilidad más débil (el resto de la
  trazabilidad sí es buena).

---

## 5. `kit/make_serve_dir.py`

- **M-01 · Medio — Symlink roto se deja intacto.**
  ```
  48:  if os.path.exists(dst) or os.path.islink(dst):
  49:      continue
  ```
  Un symlink **roto** cumple `islink(dst) == True` y `exists(dst) == False` → se
  salta, dejando el symlink inválido. `CosyVoice3` fallaría al cargar. (La
  verificación de `required`, líneas 71-73, sí lo marcaría como faltante, así que
  al menos se reporta.)
- **M-02 · Bajo.** Solo enlaza el primer nivel de `model_dir` (línea 43); los
  directorios anidados se enlazan/copian como bloque. Correcto para la estructura
  esperada, pero frágil si aparece un subdirectorio nuevo.
- **M-03 · Bajo.** En Windows, `os.symlink` suele requerir privilegios; cae a
  copia (correcto), pero copiar `CosyVoice-BlankEN` (carpeta grande) duplica el
  "~3 GB" que el script dice evitar.

---

## 6. `kit/test_build_dataset.py`

- **TS-01 · Medio — Cobertura insuficiente.** Solo prueba funciones stdlib
  (`make_utt_id`, `clean_text`, `dedupe_rows`, `read_manifest`, `write_refs`,
  `write_kaldi`). **Sin pruebas**: `normalize_audio`, `precompute_features`,
  `build_parquet`, `main` — precisamente donde están D-01/D-02/D-06. Tampoco hay
  casos para BOM, CRLF, `|` en texto ni fichero faltante.
- **TS-02 · Bajo.** No hay aserción sobre el recuento de `n_duplicates_removed` en
  el caso de empate (D-04).
- **TS-03 · Cosmético.** `setUp` crea el temporal con `dir=os.getcwd()` (línea
  113); funciona, pero ensucia el directorio de trabajo si el test muere antes del
  `cleanup`.

Positivo verificado: los 17 tests están bien planteados para lo que cubren y
`README §105` ("17 tests OK, stdlib") es plausible y coherente.

---

## 7. `kit/notebooks/`

- **NB-01 · Alto — `02` §5 rompe con el `--floor` eliminado** (ver E-02). Llama
  `score --floor` sobre `floor_<split>/` (sin wavs) → métricas `null` sin aviso.
- **NB-02 · Alto — `02` §7 usa `compare`**, que hoy lanza `NameError` (E-01). La
  celda está comentada, pero el texto indica ejecutarla tal cual.
- **NB-03 · Medio — `02` §4 no pasa `--skip`** (`SKIP = ""`, línea 144). Si el
  usuario instaló `requirements-kit.txt` (que trae `speechbrain`), el bloque ECAPA
  roto (E-04) puede abortar `score` o dejar todo `null`.
- **NB-04 · Medio — MDE con factor 1,14.** `mde()` (líneas 218-223) calcula
  `1.14 * stdev(medias por speaker)`. La constante 1,14 replica la fórmula de
  `BASELINE_ZEROSHOT.md §5` (`(1.96+0.84)/√6`), **pero** usa la SD **entre
  speakers del baseline** como proxy de la SD del **Δ pareado**, que el propio doc
  reconoce como "cota superior optimista". Es una aproximación, no un MDE riguroso
  (ver DOC-04); el número puede subestimar el MDE real.
- **NB-05 · Bajo — `01` §6 aserción de tamaño.** `assert os.path.getsize(llm_lora.pt) > 1e9`
  (línea 228) asume >1 GB; para un 0.5B con llm.pt de ~2 GB es razonable, pero es
  una aserción de "debería pesar" que puede fallar por configuración de dtype.
- **NB-06 · Bajo — `01` §7 reimplementa `make_serve_dir.py`** (función `serve_dir`,
  líneas 268-278) en vez de llamar al script → dos rutas de código a mantener.
- **NB-07 · Cosmético.** `01` fija `checkout 074ca6d` (línea 85); el comentario ya
  advierte que si no existe hay que usar HEAD. Aceptable.
- **NB-08 · Bajo (protocolo).** `02` §3 sintetiza el baseline también sobre
  `eval`. `EVAL_PROTOCOL §2` dice que eval "se sintetiza una vez con el sistema
  final, no para iterar". Hacerlo para el baseline es discutible pero razonable;
  conviene dejarlo explícito para no normalizar el uso de eval durante sweeps.
- **NB-09 · Cosmético.** `kit/README §33` resume "Entrenamiento completo (30
  epochs…)", mientras que la celda S1 de `01` usa `--max_epochs 1`/`--limit_batches 40`
  (10 pasos de optimizador) y el run completo (30 epochs) es una celda distinta. La
  distinción es correcta, pero la redacción puede confundir a quien lea el README
  sin abrir el notebook.

Los notebooks están limpios (sin outputs), rutas coherentes Colab/Kaggle y el
flujo S1→entrenamiento→export es lógico.

---

## 8. `kit/requirements-kit.txt`

- **RQ-01 · Bajo (documental).** El comentario de la línea 5 dice *"LoRA sobre
  Qwen2ForCausalLM"*, lo que **contradice** el diseño real (LoRA sobre `Qwen2Model`,
  `model.llm.model.model`) documentado en `README`/PLAN y verificado en el código.
- **RQ-02 · Bajo.** `speechmos>=0.0.1` está bien listado, pero el código lo usa
  mal (E-11). `speechbrain>=1.0` es coherente con `speechbrain.inference...`, no
  con el `ECAPAModel` regresado.
- **RQ-03 · Bajo.** `faster-whisper>=1.0` sin fijar el **modelo** (`large-v3`) ni
  su versión; `BASELINE_ZEROSHOT` lo deja como `______`.

No falta ningún paquete que el código importe (`peft`, `pyarrow`, `soundfile`,
`faster-whisper`, `speechbrain`, `speechmos`); `hyperpyyaml`/`matcha` vienen del
repo CosyVoice.

---

## 9. `manifests/` (splits congelados) — hechos medidos

Verificado por lectura de bytes (decoder UTF-8 estricto) y conteo:

| Split | Filas | Clips únicos | Speakers | Min | Duración | Notas |
|---|---|---|---|---|---|---|
| train.csv | 1194 | 1194 | 41 | 32,87 | | incluye `73/Deje_18.wav` corregido a **2.58** |
| dev.csv | 162 | 161 | 7 | 4,18 | | duplicado `44/Dat_2.wav` ×2 |
| eval.csv | 145 | 145 | 6 | 4,52 | | |

- **Sin fuga de speakers:** intersecciones train∩dev, train∩eval, dev∩eval = **∅**
  (verificado). Refuerza el protocolo anti-fuga.
- **Encoding:** los tres manifiestos son **UTF-8 válido sin BOM**; `dev_speakers.txt`
  coincide exactamente con el conjunto de speakers de `dev.csv`.
- **MF-01 · Bajo:** `dev.csv` mezcla 162 filas / 161 clips únicos — documentado y
  deduplicado aguas abajo.
- **MF-02 · Cosmético:** cabecera `audio_path|speaker_id|text|duracion` vs
  docstring `duration_seconds`; extensión `.csv` para formato pipe.
- **MF-03 · Bajo:** `eval.csv` contiene clips <0,25 s (p.ej. berta ~0,25 s). No se
  filtran (eval no pasa por el filtro de entrenamiento), pero conviene confirmar
  que las **referencias** elegidas (clip más largo por speaker) son de calidad
  suficiente.
- **MF-04 · Cosmético — Fin de línea CRLF.** Los tres manifiestos usan `\r\n`
  (train 1195, dev 163, eval 146 terminaciones CRLF; 0 LF sueltos, 0 CR sueltos).
  Es inofensivo: `build_dataset.read_manifest` hace `rstrip("\r\n")` y
  `eval_protocol.cmd_prepare` hace `line.strip()`. Solo importa si algún consumidor
  futuro leyera en binario o con un split que no tolere `\r`.

---

## 10. Documentos raíz

- **DOC-01 · Alto — Duraciones/recuentos inconsistentes entre documentos.**
  - `DATA_QC_REPORT.md §1` (línea 10) y `PLAN_MAESTRO §2.3` (línea 72): train
    **32,82** min; pero `DATA_QC §10` (línea 87), `EVAL_PROTOCOL §1` y
    `PLAN §2.1` dicen **32,87**.
  - `DATA_QC §1`: dev **4,18** min; `EVAL_PROTOCOL §1` / `PLAN §2.1`: **4,17**.
  - `DATA_QC §1`: "Clips totales **1.501**" vs el propio §10: 1.501 filas = **1.500
    únicos**.
  Estos son valores stale tras la corrección del AIFF (rev. 4) que no se
  propagaron a todas las tablas.
- **DOC-02 · Alto — `infiltrados.json` no existe.** `DATA_QC_REPORT §4` lo cita
  como fuente de la nomenclatura de infiltrados, pero el fichero **no está** en el
  repo (y además `.gitignore:8 *.json` lo ignoraría aunque existiera). La
  trazabilidad de esa decisión queda sin respaldo.
- **DOC-03 · Medio — `README.md §111` (kit) afirma un estado falso.** Dice que
  `--selftest` ejecuta el `cmd_compare` real: hoy no (E-12). Es la evidencia de que
  el `README` se escribió contra `HEAD` y el árbol de trabajo lo invalidó.
- **DOC-04 · Medio — Metodología del MDE.** `BASELINE_ZEROSHOT §5` y `EVAL_PROTOCOL
  §4` usan la SD entre speakers del baseline como proxy de la SD del Δ pareado
  ("cota superior optimista"). Es una aproximación honesta pero puede **subestimar**
  el MDE y dar falsa sensación de decidibilidad; conviene etiquetarlo como
  aproximación, no como MDE exacto (coincide con NB-04).
- **DOC-05 · Bajo — Licencia Patriae (riesgo legal abierto, bien documentado).**
  `LICENSE_ANALYSIS §4/§4b` y `PLAN §6` verifican que el TTS de Patriae es
  **CC-BY-NC-SA-4.0** y gated → no comercial sin permiso escrito. `PLANTILLA_PATRIAE.md`
  está lista, pero su tabla de registro sigue con **"Fecha de envío: ______"** → la
  solicitud **aún no se ha enviado** (acción #1 de `LICENSE_ANALYSIS §6`, con plazo
  de 5 días hábiles). Es un bloqueo de MVP aún vivo.
- **DOC-06 · Bajo — Formato Markdown roto en `LICENSE_ANALYSIS.md`.** La línea 54
  (`| Corpus propio (Santiago) | ... |`) es una **fila de tabla huérfana**: aparece
  después de las viñetas de "Consecuencias" (líneas 50-53), sin encabezado ni
  tabla a la que pertenecer. Se renderiza mal.
- **DOC-07 · Bajo — `p mínimo ≈ 0,016 (1/26)`.**
  `PLAN §3.2` (línea 102) y `EVAL_PROTOCOL §4.2` (línea 53) escriben "1/26" donde
  quieren decir 1/2⁶ = 1/64 = 0,0156. El superíndice se perdió; el número (0,016)
  es correcto, la notación no.
- **DOC-08 · Bajo — Rutas de artefactos divergentes.** `BASELINE_ZEROSHOT §7` cita
  `work/eval/eval_plan.json` y `work/eval/baseline/metrics.json`, pero el notebook 02
  escribe `eval/plan_eval.json`, `eval/baseline_eval/metrics.json`,
  `eval/floor_eval/…`. Discrepancia cosmética de nombres.
- **DOC-09 · Bajo — `BASELINE_ZEROSHOT §2` promete semilla torch.** La tabla dice
  "Semilla (random / numpy / **torch**) 1986 antes de cada utterance", pero
  `eval_protocol.py` **no** fija `torch.manual_seed` por utterance (solo `random`
  y `numpy`, líneas 292-293) → no determinista si el muestreo usa RNG de torch.
- **DOC-10 · Bajo — `DATA_QC_REPORT.md` marca lo resuelto sin fechar la corrección
  de todos los valores** (recuentos stale, ver DOC-01).
- **DOC-11 · Cosmético.** `PLAN_MAESTRO §0` (línea 15): *"1.194 clips train (1.356
  menos los 162 de dev)"* — el "1.356" (1.501 − 145 eval) no se explica en la frase;
  redacción confusa. `§2.3` (línea 69) llama "48 train" a (54 − 6 eval).
- **DOC-12 · Cosmético.** `PLAN §4` (Fase 0) referencia `GPU_HOURS_LOG.md`, que no
  existe (es un artefacto futuro).

**Bien documentado (no son problemas):** la decisión de no usar `edad` para los
speakers con edades 100–121 (24,1 %), el tratamiento de `berta` (infiltrado + eval,
sin impacto en SIM/WER), y todos los blanks de `EVAL_PROTOCOL §6` /
`BASELINE_ZEROSHOT` (son pre-registro, se rellenan al medir).

---

## 11. Higiene de repositorio

- **G-01 · Medio — `.gitignore:8 *.json` demasiado amplio.** Ignora
  `FASE0_IMPLEMENTATION_PLAN.json` (que está en el árbol de trabajo, sin versionar)
  y, si existiera, `infiltrados.json` (DOC-02). También ignoraría cualquier
  `metrics.json`/`plan.json` que se quisiera commitear como evidencia. Conviene
  ignorar solo directorios/patrones concretos de salida, no todo `*.json`.
- **G-02 · Bajo — Binarios pesados en el repo.** `vozlatam_pitch_final.pptx` (11,8 MB),
  varios `.docx` y `.pdf` sueltos en la raíz; `scripts/INFORME_DATASET.docx` está
  **versionado**. Sin Git LFS.
- **G-03 · Bajo — Ficheros sin versionar relevantes** (`git status`): `vozlatam/`,
  `docs/*`, `ARQUITECTURA_WEB_VOZLATAM.md`, `INVESTIGACION_VOZLATAM.md`,
  `RESUMEN_COMPLETO_...md`, scripts varios. Mucho material en estado limbo.
- **G-04 · Alto (ya cubierto) — `kit/eval_protocol.py` dirty.** Es el punto de
  partida de §1; mientras no se commitee la versión correcta, el repo "oficial" y
  el disco discrepan.

---

## 12. Falsas alarmas — verificado que NO es un problema

Estos puntos se sospecharon y se descartaron con evidencia (no tocar):

1. **"El YAML usa `Qwen2Encoder` pero el código asume `Qwen2Model`".** Falso. La
   cadena es `CosyVoice3LM.llm` (= `Qwen2Encoder`) → `.model` (= `Qwen2ForCausalLM`)
   → `.model` (= `Qwen2Model`). Por eso `model.llm.model.model` (línea 224) es el
   `Qwen2Model` correcto y `q/k/v/o_proj` existen ahí. `README`/PLAN lo documentan
   igual.
2. **"Fuga de speakers eval en entrenamiento".** Falso: los conjuntos de speakers
   de train/dev/eval son disjuntos (verificado).
3. **"BOM en los manifiestos".** Los manifiestos actuales son UTF-8 sin BOM; el
   riesgo D-03 es defensivo, no activo.
4. **"El manifiesto no cuadra / el split está roto".** Los conteos reales coinciden
   con lo declarado (train 1194/41, dev 161/7, eval 145/6) y el AIFF está corregido
   a 2,58 s.
5. **"Los recuentos del filtro están mal".** `27` clips <0,25 s y `397` <1,0 s en
   train coinciden exactamente con lo que dicen `README`/`DATA_QC §10`.
6. **"Hay duraciones no numéricas en `train.csv`".** Falso: las **1194** filas
   tienen `duracion` parseable como `float` (verificado fila por fila). Los valores
   tipo `1,` que se ven son fragmentos de **texto** (transcripciones que contienen
   dígitos y comas), no la columna de duración. No hay nada que arreglar aquí.

---

## 13. Prioridad de acción sugerida (NO ejecutada)

1. **Revertir `kit/eval_protocol.py` a `HEAD`** → resuelve E-01…E-09, E-12, E-13.
2. **Emitir el commit de `eval_protocol.py`** y realinear `kit/README.md §111/§112`
   con el estado realmente verificado.
3. **Arreglar/verificar el bloque ECAPA y la API de `speechmos`** antes de correr
   `02_baseline_fase0.ipynb` (E-04/E-11).
4. **`BASELINE_ZEROSHOT §2` vs código:** decidir si se fija `torch.manual_seed`
   (DOC-09) o se corrige el doc.
5. **Propagar las duraciones corregidas** a `DATA_QC §1` y `PLAN §2.3` (DOC-01) y
   recuperar/versionar `infiltrados.json` (DOC-02).
6. **Endurecer `build_dataset.build_parquet`** con manejo por fila de audios/features
   faltantes (D-01) y política explícita para clips >30 s (D-02).
7. **Decidir el `--floor` real** (existe o se retira del CLI/notebooks, E-02).
8. **Enviar la solicitud Patriae** (DOC-05) o documentar la decisión de excluirla.

---

## Anexo — Hechos medidos (ground truth de esta auditoría)

- `manifests/train.csv`: 1194 filas/clips, 41 speakers, 27 clips <0,25 s, 114
  <0,50 s, 397 <1,0 s, mediana 1,338 s, total 32,87 min.
- `manifests/dev.csv`: 162 filas, 161 clips únicos, 7 speakers, duplicado
  `44/Dat_2.wav` ×2, total 4,18 min.
- `manifests/eval.csv`: 145 clips, 6 speakers, total 4,52 min.
- `dev_speakers.txt` = {amalia, adelaida, liliana, sucel, martinez, pedro@Hoy,
  saldivar} = speakers de `dev.csv`.
- Los tres manifiestos: UTF-8 válido, sin BOM, sin `U+FFFD`, texto con tildes
  correcto (`prestó`, `último`, `García`, `año`, `¿Cuántas páginas…?`).
- `73/Deje_18.wav` (speaker `andres`, train): `2.58` s (corregido).
- `git diff --stat kit/eval_protocol.py`: 244 insertions / 250 deletions.
- `git check-ignore FASE0_IMPLEMENTATION_PLAN.json` → `.gitignore:8 *.json`.
- Magia de entorno: **no hay intérprete Python** disponible en esta máquina
  (`python`/`python3`/`py` son stubs de Microsoft Store); la verificación de datos
  se hizo con PowerShell/.NET (decoder UTF-8 estricto). El repo CosyVoice **no**
  está presente en el workspace → los puntos marcados "no verificable aquí"
  dependen del clon oficial en Colab/Kaggle.

*Fin del informe. No se modificó ningún archivo del proyecto; este documento es el
único artefacto nuevo.*
