# DATASETS DE AUDIO PARA VOZLATAM

> **Fecha de revisión:** 29-nov-2026.  
> **Objetivo:** recopilar **todos los datasets de audio verificados** que pueden servir para construir/evaluar VozLatam LatAm, separar **habla para acento** de **habla conversacional** y de **ruido para limpieza/robustez**, explicar cómo explotarlos al máximo y listar limitaciones reales.  
> **Regla de evidencia:** este documento **no inventa tamaños, etiquetas, licencias ni capacidades**. Lo que no se pudo confirmar en una fuente primaria se marca como **NO VERIFICADO**. No se garantiza exhaustividad absoluta de Internet.

---

## 0. Resumen ejecutivo

| Necesidad | Mejores datasets verificados | Uso para VozLatam |
|---|---|---|
| **Acento LatAm antes de conversación** | OpenSLR `SLR61/71/72/73/74/75`, Common Voice Spanish, FLEURS `es_419`, CML-TTS Spanish | Fase A: aprender español por país/variedad antes de conversación |
| **País etiquetado** | OpenSLR país por dataset (`SLR61` Argentina, `SLR71` Chile, `SLR72` Colombia, `SLR73` Perú, `SLR74` Puerto Rico, `SLR75` Venezuela) | No mezclar todo como `es` genérico; preservar `country` |
| **Cubano** | VozLatam privado santiaguero + Patriae `Voces Cubanas` (modelo TTS, no dataset público verificado) | Cubano fuerte, pero no representa LatAm completo |
| **Conversacional** | `CALLHOME Spanish` `LDC96S35` + transcripts `LDC96T17`, `TEDx Spanish` `SLR67` | Fase B/C; `CALLHOME` es teléfono 8 kHz restringido; `TEDx` es monólogo no-comercial/no-derivativo |
| **Teléfono** | `CALLHOME Spanish` | Robustez conversacional y diarización; **no ideal para TTS limpio** |
| **Ruido / reverb / separación** | MUSAN `SLR17`, RIR/noise `SLR28`, `DNS Challenge`, VoiceBank, WHAM!, WHAMR!, LibriMix, FUSS | Limpieza y aumentación; **no son habla LatAm** |
| **Fácil + permisivo + TTS + conversacional + país LatAm** | **No encontré ningún dataset público que cumpla todo a la vez.** | Combinar público + corpus propio consentido + sintético filtrado |

**Conclusión:** hay públicos para **acento**, pero **conversación LatAm por país + calidad TTS + licencia permisiva** sigue siendo el cuello de botella.

---

## 1. Dataset privado propio: VozLatam santiaguero

### Qué es

Corpus privado conversacional santiaguero real, con audios WAV y transcripciones `.doc`, extraído y organizado por `organizar_dataset.py`. No es un dataset público externo; es tu activo propio si tu consentimiento/licencia lo permite.

### Datos medidos en este repo

| Campo | Valor |
|---|---:|
| Clips totales con audio | **1.501** |
| Audio curado total | **41,52 min** |
| Duración mediana | **1,3345 s** |
| Clips `<3 s` | **88 %** |
| Clips `≥1,5 s` | **28,9 min** |
| Speakers | **54** |
| Sexo | **29 M / 25 H** |
| Edades | **18–121 años**, **51 edades únicas** medidas |
| Train | **1.356 clips / 48 speakers** |
| Eval | **145 clips / 6 speakers** |
| Utterances sin audio | **4.815** |
| Infiltrados sin edad real | **14 clips** (`berta`, `fátima`; `es_infiltrado=True`) |
| Base académica original | `Muñoz Alvarado (2019)`, **26 h** grabaciones santiagueras; `INVESTIGACION_VOZLATAM.md` |

### Qué te sirve

- **Conversación santiaguera real**, no lectura de estudio.
- Prosodia, pausas, risas, interrupciones, velocidad, léxico cubano.
- Speaker-disjoint real y `speaker_id`.
- Metadata útil: `short_name`, `utt_num`, `speaker_id`, `speaker_code`, `nombre`, `edad`, `sexo`, `texto`, `archivo`, `duracion`, `es_infiltrado`, `valor_edad_original`.
- Referencias por voz para zero-shot y adapter cubano.
- **4.815 utterances sin audio** no sirven como horas de entrenamiento TTS, pero sirven para text-normalization, diccionario, corpus lingüístico, LLM y prompts/textos para sintético si no rompen anti-fuga.

### Cómo explotarlo al máximo

