# EVAL_PROTOCOL — VozLatam MVP

> **Estado:** PRE-REGISTRADO. Este protocolo se fija **antes** de medir cualquier baseline.
> **Anclas:** regla de decisión originada en `PLAN_MAESTRO_VOZLATAM.md` v2.2 §3.2 (commit `41525b2`, 30-nov-2026). Split congelado en `manifests/` (versionado junto a este archivo). Cualquier cambio posterior al primer baseline exige **nuevo commit con justificación explícita**.

## 1. Splits congelados

Fuente única: `DTset_organizado/metadata.csv`. Manifiestos regenerados por `scripts/regenerar_manifiestos_qc.ps1` (RNG semilla 42 para dev):

| Split | Clips | Speakers | Min | Archivo |
|---|---|---|---|---|
| train | 1.194 | 41 | 32,87 | `manifests/train.csv` |
| dev | 161 (162 filas) | 7 | 4,17 | `manifests/dev.csv` + `dev_speakers.txt` |
| eval | 145 | 6 | 4,52 | `manifests/eval.csv` |

> **Revisión 4 — 02-dic-2026 (antes de cualquier medición):** la tabla anterior
> decía train 32,82 min y dev 162 clips. Al construir el kit de entrenamiento se
> descubrió que `73/Deje_18.wav` es AIFF-C y su duración venía vacía en
> `metadata.csv` (train pasa a 32,87 min), y que `metadata.csv` tiene una fila
> duplicada de `44/Dat_2.wav`, ambas filas en dev (dev son 161 clips únicos).
> **La membresía de los splits no cambia**; solo se corrigen recuentos. Los
> consumidores (`kit/build_dataset.py`, `kit/eval_protocol.py`) deduplican por
> audio. Detalle en `DATA_QC_REPORT.md` §10.

- **Eval speakers (congelados):** berta, cecilia, concepcion, idalberto, marlen, sergio. Se miden **solo** en el gate final — nunca en sweeps ni early stopping.
- **Dev speakers:** amalia, adelaida, liliana, sucel, martinez, pedro@Hoy, saldivar. Todas las decisiones de sweep (LR, rank, target_modules), checkpoints y early stopping se toman **solo** sobre dev.
- Regla de construcción dev (pre-registrada, revisión 3, previa a cualquier entrenamiento): candidatos = speakers de train con 100 % de clips `es_infiltrado=False`, edad < 100, 15–60 clips; selección con semilla 42, estratificada por sexo (máx. 4 por sexo), meta ≥ 150 clips y ≥ 6 speakers, tope 250.

## 2. Referencias y targets de eval (determinismo)

- **Referencia por speaker eval:** el **clip más largo** del speaker (regla fija por script). Ese clip se **reserva como referencia y se excluye de los targets** → **139 targets** (145 − 6).
- El perfil de cada speaker se construye una vez con `CosyVoice.add_zero_shot_spk(prompt_text, prompt_wav, spk_id)` + `save_spkinfo()` (verificado en `cosyvoice/cli/cosyvoice.py`) y se **cachea en disco**. Todos los sistemas (baseline y variantes) consumen **el mismo perfil cacheado**.
- Mismos parámetros de decodificación para todos los sistemas (seed, temperatura, top_p, longitud máxima); se registran en `BASELINE_ZEROSHOT.md`.

## 3. Métricas

| Métrica | Herramienta | Rol |
|---|---|---|
| SIM (dual) | **ECAPA** (externo) **y CAMPPlus** (`campplus.onnx` del repo) | Co-primaria. Reportar ambas: evita que el sistema optimice su propio espacio de embeddings |
| WER | faster-whisper (modelo y versión fijados en `BASELINE_ZEROSHOT.md`, `language="es"`) | Co-primaria |
| WER floor | Transcribir los 145 clips reales con faster-whisper y comparar contra las transcripciones humanas | Diagnóstico Fase 0: si el WER sobre audio real ya es > 10 %, la métrica está limitada por el ASR, no por el TTS — el gate se interpreta con esa cota |
| DNSMOS | `speechmos`/DNSMOS | **Primaria** de naturalidad (UTMOS está entrenado en inglés/BVCC y puede sesgar en español) |
| UTMOS | UTMOS | Solo **comparativa entre sistemas**; nunca como número absoluto |
| Escucha humana | Panel cubano (reclutamiento desde semana 1) | Secundaria: **solo puede vetar**, no convertir un no-go en go |

## 4. Regla de decisión (pre-registrada)

Comparación pareada por speaker entre cada sistema y el baseline zero-shot CV3:

1. **Δ por speaker:** para cada speaker eval, Δ = sistema − baseline en SIM (media de sus targets) y WER.
2. **Co-primarios con n=6:**
   a. **Bootstrap por speaker** (10.000 remuestreos de los 6 speakers, IC 95 %) sobre la media de Δ — grueso a propósito: hace visible la incertidumbre real.
   b. **Test de sign-flip exacto** sobre los 6 Δ pareados: p mínimo de dos colas ≈ **0,016** (1/2^6); no depende de remuestrear 6 valores.
   Discrepancia entre ambos = **INCONCLUSO**.
3. **GO:** IC de ΔSIM excluye 0 hacia arriba **y** IC de ΔWER no excluye 0 hacia arriba (que el WER empeore), en ambas métricas SIM (ECAPA y CAMPPlus) o en la mayoría consistente.
   **NO-GO:** IC de ΔSIM incluye 0, o excluye 0 hacia abajo.
   **INCONCLUSO:** resultado válido y documentado como tal — **no se fuerza un go**.
4. **MDE:** se calcula en Fase 0 a partir de la varianza entre speakers del baseline y se registra abajo (§6). Con n=6 el MDE práctico será grande (~0,05 de SIM o más).
5. **UTMOS y escucha humana:** secundarios; solo veto.

## 5. Coste de ampliar eval (pre-registrado)

Cada speaker eval adicional son **~24–30 clips quitados a train**. Pasar de 6→10 eval deja train en ~37–38 speakers y ~25 min de los 32,8 útiles. Si el MDE impide decidir: **(a)** ampliar eval con speakers de train (decisión documentada en commit) **o (b)** aceptar el inconcluso. No se gasta GPU en training sin poder decidir.

## 6. Registro de Fase 0 (a completar al medir)

- [ ] MDE calculado (SIM y WER): ______
- [ ] WER floor medido: ______
- [ ] Modelos/versions fijados (faster-whisper, ECAPA, DNSMOS): ______
- [ ] Parámetros de decodificación: ______
- [ ] Fecha del baseline: ______

*Cambiar cualquier punto de este documento después del baseline = nuevo commit con justificación. La pre-registración vale porque está en git.*
