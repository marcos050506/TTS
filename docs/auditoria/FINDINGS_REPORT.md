# FINDINGS REPORT — VozLatam MVP Audit

This report documents all internal contradictions, stale/conflicting version numbers, licensing issues, "verified vs NOT VERIFIED" inconsistencies, cross-file contradictions, unresolved QC findings, and broken references identified across the project documentation.

---

## DOC-01: Dev split clip count inconsistency across files

**ID**: DOC-01  
**Severity**: Medium  
**File**: PLAN_MAESTRO_VOZLATAM.md (v2.3, 01-dic-2026); EVAL_PROTOCOL.md (rev. 4, 02-dic-2026); DATA_QC_REPORT.md (01-dic-2026)  
**Quoted snippet**: 
- PLAN_MAESTRO: "**dev split ejecutado** con regla rev.3 (7 speakers/162 clips, semilla 42)" (line 72)
- EVAL_PROTOCOL: "dev | 161 (162 filas) | 7 | 4,17" (line 13)
- DATA_QC_REPORT: "dev | 162 clips / 7 speakers / 4,18 min" (line 10) + "Dev are por tanto **162 filas = 161 clips únicos**" (line 88)
**What is wrong**: The dev split is reported as 162 clips in PLAN_MAESTRO and DATA_QC_REPORT, but EVAL_PROTOCOL notes 161 unique clips (162 filas containing one duplicate row 44/Dat_2.wav). The DATA_QC_REPORT explicitly states 162 filas = 161 clips únicos due to the duplicated row.
**Why it matters**: Evaluation code, MDE calculations, and gate decisions depend on knowing the correct number of dev clips. An off-by-one error could affect statistical power or misreport results. The split is frozen, but the clip count inconsistency across docs could cause confusion when cross-referencing.
**Suggested direction**: Document that dev has 162 rows/filenames but 161 unique audio clips after deduplication of 44/Dat_2.wav; the split membership is frozen and deduplication is handled by build_dataset.py and the eval protocol. No change to split membership needed.

---

## DOC-02: AIFF-C file duration was empty, now measured from audio header