1. Usar como **ancla cubana/santiaguera**, no como representación LatAm.
2. Limpiar `None/unknown` y decidir si los **14 infiltrados** van fuera del entrenamiento principal.
3. Mantener **raw + enhanced + separated**, no destruir originales.
4. Extraer **single-speaker segments**, evitar solapes; revisar `cross-talk`.
5. Preservar backchannels/risas si el objetivo es conversación.
6. Speaker-disjoint por país/variante y por speaker; no contaminar eval con sintético.
7. Combinar con públicos LatAm como **replay** con peso bajo; no dejar que 1.501 clips ahoguen países pequeños.

### Limitaciones

- **41,52 min** es poco para LatAm completa.
- **88 % clips <3 s**; pocos clips largos para prosodia sostenida.
- Principalmente santiaguero; no cubre otros países/variantes cubanas.
- **Consentimiento/licencia real debe verificarse**; no asumir que se puede redistribuir audio raw ni modelo fusionado.
- La base original de **26 h** no equivale a **26 h públicas** ni a **26 h verificadas en este repo**.
- Metadata `accent/country` no debe inventarse; revisar calidad transcripciones.

**Fuente local:** `DTset_organizado/metadata.csv`, `DTset_organizado/speakers.csv`, `DTset_organizado/train.txt`, `DTset_organizado/eval.txt`, `README.md`, `ANALISIS_DATASET.md`, `INVESTIGACION_VOZLATAM.md`.  
**Original académica:** Muñoz Alvarado (2019). *Entonación coloquial santiaguera*. Santiago de Cuba: Ediciones Centro de Lingüística Aplicada. ISBN 978-959-7174-35-6. (`INVESTIGACION_VOZLATAM.md` §10).

---

## 2. Habla pública LatAm / Cubana para acento básico

### 2.1 Mozilla Common Voice Spanish

**Fuente:** Mozilla Data Collective `https://mozilladatacollective.com`; stale HF `mozilla-foundation/common_voice_17_0`.  
**Estado verificado:** HF dice: *“Effective October 2025, Mozilla Common Voice datasets are now exclusively available through Mozilla Data Collective.”*

#### Qué es

Corpus comunitario multilingüe. Spanish existe, con habla validada y metadata de usuario si el download actual la incluye. **No confirmé que todos los clips sean conversación.**

#### Qué te sirve

- **Habla leída validada** en gran escala.
- `locale`, `accent`, `accent_name`, `age`, `gender`, `client_id`, etc. cuando presentes.
- Países/variantes **si aparecen en metadata actual**, por ejemplo accentos cubanos/latinoamericanos; **no asumir `country`**.
- Minado de referencias, replay, acento, augmentation, transcript/text corpus.
- Si tu versión actual separa españoles LatAm/países, filtrar por esos campos; verificar en `validated.tsv`.

#### Cómo explotarlo al máximo

1. Descargar versión actual desde **MDC**, no depender de `common_voice_17_0` stale.
2. Filtrar `locale=es`, `accent`, calidad, `client_id`, duplicados, texto repetido.
3. Normalizar `country` **solo** si el dato lo confirma; `accent != country`.
4. Speaker-disjoint por `client_id`; no usar mismo `client_id` en train/eval.
5. Mantener raw; synthetic solo desde train.
6. Mezclar por país/variante para evitar dominancia.

#### Limitaciones

- **Licencia actual NO VERIFICADA aquí.** Common Voice ha sido CC0 históricamente, pero esta revisión no pudo extraer licencia actual de MDC; confirmar términos descarga.
- **No es conversacional garantizado.**
- `accent` incompleto/no estandarizado; **no etiqueta país fiable por clip** confirmada.
- Calidad variable; validación comunitaria no garantiza TTS.
- No hay eval pública automática completa; crear tu propio eval speaker-disjoint.

**Referencias:** `https://mozilladatacollective.com`, `https://huggingface.co/datasets/mozilla-foundation/common_voice_17_0/raw/main/README.md`, MDC FAQ `community.mozilladatacollective.com/faq-can-i-get-the-common-voice-or-other-mdc-datasets-from-other-platforms-like-github-or-hugging-face/`.

---

### 2.2 Google FLEURS — español LatAm `es_419`

**Fuente:** `https://huggingface.co/datasets/google/fleurs`, raw README.  
**ID:** `google/fleurs`, config `es_419`.

#### Qué es

FLEURS, benchmark **XTREME-S** para habla. **Task: automatic-speech-recognition**. **License: CC-BY-4.0**. Metadata incluye `transcription`, `raw_transcription`, `gender`, `lang_id`, `language`, `lang_group_id`, `num_samples`, `audio`, `path`, `id`. Audio **16 kHz**.

#### Qué te sirve

