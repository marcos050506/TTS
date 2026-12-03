# BASELINE_ZEROSHOT — Fase 0 (registro de medición)

> **Estado:** PLANTILLA. Se rellena **una sola vez**, antes de comparar cualquier
> variante entrenada, y no se edita después (si hay que corregir, se hace en un
> commit nuevo con justificación). Protocolo: `EVAL_PROTOCOL.md` (rev. 4).
> Nada de esta tabla puede inventarse: cada celda vacía significa "no medido".

## 1. Sistema medido

| Campo | Valor |
|---|---|
| Modelo | `FunAudioLLM/Fun-CosyVoice3-0.5B-2512` (base, sin adaptación) |
| Checkpoint LLM (SHA-256) | ______ |
| Commit del repo CosyVoice | `074ca6d` (verificado en el clon local) |
| `pip freeze` | adjunto: `pip_freeze.txt` |
| GPU | ______ |
| Fecha de medición | ______ |

## 2. Parámetros de decodificación (fijos para todos los sistemas)

| Parámetro | Valor |
|---|---|
| Prefijo de instrucción | `You are a helpful assistant.<|endofprompt|>` |
| `prompt_text` | prefijo + transcripción exacta del clip de referencia |
| Perfil de speaker | `add_zero_shot_spk` + `save_spkinfo`, cacheado en disco |
| `stream` | `False` |
| `speed` | `1.0` |
| `text_frontend` | `True` |
| Semilla (random / numpy / torch) | `1986` antes de cada utterance |
| Referencia por speaker | clip más largo del speaker (excluido de los targets) |

## 3. Métricas del baseline

### 3.1 Split `eval` (145 clips → 139 targets, 6 speakers)

**Este split NO se usa para decidir la variante: solo es el gate final.** Se mide
aquí una vez como referencia del gate y no se vuelve a tocar.

| Métrica | Media | IC 95 % (bootstrap por speaker) | Notas |
|---|---|---|---|
| SIM ECAPA (`avg_sim_ecapa`) | ______ | ______ | co-primaria |
| SIM CAMPPlus (`avg_sim_campplus`) | ______ | ______ | co-primaria |
| WER (`avg_wer`) | ______ | ______ | co-primaria |
| DNSMOS P808 (`avg_dnsmos`) | ______ | ______ | primaria de naturalidad |
| UTMOS (`avg_utmos`) | ______ | ______ | opcional: `speechmos` no lo trae; dejar null si no hay backend |

### 3.2 Split `dev` (161 clips → 154 targets, 7 speakers)

Es el split donde se deciden LR, rank, epochs y checkpoints.

| Métrica | Media | Desviación entre speakers | Notas |
|---|---|---|---|
| SIM ECAPA (`avg_sim_ecapa`) | ______ | ______ | |
| SIM CAMPPlus (`avg_sim_campplus`) | ______ | ______ | |
| WER (`avg_wer`) | ______ | ______ | |
| DNSMOS (`avg_dnsmos`) | ______ | ______ | |
| UTMOS (`avg_utmos`) | ______ | ______ | null si no hay backend |

## 4. WER floor (techo del ASR sobre audio real)

Transcripción de los clips reales con el mismo ASR y comparación contra la
transcripción humana. Si el WER sobre audio real es > 10 %, el WER sintético está
limitado por el ASR y el gate se interpreta con esa cota.

| Split | ASR (modelo/versión) | WER sobre audio real | Fecha |
|---|---|---|---|
| eval | ______ | ______ | ______ |
| dev | ______ | ______ | ______ |

## 5. MDE (mínima diferencia detectable) — a partir de la varianza del baseline

Con n = 6 speakers, la incertidumbre del Δ pareado la manda la varianza entre
speakers, no el número de clips. MDE aproximado (dos colas, 95 %, 80 % potencia):

    MDE ≈ (1.96 + 0.84) * SD(Δ por speaker) / sqrt(6) ≈ 1.14 * SD(Δ)

donde `SD(Δ)` se estima con los 6 valores por speaker del baseline (Δ = 0). Como
Δ = 0 no tiene varianza propia, se usa la SD de la métrica entre speakers como
cota superior optimista del MDE. Registrar:

| Métrica | SD entre speakers (baseline) | MDE estimado | ¿Permite decidir? |
|---|---|---|---|
| SIM ECAPA | ______ | ______ | ______ |
| SIM CAMPPlus | ______ | ______ | ______ |
| WER | ______ | ______ | ______ |

## 6. Decisión de Fase 0

- [ ] Baseline medido y versionado (commit: ______)
- [ ] WER floor medido
- [ ] MDE calculado y registrado en `EVAL_PROTOCOL.md` §6
- [ ] Versiones fijadas (ASR, ECAPA, DNSMOS)
- [ ] Perfiles de speaker cacheados y adjuntos (mismo fichero para todos los sistemas)

## 7. Artefactos

| Artefacto | Ruta |
|---|---|
| Plan de eval (`prepare`) | `work/eval/plan_<split>.json` |
| Audio sintetizado (baseline) | `work/eval/baseline_<split>/wav/` |
| Métricas por utterance/speaker | `work/eval/baseline_<split>/metrics.json` |
| WER floor (audio real) | `work/eval/floor_<split>/floor.json` |
| Metadatos de síntesis (hashes, seed, versión torch) | `work/eval/baseline_<split>/synth_meta.json` |
| `pip freeze` | `work/eval/pip_freeze.txt` |

(`<split>` = `dev` o `eval`.)