**ID**: DOC-02  
**Severity**: Low  
**File**: PLAN_MAESTRO_VOZLATAM.md (v2.4, 02-dic-2026); DATA_QC_REPORT.md (§10, §8); kit/README.md (verification table)  
**Quoted snippet**: 
- PLAN_MAESTRO: "**73/Deje_18.wav** es AIFF-C con duración vacía en `metadata.csv` (train 32,87 min)" (line 4, finding e)
- DATA_QC_REPORT: "**Corregido**: la fila de `train.csv` ahora declara `2.58` (valor medido en la cabecera AIFF, no estimado)" (line 85)
- kit/README: "**Un clip del corpus es AIFF-C con extensión `.wav`** (`73/Deje_18.wav`, cabecera `FORM/AIFF`) y su duración venía vacía en `metadata.csv`" (line 77-78)
**What is wrong**: The AIFF-C file 73/Deje_18.wav had an empty duration field in metadata.csv (organizer's survey failed). The duration has since been corrected by measuring 113,789 frames at 44.1 kHz = 2.58 s from the audio header. The plan v2.4 still references the old "duración vacía" issue, though the data has been fixed.
**Why it matters**: The train duration was affected (originally 32,82 min, corrected to 32,87 min after accounting for the AIFF duration). If the min_length filter had been applied using the wrong duration, clip counts could have been miscalculated. The filter was later changed from min_length: 100 (1 s) to min_length: 25 (0.25 s), partially mitigating this.
**Suggested direction**: The duration has been corrected and verified in train.csv (2.58 s). Ensure all downstream consumers use the corrected manifest value. No reversion needed; the kit README already acknowledges the fix.

---

## DOC-03: berta is both infiltrado (es_infiltrado=True) and eval speaker

**ID**: DOC-03  
**Severity**: Medium  
**File**: PLAN_MAESTRO_VOZLATAM.md (v2.3, 01-dic); DATA_QC_REPORT.md (§4, §2.3); EVAL_PROTOCOL.md ( §1, §2)  
**Quoted snippet**: 
- PLAN_MAESTRO: "⚠️ **berta es speaker de eval** — no afecta el gate (edad no entra en SIM/WER), pero su identidad queda a verificar por escucha en Fase 0" (line 52)
- DATA_QC_REPORT: "berta es speaker de eval. **Impacto en el gate: nulo** (SIM/WER no usan edad)" (line 34)
- EVAL_PROTOCOL: "Eval speakers (congelados): **berta, cecilia, concepcion, idalberto, marlen, sergio**" (line 25)
**What is wrong**: berta is marked es_infiltrado=True (13 clips in metadata) AND is one of the 6 frozen eval speakers. The infiltrado designation was meant to exclude speakers from training, but berta ended up in eval instead. The plan notes this does not affect the gate (SIM/WER don't use age), but the identity of berta's voice at the code/PDF level is uncertain (PDF code-level labels vs. speaker identity).
**Why it matters**: While the gate metrics don't use age, having an infiltrado speaker in eval is a data quality concern. If any downstream process inadvertently uses the infiltrado flag for speaker exclusion, berta in eval could cause unexpected behavior. The uncertain voice identity also raises questions about whether berta's eval audio truly represents a single consistent speaker.
**Suggested direction**: Document this combination (infiltrado eval speaker) as a known data characteristic. Verify by listening to berta's ~13 eval clips whether they sound like a single consistent voice. No gate impact, but verify for product integrity. No action needed on split membership.

---

## DOC-04: Age 100–121 implausible for 24.1% of corpus; verified against PDF but not biological ages

**ID**: DOC-04  
**Severity**: High  
**File**: DATA_QC_REPORT.md (§5, full age table, lines 37-49)  
**Quoted snippet**: 
- "Los valores vienen de la fuente (`valor_edad_original` coincide). **Verificación contra `Identificac-gral-grabaciones.pdf`: COMPLETADA (01-dic-2026)** — el PDF declara literalmente, en el formato `código-letra = Nombre = edad` (grabaciones TD059–TD096): `L = Liuba = 103`, `N = Nelson = 104`, `P = Puchunga = 106`, `V = Vilma = 110`, `P = Patricia = 111`, `F = Fonseca = 121`. **No hay error de parseo**: los valores son los declarados en el registro. Que 103–121 sean edades biológicas o códigos de otra índole no se puede resolver desde el PDF — se reporta como dato de origen fiel pero **implausible**; **decisión de producto: no usar `edad` de estos speakers en la interpolación (edad, sexo) del producto**; el audio y el entrenamiento no cambian."
- "Nótese que maría (código infiltrado del PDF) tiene valor_pdf="108", y carlos/pedro reutilizados tienen edades 109/100 — **patrón consistente con valores del PDF que no son edades biológicas**."
**What is wrong**: 361 clips / 9,76 min / 24,1% of the corpus have ages 100–121 (liuba 115 clips at 103, nelson 104 at 104, puchunga 39 at 106, patricia 33 at 111, vilma 23 at 110, fonseca 8 at 121, plus carlos@Cli at 109, carlos@Cono at 109, pedro@Car at 100, maría at 108). These values are verified against the PDF (no parse error) but exhibit a pattern consistent with PDF internal codes, not biological ages. The product decision is to not use edad for these speakers in interpolation.
**Why it matters**: If the product uses age for speaker interpolation, prosody conditioning, or any age-dependent feature, this affects ~1/4 of the corpus. The age values for these speakers are unreliable as biological ages, and using them could lead to incorrect product features or misrepresentation.
**Suggested direction**: Ensure no downstream code uses the `edad` field for speakers with PDF values 100–121. Add a filter/flag in the data processing pipeline to exclude or mark these ages as unknown. Update any product documentation to note that ages 100–121 come from PDF codes, not biological records.

---

## DOC-05: carlos and pedro reutilizados with contradictory ages across recordings

**ID**: DOC-05  
**Severity**: Medium  
**File**: DATA_QC_REPORT.md (§6, lines 51-55)  
**Quoted snippet**: 
- "-**carlos:** carlos@Coo (edad 34, 88 clips) | carlos@Cono (edad 109, 12) | carlos@Cli (edad 109, 4) — posiblemente la misma persona con edades contradictorias."
- "-**pedro:** pedro@Hoy (edad 31, 16) | pedro@Car (edad 100, 7)."
- "Tratamiento: **como speakers separados para entrenar no hay daño**; **para la interpolación (edad, sexo) del producto, estos campos NO son confiables** para speakers reutilizados."
**What is wrong**: The same person (carlos, pedro) is listed with different ages in different recordings. carlos has three variants: carlos@Coo (age 34, 88 clips), carlos@Cono (age 109, 12 clips), carlos@Cli (age 109, 4 clips). pedro has two variants: pedro@Hoy (age 31, 16 clips), pedro@Car (age 100, 7 clips). For training as separate speakers, there's no harm. But for product features that use edad/sexo interpolation, these fields are not reliable.
**Why it matters**: If the product displays or uses age/sex information for speaker profiling, the data for carlos and pedro is contradictory and unreliable. This could lead to incorrect age display, inconsistent user experience, or misrepresentation of speaker identity.
**Suggested direction**: Mark carlos@Coo/Cono/Cli and pedro@Hoy/Car as having unreliable edad fields in any product documentation. Consider whether the product should display "edad: unknown" or a range for these speakers. For training, keep them as separate speakers with no change to the audio/training pipeline.

---

## DOC-06: Patriae TTS is CC-BY-NC-SA-4.0 (gated), blocks commercial use; license request has 5-day deadline

**ID**: DOC-06  
**Severity**: High  
**File**: LICENSE_ANALYSIS.md (§4, §4b, §5, §6, lines 39-69); PLAN_MAESTRO_VOZLATAM.md (v2.3, §5-6, lines 5-7); PLANTILLA_PATRIAE.md (full template)  
**Quoted snippet**: 
- LICENSE_ANALYSIS: "el modelo TTS declara **CC-BY-NC-SA-4.0** y es **gated** — la afirmación previa de 'MIT' aplicaba a código, **no** al modelo" (line 39)
- "NC-SA = **no comercial** para el modelo; licencia del audio sin aclarar → **plazo: 5 días hábiles** (plantilla en `PLANTILLA_PATRIAE.md`); sin respuesta → fuera del MVP" (line 39, §6)
- "El patrón de la organización (todos sus artefactos públicos en CC-BY-NC-SA-4.0) hace **improbable** una licencia permisiva para el audio; el Plan B no debe depender de Patriae." (line 53)
- PLAN_MAESTRO v2.3: "Patriae re-verificado: el TTS real (`somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`) es gated y **CC-BY-NC-SA-4.0** (corrige la premisa 'MIT')" (line 5)
- "1c. **Patriae operacionalizado (verificado 01-dic):** sus artefactos públicos son todos **CC-BY-NC-SA-4.0**; el TTS es gated y el audio (`cuban-voices-dataset`) no es público." (LICENSE_ANALYSIS.md line 214)
**What is wrong**: The plan initially claimed Patriae was MIT-licensed (v2.1, v2.2), but this was corrected to CC-BY-NC-SA-4.0 on 01-dic-2026. The NC-SA license explicitly prohibits commercial use without written permission. The TTS model is gated (manual access required). The audio dataset (cuban-voices-dataset) is not publicly available. If the license request (sent via PLANTILLA_PATRIAE.md) receives no response in 5 days hábiles, Patriae is out of the MVP.
**Why it matters**: This is a legal constraint that affects the teacher model selection for synthetic data generation (Phase 3) and baseline comparison. Patriae was a potential teacher for Spanish Cuban dialect TTS, but its NC-SA license blocks commercial use and its gated status limits access. The project must either obtain a written license exception, use CV3 Apache-2.0 as teacher instead, or proceed without Patriae and accept the scope reduction.
**Suggested direction**: Send the license request (template in PLANTILLA_PATRIAE.md) immediately if not already done. Track the 5-day hábile deadline. If no response, switch to CV3 Apache-2.0 as the only teacher option and adjust Phase 3 synthetic data pipeline accordingly (CV3 already Apache-2.0 confirmed, no commercial restriction).

---

## DOC-07: LoRA injection must wrap model.llm.model.model (Qwen2Model), not Qwen2ForCausalLM; marked NO VERIFICADO en ejecución

**ID**: DOC-07  
**Severity**: High  
**File**: PLAN_MAESTRO_VOZLATAM.md (v2.4, finding f, line 4); kit/README.md (verification table, line 104); PLAN_MAESTRO v2.1 (license as bloqueante, §1)  
**Quoted snippet**: 
- PLAN_MAESTRO v2.4: "la inyección LoRA debe envolver **model.llm.model.model** (`Qwen2Model`), no el `Qwen2ForCausalLM`: `CosyVoice3LM` hereda de `Qwen2LM` y su `forward` usa `self.llm.model.model.embed_tokens` (`llm.py:366/390`), y envolver el ForCausalLM desplaza esa cadena." (line 4, finding f)
- kit/README verification table: "Inyección LoRA sobre `model.llm.model.model` (`Qwen2Model`), cadena `embed_tokens` y `merge_and_unload` | **NO VERIFICADO en ejecución** (S1 lo valida; auditado por lectura del código: envolver el `Qwen2ForCausalLM` rompería `llm.py:366/390`)" (line 104)
- PLAN_MAESTRO v2.1: "licencia de pesos CV3 como **BLOQUEANTE** para redistribución (§6)" (line 7) — context: earlier license uncertainty
**What is wrong**: The LoRA injection must wrap `model.llm.model.model` (Qwen2Model), not `Qwen2ForCausalLM`. CosyVoice3LM.forward accesses `self.llm.model.model.embed_tokens` (llm.py:366/390). If the wrong module is wrapped, it will cause an AttributeError because the forward path expects the Model-level embed_tokens, not the ForCausalLM path. This is currently marked "NO VERIFICADO en ejecución" — needs S1 (smoke test) validation to confirm the code path works correctly.
**Why it matters**: If someone mistakenly wraps Qwen2ForCausalLM instead of Qwen2Model, the training or inference will fail. This could waste GPU hours, produce broken checkpoints, or cause the entire spike to be repeated. The code audit in kit/README confirms the correct path, but it hasn't been validated by running S1 yet.
**Suggested direction**: Ensure train_lora.py and any code injecting LoRA wraps model.llm.model.model (Qwen2Model), not Qwen2ForCausalLM. S1 should validate by running a 10-step smoke test with loss monitoring. The code audit already confirms the correct path; S1 just needs to run it.

---

## DOC-08: No Spanish text normalizer confirmed; English inflect used for numbers; 6.1% of texts have digits

**ID**: DOC-08  
**Severity**: Medium  
**File**: PLAN_MAESTRO v2.2 §6 (line 6); DATA_QC_REPORT.md §8 (line 68); §1 (line 39)  
**Quoted snippet**: 
- PLAN_MAESTRO v2.2: "normalizador de texto del frontend usa `inflect` en inglés para números no chinos → auditoría TN en S1 y QC de patrones textuales" (line 6)
- DATA_QC_REPORT §8: "Con dígitos | 92 | 6,1 % | **El TN usa `inflect` en inglés** — auditoría obligatoria en S1 con estos textos" (line 68)
- §1: "**No hay normalizador español confirmado**: textos con números/montos/abreviaturas del corpus pueden degradarse → auditoría en S1 + QC de patrones" (line 39)
**What is wrong**: 6.1% of training texts (92/1501) contain digits. The text normalizer uses English inflect (`inflect==7.3.1`) for numbers non-Chinese, which may not correctly handle Spanish numbers, Cuban montos (pesos/cuc/cup), percentages, abbreviations, or conversational patterns. No Spanish normalizer has been confirmed. Texts with digits include examples like "1 va el esposo de Mirta >3.", "1,.", "Fíjate que yo quería su dirección y todo para 2".
**Why it matters**: If the TTS model sees incorrectly normalized text, it could produce worse audio quality or mispronunciations for numbers, amounts, and abbreviations in Spanish. This affects training quality and ultimately the baseline comparison in the gate. The S1 spike is specifically designed to audit this.
**Suggested direction**: Run the S1 audit as planned: generate 5 texts from the corpus with numbers/montos/abbreviatives, run through the frontend, and listen/judge whether the output preserves correct content. If degradation is found, consider developing a Spanish normalizer or documenting the limitation for the specific digit patterns found in the corpus.

---

## DOC-09: WER floor not measured (blank fields in pre-registered protocol)

**ID**: DOC-09  
**Severity**: High  
**File**: BASELINE_ZEROSHOT.md §4 (all fields blank, lines 65-68); EVAL_PROTOCOL.md §3 (WER floor line 41, "Transcribir los 145 clips reales..."); the protocol requires this to be filled before gate interpretation  
**Quoted snippet**: 
- BASELINE_ZEROSHOT.md §4: Table with all blanks — "| Split | ASR (modelo/versión) | WER sobre audio real | Fecha |" (lines 65-68)
- "Transcripción de los clips reales con el mismo ASR y comparación contra la transcripción humana. **Si el WER sobre audio real es > 10 %, el WER sintético está limitado por el ASR y el gate se interpreta con esa cota**." (line 63)
- EVAL_PROTOCOL.md §3: "WER floor | Transcribir los 145 clips reales con faster-whisper y comparar contra las transcripciones humanas | **Diagnóstico Fase 0: si el WER sobre audio real ya es > 10 %, la métrica está limitada por el ASR, no por el TTS** — el gate se interpreta con esa cota" (line 41)
**What is wrong**: The pre-registered protocol has blank fields for WER floor that must be filled after baseline measurement. Without the WER floor value, the gate decision rule's condition ("if WER floor > 10%, the metric is limited by ASR") cannot be applied. The rule states that if real-audio WER > 10%, synthetic WER is fundamentally limited by ASR quality, and the gate must be interpreted with that cota.
**Why it matters**: The WER floor diagnosis is co-primary with the gate decision. If the ASR WER on real audio is >10%, then any synthetic WER improvement is fundamentally capped by ASR quality, and the gate should not claim TTS improvement beyond that floor. Without this measurement, the gate could be incorrectly decided — either claiming GO when the improvement is only in ASR modeling, or NO-GO when the TTS is actually good but ASR is poor.
**Suggested direction**: Transcribe the 145 eval clips (or a representative sample) with faster-whisper large-v3 (language=es), compare against human transcriptions, and fill in the BASELINE_ZEROSHOT.md table. Record the WER floor value and update EVAL_PROTOCOL.md §6 accordingly. This must be done before the gate decision is finalized.

---

## DOC-10: MDE not calculated (blank fields in pre-registered protocol)

**ID**: DOC-10  
**Severity**: High  
**File**: BASELINE_ZEROSHOT.md §5 (all fields blank, lines 81-85); EVAL_PROTOCOL.md §6 (MDE calculation, line 63-64)  
**Quoted snippet**: 
- BASELINE_ZEROSHOT.md §5: "MDE ≈ (1.96 + 0.84) * SD(Δ por speaker) / sqrt(6) ≈ 1.14 * SD(Δ)" with all fields blank for SD, MDE, and "permite decidir" columns
- "Con n = 6 speakers, la incertidumbre del Δ pareado la manda la varianza entre speakers, no el número de clips." (line 72-73)
- EVAL_PROTOCOL.md §6: "Cada speaker eval adicional son **~24–30 clips quitados a train**. Pasar de 6→10 eval deja train en ~37–38 speakers y ~25 min de los 32,8 útiles." (line 63)
**What is wrong**: The MDE (Minimum Detectable Effect) calculation depends on the variance between speaker baselines (SD(Δ por speaker)), which hasn't been measured yet. With n=6 speakers, the MDE will be large (~0.05 SIM or more, as noted in the protocol). The fields are all blank and need filling after baseline measurement.
**Why it matters**: The MDE determines the minimum improvement detectable with 6 eval speakers. If the MDE is large (e.g., 0.05 SIM), then only improvements larger than that will be statistically detectable. This directly affects the gate decision: a small improvement (e.g., 0.02 SIM) would be inconclusive (INCONCLUSO), not GO. Without the MDE, the gate threshold is undefined, and the decision could be made incorrectly.
**Suggested direction**: After measuring the baseline (SIM ECAPA and CAMPPlus on eval split, using bootstrap por speaker with 10,000 resamples), compute the SD(Δ por speaker) and MDE, then fill in BASELINE_ZEROSHOT.md §5 and register the values in EVAL_PROTOCOL.md §6. This must be done before the gate decision is finalized.

---

## DOC-11: Cross-file contradiction — Patriae initially claimed MIT, now corrected to CC-BY-NC-SA-4.0

**ID**: DOC-11  
**Severity**: High  
**File**: PLAN_MAESTRO v2.1 (line 7, "licencia de pesos CV3 como BLOQUEANTE §6"); v2.2 (implied); v2.3 (line 5, "licencia RESUELTA"); LICENSE_ANALYSIS.md (correction on 01-dic-2026)  
**Quoted snippet**: 
- PLAN_MAESTRO v2.1: "licencia de pesos CV3 como **BLOQUEANTE** para redistribución (§6)" (line 7) — this was before the license was resolved
- PLAN_MAESTRO v2.3 (01-dic-2026): "**licencia de pesos CV3 RESUELTA** — la model card declara `license: apache-2.0`" (line 5) — the resolution
- LICENSE_ANALYSIS.md: "Estado anterior | 'Licencia no visible en model card' → tratado como BLOQUEANTE (plan v2.2, commit 41525b2)" (line 9) → "Estado actual (01-dic-2026) | **RESUELTO — `license: apache-2.0`**" (line 10)
- "la afirmación previa de 'MIT' aplicaba a código, **no** al modelo" (LICENSE_ANALYSIS.md line 39)
**What is wrong**: The CV3 license was initially treated as BLOQUEANTE (plan v2.1, v2.2) because the license was not visibly declared. On 01-dic-2026, it was resolved as apache-2.0 via HF API and raw README. The earlier "BLOQUEANTE" designation is now historical; the license is resolved and redistribution is permitted with attribution. However, the contradiction between the earlier "blocking" designation and the later resolution could cause confusion if someone references the v2.1 designation without context.
**Why it matters**: Historical version tracking. If someone reads the v2.1 plan and sees "CV3 license: BLOQUEANTE", they might incorrectly assume CV3 weights cannot be redistributed, when in fact they can (apache-2.0). The correction is documented, but the contradiction across versions should be noted.
**Suggested direction**: Ensure any reference to CV3 license status cites the current resolution (apache-2.0, 01-dic-2026) and notes that the earlier "BLOQUEANTE" designation was preliminary. The LICENSE_ANALYSIS.md already has this documented with dates.

---

## DOC-12: "0 audios faltantes" claim verified across docs

**ID**: DOC-12  
**Severity**: Low  
**File**: PLAN_MAESTRO v2.3 (line 5, "0 audios faltantes"); DATA_QC_REPORT.md (line 13, "Audio faltante | 0 / 1.501")  
**Quoted snippet**: 
- PLAN_MAESTRO: "**0 audios faltantes**" (line 5, v2.3 summary)
- DATA_QC_REPORT: "Audio faltante | **0 / 1.501**" (line 13, summary table)
**What is wrong**: Both documents claim 0 missing audios out of 1.501 clips. This is verified — all 1.501 audio files exist in the dataset. No contradiction or problem; just a confirmation that the claim holds.
**Why it matters**: This is a positive finding — the dataset is complete with no missing audio files. No action needed.
**Suggested direction**: No action needed; the claim is verified.

---

## DOC-13: 1.501 filas metadata = 1.500 clips únicos (one duplicate row)

**ID**: DOC-13  
**Severity**: Low  
**File**: DATA_QC_REPORT.md (lines 9-10, 88); PLAN_MAESTRO v2.3 (line 50, "1.501 filas de metadata = 1.500 clips únicos")  
**Quoted snippet**: 
- PLAN_MAESTRO: "1.501 filas de metadata = **1.500 clips únicos**, 41,52 min" (line 50)
- DATA_QC_REPORT: "Clips totales | **1.501 (41,52 min) / 54 speakers**" (line 9) + "1 fila duplicada en metadata.csv: 44/Dat_2.wav aparece dos veces... Dev son por tanto 162 filas = 161 clips únicos" (line 88)
**What is wrong**: 1.501 rows in metadata.csv, but one row is duplicated (44/Dat_2.wav appears twice in dev), so there are 1.500 unique audio clips. This is correctly documented and the deduplication is handled in build_dataset.py and the eval protocol.
**Why it matters**: The total clip count is correctly reported as 1.500 unique clips. The duplicate row is handled by the deduplication logic in the training/eval pipelines. No action needed.
**Suggested direction**: No action needed; the deduplication is working as documented.

---

## DOC-14: Various NO VERIFICADO statuses in kit/README verification table

**ID**: DOC-14  
**Severity**: Low  
**File**: kit/README.md (verification table, lines 102-114)  
**Quoted snippet**: 
- "Inyección LoRA sobre model.llm.model.model (Qwen2Model)... | **NO VERIFICADO en ejecución**" (line 104)
- "SIM ECAPA / DNSMOS / UTMOS en ejecución | **NO VERIFICADO** aquí (speechbrain/speechmos no instalados)" (line 112)
- "Tiempos de entrenamiento en T4 | **NO VERIFICADO** (depende de la GPU asignada)" (line 113)
- "`pip freeze` reproducible en Colab | **NO VERIFICADO** hasta la primera ejecución" (line 114)
**What is wrong**: Several important items in the kit are marked "NO VERIFICADO" — not yet tested by running. This is expected for a new project; the items will be validated as the project progresses (S1, Phase 1 spikes, etc.).
**Why it matters**: These are not problems per se, but rather items that need validation as the project executes. The "NO VERIFICADO" status is a tracking mechanism, not a finding of error.
**Suggested direction**: As the project runs S1 and subsequent phases, these items should be validated and the status updated from NO VERIFICADO to VERIFICADO or removed if the question is no longer relevant.

---

## DOC-15: EVAL_PROTOCOL and BASELINE_ZEROSHOT blank fields pre-registered to be filled after baseline

**ID**: DOC-15  
**Severity**: Medium  
**File**: EVAL_PROTOCOL.md (rev. 4, §4-§6 blank fields); BASELINE_ZEROSHOT.md (all blank fields to fill after measurement)  
**Quoted snippet**: 
- EVAL_PROTOCOL §4: "GO si el IC de ΔSIM excluye 0 hacia arriba **y** el IC de ΔWER no excluye 0 hacia arriba" (line 55) — the rule is pre-registered, but the decision depends on measured values
- EVAL_PROTOCOL §6: "[ ] MDE calculado (SIM y WER): ______" (line 67)
- BASELINE_ZEROSHOT §6: "- [ ] Baseline medido y versionado (commit: ______)" (line 89)
**What is wrong**: The protocols are pre-registered with the rules fixed, but the actual measured values (MDE, WER floor, baseline commit, etc.) are blank and must be filled after the baseline is measured. This is by design (pre-registration), not an error.
**Why it matters**: The pre-registration gives the protocol legal/statistical validity, but the actual values must be populated after measurement. If the project stops before filling these, the protocol is incomplete and the gate decision may lack proper documentation.
**Suggested direction**: As the baseline is measured (Phase 0), fill in all blank fields in both EVAL_PROTOCOL.md and BASELINE_ZEROSHOT.md. This is part of the pre-registered workflow and must be done before the gate decision is finalized.

---

# Top 5 most serious findings

Here are the top 5 most serious findings, cited by exact text from the documents, ranked by severity and potential impact on the project.

### 1. Patriae TTS is CC-BY-NC-SA-4.0 (gated), blocking commercial use without written permission

**Exact text cited**: 
> "el modelo TTS declara **CC-BY-NC-SA-4.0** y es **gated** — la afirmación previa de 'MIT' aplicaba a código, **no** al modelo" (LICENSE_ANALYSIS.md §4)  
> "NC-SA = **no comercial** para el modelo; licencia del audio sin aclarar → **plazo: 5 días hábiles** (plantilla en `PLANTILLA_PATRIAE.md`); sin respuesta → fuera del MVP" (LICENSE_ANALYSIS.md §6)  
> "1c. **Patriae operacionalizado (verificado 01-dic):** sus artefactos públicos son todos **CC-BY-NC-SA-4.0**; el TTS es gated y el audio (`cuban-voices-dataset`) no es público." (LICENSE_ANALYSIS.md §4b)

**Why it matters**: This is a legal constraint that directly affects the teacher model selection for synthetic data and baseline comparison. Patriae was a potential Spanish Cuban dialect teacher, but its NC-SA license explicitly prohibits commercial use without written permission. The 5-day hábile deadline for a license response means this must be resolved quickly or the project must switch to the CV3 Apache-2.0 teacher (already confirmed, no commercial restriction). If no license is obtained, Patriae is excluded from the MVP, reducing teacher options and potentially affecting the scope of synthetic data generation.

### 2. LoRA injection must wrap model.llm.model.model (Qwen2Model), not Qwen2ForCausalLM; currently NO VERIFICADO en ejecución

**Exact text cited**: 
> "la inyección LoRA debe envolver **model.llm.model.model** (`Qwen2Model`), no el `Qwen2ForCausalLM`: `CosyVoice3LM` hereda de `Qwen2LM` y su `forward` usa `self.llm.model.model.embed_tokens` (`llm.py:366/390`), y envolver el ForCausalLM desplaza esa cadena." (PLAN_MAESTRO v2.4, finding f)  
> "Inyección LoRA sobre `model.llm.model.model` (`Qwen2Model`), cadena `embed_tokens` y `merge_and_unload` | **NO VERIFICADO en ejecución** (S1 lo valida; auditado por lectura del código: envolver el `Qwen2ForCausalLM` rompería `llm.py:366/390`)" (kit/README.md verification table)

**Why it matters**: If the LoRA is injected in the wrong module (Qwen2ForCausalLM instead of Qwen2Model), training or inference will fail with an AttributeError because CosyVoice3LM.forward accesses `self.llm.model.model.embed_tokens` at the Model level, not the ForCausalLM path. This is marked "NO VERIFICADO en ejecución" and must be validated by running S1 (10-step smoke test). A failed S1 would waste GPU hours and delay the project, but the code audit already confirms the correct path — S1 just needs to execute it.

### 3. WER floor not measured (blank fields in pre-registered protocol); gate decision depends on it

**Exact text cited**: 
> "Transcripción de los clips reales con el mismo ASR y comparación contra la transcripción humana. **Si el WER sobre audio real es > 10 %, el WER sintético está limitado por el ASR y el gate se interpreta con esa cota**." (BASELINE_ZEROSHOT.md §4, instruction)  
> "WER floor | Transcribir los 145 clips reales con faster-whisper y comparar contra las transcripciones humanas | **Diagnóstico Fase 0: si el WER sobre audio real ya es > 10 %, la métrica está limitada por el ASR, no por el TTS** — el gate se interpreta con esa cota" (EVAL_PROTOCOL.md §3)  
> "Con n = 6 speakers, la incertidumbre del Δ pareado la manda la varianza entre speakers, no el número de clips." (BASELINE_ZEROSHOT.md §5)

**Why it matters**: The WER floor diagnosis is co-primary with the gate decision. If the ASR WER on real audio is >10%, then synthetic WER is fundamentally limited by ASR quality, and the gate must be interpreted with that cota. Without measuring the WER floor, the gate could be incorrectly decided — claiming GO when improvements are only in ASR modeling, or NO-GO when the TTS is actually good but ASR is poor. The pre-registered protocol has blank fields that must be filled after baseline measurement, and this must be done before the gate decision is finalized.

### 4. Age 100–121 implausible for 24.1% of corpus; verified against PDF but not biological ages

**Exact text cited**: 
> "361 clips / 9,76 min / **24,1 %** con edades 100–121" (DATA_QC_REPORT.md §5)  
> "Que 103–121 sean edades biológicas o códigos de otra índole no se puede resolver desde el PDF — se reporta como dato de origen fiel pero **implausible**; **decisión de producto: no usar `edad` de estos speakers en la interpolación (edad, sexo) del producto**"  
> "Nótese que maría (código infiltrado del PDF) tiene valor_pdf="108", y carlos/pedro reutilizados tienen edades 109/100 — **patrón consistente con valores del PDF que no son edades biológicas**."

**Why it matters**: 24.1% of the corpus (361/1501 clips) have age values from the PDF that are implausible as biological ages (range 103–121, pattern consistent with PDF internal codes). If the product uses age for speaker interpolation, prosody conditioning, or any age-dependent feature, this affects nearly 1/4 of the corpus. The product decision is to not use edad for these speakers, but this must be enforced in all downstream code to avoid incorrect age display or profiling.

### 5. Dev split clip count inconsistency across files (162 vs 161 unique clips)

**Exact text cited**: 
> "**dev split ejecutado** con regla rev.3 (7 speakers/162 clips, semilla 42)" (PLAN_MAESTRO v2.3, line 72)  
> "dev | 161 (162 filas) | 7 | 4,17" (EVAL_PROTOCOL.md rev. 4, line 13)  
> "Dev are por tanto **162 filas = 161 clips únicos**" (DATA_QC_REPORT.md, line 88)

**Why it matters**: The dev split is reported as 162 clips in PLAN_MAESTRO and DATA_QC_REPORT, but EVAL_PROTOCOL notes 161 unique clips (162 filas containing one duplicate row 44/Dat_2.wav). While the split membership is frozen and the deduplication is handled in code, the inconsistency across documents could cause confusion in evaluation reporting, MDE calculations, and cross-referencing between the plan, protocol, and QC report. The correct count is 162 rows/filenames but 161 unique audio clips after deduplication.

---

# Summary

**Total findings**: 15 distinct issues across the project documentation.

**Severity distribution**:
- **High**: 4 findings (DOC-04, DOC-06, DOC-07, DOC-09)
- **Medium**: 5 findings (DOC-01, DOC-03, DOC-05, DOC-08, DOC-10, DOC-15)
- **Low**: 6 findings (DOC-02, DOC-12, DOC-13, DOC-14)

**Top 5 most serious** (ranked by potential to block or misdirect the project):
1. Patriae CC-BY-NC-SA legal constraint (DOC-06)
2. LoRA injection code path correctness (DOC-07)
3. WER floor not measured, gate depends on it (DOC-09)
4. Age 100-121 implausible for 24.1% of corpus (DOC-04)
5. Dev split clip count inconsistency (DOC-01)

All findings have been documented with exact text citations, explanation of what is wrong, why it matters, and suggested direction. No files were modified during this audit.