- `es_419` = **español de América Latina**.
- **No da país por clip.**
- Habla/transcripción para replay, evaluación cross-variety, accent básico.
- No es conversacional; no es teléfono.
- `spa` también aparece como idioma, pero usar `es_419` para LatAm según card.

#### Cómo explotarlo al máximo

1. Usar `es_419` como **replay/eval LatAm general**.
2. No mezclar `es_419` con país conocido si no se verifica país.
3. No usar como conversacional.
4. Separar eval fijo; no entrenar sobre eval y luego medirla.

#### Limitaciones

- **Lectura**, no conversación.
- **No country label** verificado.
- 16 kHz, no garantiza calidad TTS 24 kHz.
- No sustituye país/variante propia.

**Referencias:** `https://huggingface.co/datasets/google/fleurs/raw/main/README.md`.

---

### 2.3 OpenSLR LatAm por país — `SLR61`, `SLR71`, `SLR72`, `SLR73`, `SLR74`, `SLR75`

Todos son **OpenSLR**, **Category: Speech**, **CC-BY-SA 4.0**, WAV + TSV `line_index.tsv`, transcripción, audio manually quality checked pero puede tener errores. Paper asociado: *Crowdsourcing Latin American Spanish for Low-Resource Text-to-Speech* (LREC 2020). **No son conversacionales.**

| ID | País/región | Tamaño verificado | Notas |
|---|---|---|---|
| **SLR61** | **Argentina**, Buenos Aires | **5.739 recordings** | Incluye mensajes meteorológicos `Argentinian Spanish` + **90 `Peninsular Spanish`**; filtrar peninsular |
| **SLR71** | **Chile** | No confirmado | Chilean Spanish |
| **SLR72** | **Colombia** | No confirmado | Colombian Spanish; página dice “Columbian Spanish”, pero país es Colombia |
| **SLR73** | **Perú** | No confirmado | Peruvian Spanish |
| **SLR74** | **Puerto Rico** | No confirmado | Puerto Rico Spanish; **no país LatAm independiente pero hispanohablante** |
| **SLR75** | **Venezuela** | No confirmado | Venezuelan Spanish |

#### Qué te sirve

- **País por dataset**, claro.
- Habla transcrita de voluntarios, alta calidad indicada.
- Fase **acento básico** antes de conversación.
- Entrenamiento/replay por país; no usar como eval santiaguero.

#### Cómo explotarlo al máximo

1. Crear `country` manual por dataset; no depender de `client_id`.
2. `SLR61`: separar Buenos Aires vs `Peninsular Spanish`.
3. Speaker-disjoint si `line_index.tsv` trae IDs; inspeccionar si `FileID` permite agrupar por speaker. **No confirmado automático speaker_id**; no asumir.
4. Balancear tamaño por país; peso por país, no por número de clips.
5. Revisar transcripts y audio QC.

#### Limitaciones

- **CC-BY-SA 4.0**: atribución + share-alike; revisar obligaciones si distribuyes derivados.
- **Habla leída**, no conversación.
- No hay metadatos de emoción/rol.
- No todos los tamaños verificados.
- País por dataset, **no por clip**.
- Speaker IDs no confirmados en la card.

**Referencias:** `https://openslr.org/61/`, `https://openslr.org/71/`, `https://openslr.org/72/`, `https://openslr.org/73/`, `https://openslr.org/74/`, `https://openslr.org/75/`, paper `https://www.aclweb.org/anthology/2020.lrec-1.801`, `https://github.com/googlei18n/language-resources/issues`.

---

### 2.4 CIEMPIESS-UNAM — México

**Fuente:** `https://www.ciempiess.org/about`.  
**Nombre:** `CIEMPIESS Corpus`, *“Corpus de Investigación en Español de México del Posgrado de Ingeniería Eléctrica y Servicio Social”*.  
**Country:** **México**, no LatAm completa.  
**Open source:** proyecto dice *“develop and share free and open-source tools for speech processing in Spanish”* y contribuir a tecnologías para México/LatAm.

#### Qué te sirve

- Mexican Spanish real.
- Complemento para México antes de conversación.

#### Limitaciones / NO VERIFICADO

- **Conversacional vs lectura no confirmado**.
- **Tamaño no confirmado**.
- **Licencia exacta no confirmada**.
- **URL de descarga no verificada**.
- No confirma speaker metadata/country por clip.

**Referencias:** `https://www.ciempiess.org/about`, `https://www.ciempiess.org`.  
**No incluir como garantía:** `CIEMPIESS-LIGHT`, `CIEMPIESS-BALANCE`, `CIEMPIESS-MOTRICIDAD`, etc. no verificados.

---

### 2.5 CIEMPIESS-PNPD — diccionario, no audio

**Fuente:** `https://www.ciempiess.org/articulo/12/releasing-of-the-ciempiess-pnpd-in-the-opencor2019-conference`.  
**Qué es:** `CIEMPIESS Proper-Names Pronouncing Dictionary`, **>200.000 entradas**, recurso fonético/pronunciación.  
**No es dataset de audio**; sirve para normalización/pronunciación, no entrenar voz. **Licencia no verificada aquí.**  
**Recurso lista:** `opencor.gitlab.io/corpora-list/`.  
**No es conversacional.**

---

### 2.6 CML-TTS Spanish — `SLR146`

**Fuente:** `https://openslr.org/146/`.  
**Qué es:** **CML-TTS**, *“Multilingual Dataset for Speech Synthesis in Low-Resource Languages”*.  
**Tipo:** **TTS**, audiolibros **reading** desde **LibriVox2**, books public domain desde Project Gutenberg.  
**Spanish file:** `cml_tts_dataset_spanish_v0.1.tar.bz`.  
**Sample rate:** **24 kHz**.  
**License:** **CC-BY 4.0**.  
**Checksums:** OpenSLR lista `md5sum`; debe verificarse tras descarga.

#### Qué te sirve

- Material **TTS**, no solo ASR.
- Habla leída, posible multi-speaker según audiolibros, sin conversación confirmada.
- 24 kHz adecuado a CosyVoice.

#### Limitaciones

- **No confirma LatAm** ni país por clip.
- **No conversacional**.
- No confirma duración exacta Spanish.
- Habla de audiolibros/prosodia narrada, no santiaguera.
- Atribución + verificar variante española.

**Referencias:** `https://openslr.org/146/`; cita BibTeX listada en OpenSLR.

---

### 2.7 Patriae `Voces Cubanas` — relacionado con modelo, no raw dataset público confirmado

**Fuente:** `https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`.

| Campo verificado | Valor |
|---|---|
| Modelo | Patriae TTS español acento cubano, F5-TTS base `F5TTS_Base (model_1200000.pt)` |
| Dataset nombrado | `Voces Cubanas` |
| Muestras | **2.820** |
| Duración | **~5 horas** |
| Duración media | **6.4 s** |
| Audio | WAV **24-bit 24 kHz mono** |
| Speakers | múltiples hombres/mujeres, diversas provincias |
| Textos | obras literarias cubanas + universales; lista 8 obras |
| Conversacional | **No**; grabaciones limpias estudio y textos literarios |
| Licencia modelo | **MIT** en card |
| Licencia dataset | **No confirmada** |
| Licencia base F5-TTS | F5-TTS original separado; **no mezclar automáticamente**; ver `SWivid/F5-TTS`: código MIT / pesos CC-BY-NC |

#### Qué te sirve

- Teacher cubano para synthetic data, si su uso está permitido.
- Cuban Spanish base, no LatAm completo.
- Referencias cubanas.

#### Limitaciones

- **No es raw dataset público verificado**; es model card.
- **No conversacional**.
- `Voces Cubanas` raw download/licencia no verificado.
- `MIT` del modelo no prueba licencia del dataset subyacente.
- `F5-TTS` pesos base CC-BY-NC; revisar compatibilidad.

**Referencias:** `https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`, `https://github.com/SWivid/F5-TTS`, `https://arxiv.org/abs/2410.06885`.

---

## 3. Habla conversacional / espontánea

### 3.1 CALLHOME Spanish Speech `LDC96S35` + transcripts `LDC96T17`

**Fuente:** `https://catalog.ldc.upenn.edu/LDC96S35`, `https://catalog.ldc.upenn.edu/LDC96T17`, lexicon `https://catalog.ldc.upenn.edu/LDC96L16`.  
**IDs reales verificados:** speech `LDC96S35`, transcripts `LDC96T17`, lexicon `LDC96L16`.

#### Qué es

- **~38 horas**.
- **120 conversaciones telefónicas no guionizadas** (`unscripted telephone conversations`) entre hispanohablantes nativos.
- Llamadas originadas en **North America** y dirigidas a ubicaciones en el extranjero.
- Temas propios; la mayoría llama a familia/amigos.
- Hasta **30 min** por llamada.
- **8 kHz u-law SPHERE compressed with SHORTEN**.
- Train/dev/eval; algunos SPHERE corregidos actualización 2018.
- **Transcripts separados** `LDC96T17`.
- `CALLHOME Spanish` parte de serie CALLHOME; no confundir con otros idiomas de la serie.

#### Qué te sirve

- **Conversación real**, no lectura.
- Diarización, solapes, turnos, acústica telefónica, robustez.
- Train/dev + eval subset.
- Base conversacional antes de fine-tuning conversacional, si licencia permite.
- Combinar con audio limpio de otras fuentes.

#### Cómo explotarlo al máximo

1. **No entrenar TTS limpio solo con esto.**
2. Usar como **augmentación/replay** + paquete acústico limpio.
3. Diarizar, separar single-speaker; excluir segmentos solapados si objetivo es voz limpia.
4. Probar raw vs enhanced vs source-separated vs mixed.
5. **8 kHz no permite recuperar 24 kHz real.**
6. Validar transcripts contra ASR actual y muestra humana.
7. Crear eval separado; no mezclar train/eval de LDC.

#### Limitaciones

- **No gratis confirmado**; LDC `View Fees`, requiere acceso/licencia. No declarar CC.
- **No etiqueta país por clip.**
- Nativo hispanohablante, **no específicamente LatAm**, ni por país.
- **8 kHz**, no TTS de estudio.
- Ruido telefónico, solapes, family/private content; revisar privacidad.
- Transcripciones separadas y posibles errores.

---

### 3.2 TEDx Spanish Corpus `SLR67`

**Fuente:** `https://openslr.org/67/`.  
**ID:** `SLR67`.

#### Qué es

- Spanish desde TEDx.
- **24 h**.
- Habla **espontánea** de varios expositores.
- **Monólogo, no diálogo.**
- Transcripciones lowercase sin puntuación.
- Mayormente hombres.
- Collected process parcialmente UNAM México City + CIEMPIESS-UNAM; cita `Mexico City`.
- **CC-BY-NC-ND-4.0**.

#### Qué te sirve

- Habla espontánea real.
- No país por hablante.
- **México como lugar de recolección**, no `country=MX` por clip confirmado.

#### Limitaciones

- **No comercial.**
- **No derivados.** No sirve para fine-tuning que produce modelo derivado si se interpreta ND estrictamente.
- No conversación multi-parlante.
- Transcripts sin puntuación; necesita limpieza pero **ND limita redistribución**, no necesariamente uso interno; revisar legal.
- Gender imbalance.
- No confirma calidad TTS.

**Conclusión:** útil para investigación no comercial si se permiten transformaciones; **no recomendado para tu modelo comercial**.

---

### 3.3 No encontrado / NO VERIFICADO conversacional LatAm

No se pudo verificar con fuente primaria accesible un dataset que sea simultáneamente:

- **conversacional/diarizado multi-parlante**;
- **LatAm por país por clip**;
- **gratis**;
- **licencia permisiva**;
- **calidad TTS**;
- **transcrito**.

Tampoco se verificó **`Common Voice Spontaneous Speech` español**. No lo incluyas como hecho; buscar manualmente en **Mozilla Data Collective**.

**Fisher Spanish**, **CALLFRIEND Spanish**, **C-ORAL-ROM**, **C-ORAL-ES**, etc. no se incluyen como verificados porque no se pudieron revisar licencias/tamaños primarios en esta revisión.

---

## 4. Español general / no LatAm por país

### 4.1 VoxPopuli Spanish `ES`

**Fuente:** `https://huggingface.co/datasets/facebook/voxpopuli`, raw README.  
**ID:** `facebook/voxpopuli`, config `es`.  
**Language:** Spanish `es`.  
**Spanish transcribed hours:** **166 h**.  
**Spanish speakers:** **305**.  
**Audio:** **16 kHz**.  
**Source:** European Parliament recordings 2009–2020.  
**License:** `cc0-1.0` + `other`; raw dice dataset CC0 + revisar European Parliament legal notice.  
**Metadata:** `audio_id`, `language`, `audio`, `raw_text`, `normalized_text`, `gender`, `speaker_id`, `is_gold_transcript`, `accent`.  
**Speakers:** EU officials, not necessarily LatAm.  
**Speaking style:** spontaneous parliamentary speech + forced alignment; **not guaranteed conversational dialogue**.

#### Qué te sirve

- Replay multilingüe español.
- **No conversación LatAm.**
- No country label fiable por país LatAm.

**Referencias:** `https://huggingface.co/datasets/facebook/voxpopuli`, `https://github.com/facebookresearch/voxpopuli`, `https://arxiv.org/abs/2101.00390`, `https://www.europarl.europa.eu/legal-notice/en/`.

---

### 4.2 Multilingual LibriSpeech Spanish `MLS`

**Fuente:** `https://huggingface.co/datasets/facebook/multilingual_librispeech`, raw README; `https://openslr.org/94`.  
**ID:** `facebook/multilingual_librispeech`, config `spanish`.  
**Qué es:** MLS, read audiobooks LibriVox, no conversación.  
**Spanish hours:** **917.68 h train** + **9.99 h dev** + **10 h test** según card.  
**Spanish speakers train:** **36 M / 50 F** + eval stats según card.  
**Audio:** **16 kHz**.  
**Tasks:** ASR + `text-to-speech` + `text-to-audio` según card.  
**License:** `cc-by-4.0`; raw dice **Public Domain + CC-BY-4.0**, revisar.  
**Metadata:** `audio`, `original_path`, `begin_time`, `end_time`, `transcript`, `audio_duration`, `speaker_id`, `chapter_id`, `file`, `id`.  
**Country:** no confirmado.

#### Qué te sirve

- **Volumen grande español.**
- Speaker IDs.
- TTS posible, no conversación.
- Pretraining/replay, no acento LatAm garantizado.

**Referencias:** `https://huggingface.co/datasets/facebook/multilingual_librispeech`, `https://arxiv.org/abs/2012.03411`, `https://openslr.org/94`.

---

### 4.3 MediaSpeech Spanish `SLR108`

**Fuente:** `https://openslr.org/108/`, repo `https://github.com/NTRLab/MediaSpeech`, file `ES.zip`.  
**ID:** `SLR108`.  
**Qué es:** MediaSpeech Spanish.  
**Spanish hours:** **10 h**.  
**Source:** short segments automatically extracted from YouTube media videos + manual transcription + processing.  
**Purpose:** testing **ASR**, not TTS.  
**License:** **CC-BY-4.0**.  
**Country:** no confirmado.  
**Conversational:** no garantizado.

#### Qué te sirve

- ASR eval / replay.
- **No recomendado como audio limpio TTS** sin QC fuerte.

**Referencias:** `https://openslr.org/108/`, `https://arxiv.org/abs/2103.16193`.

---

## 5. Audio para limpieza, noise robustness y source separation

Estos datasets **no son habla española LatAm** ni sirven para aprender acento. Sirven para entrenar/probar **speech enhancement, denoising, source separation, reverb robustness**. Usar con **raw + enhanced + mixed**, no reemplazar habla real por limpia sintética sin evaluar.

### 5.1 Datasets verificados por nombre/fuente

| Dataset | Fuente verificada | Uso |
|---|---|---|
| **MUSAN `SLR17`** | `https://openslr.org/resources.php`, `https://openslr.org/17/` | corpus audio con **music, speech, noise**; aumentación/noise; no habla LatAm |
| **Room Impulse Response and Noise Database `SLR28`** | `https://openslr.org/resources.php`, `https://openslr.org/28/` | **simulated + measured RIR**, noise; 16 kHz 16-bit; reverb/noise augmentation; no habla LatAm |
| **Simulated Room Impulse Response Database `SLR26`** | `https://openslr.org/resources.php`, `https://openslr.org/26/` | RIR simulado; reverb augmentation |
| **Aachen Impulse Response Database `SLR20`** | `https://openslr.org/resources.php`, `https://openslr.org/20/` | RIR; reverb augmentation |
| **Microsoft DNS Challenge** | `speechbrain` recipe `recipes/DNS`; `denoiser` DNS; `asteroid` `egs/dns_challenge` | speech enhancement/noise suppression; no Spanish garantizado |
| **VoiceBank** | `speechbrain` recipe `recipes/Voicebank` | speech enhancement benchmark; no Spanish garantizado |
| **Valentini** | `denoiser` `launch_valentini.sh`, `egs/val` | speech enhancement; no Spanish garantizado |
| **WHAM!** | `speechbrain` `recipes/WHAMandWHAMR`, `asteroid` `egs/wham` | noisy speech separation; no Spanish garantizado |
| **WHAMR!** | `speechbrain` `recipes/WHAMandWHAMR`, `asteroid` `egs/whamr` | noisy + reverberant speech separation; no Spanish garantizado |
| **LibriMix** | `asteroid` `egs/librimix`; `speechbrain` `recipes/LibriMix` | source separation; no Spanish garantizado |
| **FUSS** | `asteroid` `data/fuss_dataset.py` | sound separation; no Spanish conversacional garantizado |
| **RNNoise noise/RIR data** | `xiph/rnnoise` README | `background_noise.sw`, `foreground_noise.sw`, `rnnoise_contributions.tar.gz`, `measured_rirs-v2.tar.gz`; para entrenar enhancer; no Spanish TTS |

### Limitaciones

- No garantizan español.
- No son datasets de voz LatAm.
- Licencias deben revisarse por dataset/modelo, no inferirse de la toolkit.
- Calidad de limpieza no implica mejor TTS.

**Referencias:** `https://openslr.org/resources.php`, `https://github.com/speechbrain/speechbrain`, `https://github.com/asteroid-team/asteroid`, `https://github.com/facebookresearch/denoiser`, `https://github.com/xiph/rnnoise`, `https://github.com/microsoft/DNS-Challenge`.

---

## 6. Cómo explotarlos al máximo para VozLatam LatAm

### 6.1 Orden recomendado

```text
0. QC + licencia + metadata
1. CosyVoice 3 base
2. Fase A — ACENTO:
   public LatAm read speech + Common Voice + FLEURS + CML-TTS + VozLatam real
   replay por país + eval speaker-disjoint por país
3. Fase B — ROBUSTEZ:
   CALLHOME + telefonía propia + ruido/reverb datasets
   raw + enhanced + source-separated + noise augmentation
4. Fase C — CONVERSACIÓN:
   corpus conversacional propio por país + diarización + single-speaker
   preservar turnos/backchannels + synthetic filtered + eval conversacional
5. Modelo LatAm + adapters país/variante
```

### 6.2 Maximizar datos escasos

- **No tratar país = idioma.** Preservar `country`, `region`, `accent`, `variant`, `native_country`, `residence_country`.
- **No mezclar Cuba santiaguero como LatAm general.**
- **No entrenar solo con dataset más grande.** Balancear país/variante; caps por país; oversampling países pequeños.
- **No usar eval en synthetic.** Anti-fuga texto + speaker + referencias.
- **No romper speaker-disjoint.** `client_id`, `speaker_id`, `native_country` etc.
- **No usar outputs sin licencia.** Dataset original + tool license + model license + output license + output training rights.
- **No inferir country/accent si no está etiquetado.** Crear metadata manual verificada o `unknown`.
- **No borrar raw.** `raw`, `enhanced`, `separated`, `augmented`, `synthetic`.
- **No limpiar todo.** En conversación, preservar risas, respiraciones, pausas, backchannels si son objetivo.
- **No dejar ruido/solapes pasar.** Single-speaker para TTS, diarización para conversación.
- **No confiar en transcripts.** WER ASR + sample manual.
- **No confiar en enhancer.** `raw vs enhanced vs mixed` + downstream TTS metrics.
- **No solo habla leída.** Lectura = acento; conversación = prosodia real.
- **No solo datos propios.** Público + propio + sintético filtrado.
- **No solo sintético.** Real anchor + quality gates + max rounds + drift checks.

### 6.3 Evaluación que te falta añadir

| Benchmark | Por qué |
|---|---|
| `BASELINE_ZEROSHOT.md` | Medir CosyVoice3 base antes de entrenar |
| Eval speaker-disjoint **por país/variante** | No medir solo santiaguero |
| `EVAL_PROTOCOL.md` | WER normalización, SIM refs, UTMOS, MOS panel, RTF/latencia |
| `DATA_QC_REPORT.md` | Clips filtrados, ruido, solapes, transcript errors, speaker outliers |
| `LICENSE_ANALYSIS.md` | Dataset + base + teacher + LoRA + output |
| Raw vs enhanced vs mixed | Probar limpieza real |
| Conversational eval | Turn-taking, solapes, backchannels no solo WER |

**Métricas:** WER/Whisper; ECAPA/WavLM speaker similarity; UTMOS/DNSMOS/NISQA; human MOS por país; RTF/latency; diarization accuracy; conversation quality; speaker-disjoint. Para limpieza: PESQ/POLQA, STOI/ESTOI, SI-SDR, SNR si hay referencia; DNSMOS/UTMOS si no.

---

## 7. Limitaciones globales (no negociables)

1. **No hay public + conversational + country-labeled + permissive + TTS-quality + LatAm-completo dataset encontrado.**
2. **No hay public Cuban conversational dataset verificado** equivalente a VozLatam; Patriae es Cuban TTS no conversacional.
3. **No hay garantía `country` en Common Voice**; `accent` no es país.
4. **OpenSLR country sets son país por dataset, no conversacional.**
5. **FLEURS `es_419` no es país.**
6. **CALLHOME no es gratis confirmado, no país por clip, no LatAm-only, 8 kHz no-TTS.**
7. **TEDx Spanish no comercial/no derivatives.**
8. **CML-TTS no LatAm confirmado.**
9. **CIEMPIESS licencia/conversacional no verificada.**
10. **Patriae raw `Voces Cubanas` no verificado; model MIT no implica dataset MIT.**
11. **F5-TTS pesos base CC-BY-NC no es libre comercial automático.**
12. **Speech enhancement no recupera bandwidth perdido ni garantiza mejor TTS.**
13. **Ruido/separación datasets no son habla LatAm.**
14. **No se verificó exhaustividad total Internet; websearch bloqueado en algunas consultas; revisar MDC/OpenSLR/LDC manualmente.**
15. **Licencias pueden cambiar; releer términos antes de entrenar/redistribuir.**

---

## 8. Referencias primarias

### Dataset privado / proyecto

- `DTset_organizado/metadata.csv`
- `DTset_organizado/speakers.csv`
- `DTset_organizado/train.txt`
- `DTset_organizado/eval.txt`
- `README.md`
- `ANALISIS_DATASET.md`
- `INVESTIGACION_VOZLATAM.md`
- `PLAN_MAESTRO_VOZLATAM.md`

### Common Voice / MDC

- `https://mozilladatacollective.com`
- `https://huggingface.co/datasets/mozilla-foundation/common_voice_17_0/raw/main/README.md`
- `https://community.mozilladatacollective.com/faq-can-i-get-the-common-voice-or-other-mdc-datasets-from-other-platforms-like-github-or-hugging-face/`

### FLEURS

- `https://huggingface.co/datasets/google/fleurs`
- `https://huggingface.co/datasets/google/fleurs/raw/main/README.md`

### OpenSLR

- `https://openslr.org/resources.php`
- `https://openslr.org/61/`
- `https://openslr.org/71/`
- `https://openslr.org/72/`
- `https://openslr.org/73/`
- `https://openslr.org/74/`
- `https://openslr.org/75/`
- `https://openslr.org/146/`
- `https://openslr.org/67/`
- `https://openslr.org/108/`
- `https://openslr.org/94/`
- `https://openslr.org/17/`
- `https://openslr.org/28/`
- `https://openslr.org/26/`
- `https://openslr.org/20/`
- `https://www.aclweb.org/anthology/2020.lrec-1.801`
- `https://github.com/googlei18n/language-resources/issues`

### CIEMPIESS

- `https://www.ciempiess.org`
- `https://www.ciempiess.org/about`
- `https://www.ciempiess.org/articulo/12/releasing-of-the-ciempiess-pnpd-in-the-opencor2019-conference`
- `https://www.ciempiess.org/articulo/16/updated-transcriptions-for-ciempiess-test`
- `https://www.ciempiess.org/articulo/13/librivox-spanish-corpus-published-by-ldc`
- `https://opencor.gitlab.io/corpora-list/`

### CALLHOME / LDC

- `https://catalog.ldc.upenn.edu/LDC96S35`
- `https://catalog.ldc.upenn.edu/LDC96T17`
- `https://catalog.ldc.upenn.edu/LDC96L16`

### VoxPopuli / MLS

- `https://huggingface.co/datasets/facebook/voxpopuli`
- `https://github.com/facebookresearch/voxpopuli`
- `https://arxiv.org/abs/2101.00390`
- `https://www.europarl.europa.eu/legal-notice/en/`
- `https://huggingface.co/datasets/facebook/multilingual_librispeech`
- `https://arxiv.org/abs/2012.03411`

### Patriae / F5-TTS

- `https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`
- `https://github.com/SWivid/F5-TTS`
- `https://arxiv.org/abs/2410.06885`

### CML-TTS

- `https://openslr.org/146/`

### MediaSpeech

- `https://openslr.org/108/`
- `https://github.com/NTRLab/MediaSpeech`
- `https://arxiv.org/abs/2103.16193`

### Limpieza / separación

- `https://github.com/speechbrain/speechbrain`
- `https://github.com/asteroid-team/asteroid`
- `https://github.com/facebookresearch/denoiser`
- `https://github.com/xiph/rnnoise`
- `https://github.com/Rikorose/DeepFilterNet`
- `https://github.com/microsoft/DNS-Challenge`

---

## 9. Estado de verificación

**Revisión secundaria realizada:** se re-visitaron fuentes para FLEURS, Common Voice notice, OpenSLR `SLR61/71/72/73/74/75/146/67/108`, CML-TTS, VoxPopuli, MLS, CALLHOME, Patriae, CIEMPIESS, F5-TTS y herramientas de limpieza. **No se inventaron URLs, tamaños, etiquetas ni licencias.** Cuando no se pudo confirmar, se marcó `NO VERIFICADO`.

**Pendiente manual antes de usar:** revisar actual `validated.tsv` de Common Voice, términos MDC, LDC fees, licencia raw `Voces Cubanas`, `Patriae`, CIEMPIESS, output rights, consentimiento y share-alike.