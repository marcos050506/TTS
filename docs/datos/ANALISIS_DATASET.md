# Analisis del Dataset para Entrenamiento TTS

## 0. Modelo de partida (confirmado)

| Campo | Valor |
|---|---|
| Modelo | `somosnlp-hackathon-2026/patriae-cuban-speech-tts-model` |
| Base | F5-TTS (Conditional Flow Matching + DiT) |
| Fine-tune | ~5h de hablantes cubanos, 2820 clips (~6.4s prom) |
| Conf. entrenamiento | 24 kHz, mono, fp16, ~8 GB VRAM, AdamW 8-bit |
| Params | ~335M (DiT dim=1024, depth=22, heads=16) |
| Vocoder | Vocos (mel-24khz) |
| Idiomas | Español (acento cubano) |
| Licencia | MIT |
| **Clonación** | **Zero-shot: acepta `ref_file` + `ref_text` → clona cualquier voz** |

### Implicaciones clave
- **El modelo ya genera multi-voz** por clonación zero-shot: cada personaje = un audio de referencia (real o interpolado). No hay que modificar la arquitectura.
- Ya habla cubano → tu dataset santiaguero es una capa encima.
- El input de inferencia no es metadata; es `gen_text` + `ref_file` (audio) + `ref_text`. Los metadatos sirven para **elegir/construir la referencia**.

### Como insertamos el eje edad/sexo
```
54 voces-referencia  ->  cada una tiene un embedding de voz (WavLM/ECAPA)
Usuario pide (75, M) ->  embedding = interpolacion/regresion sobre (edad, sexo)
                     ->  se genera un AUDIO de referencia sintetico con esa voz
                     ->  se pasa como ref_file al F5-TTS -> personaje
```
Alternativa simple (sin regresion): usar el clip de referencia real mas cercano al personaje pedido.

## 1. Estado actual del dataset

| Metrica | Valor | Nota |
|---|---|---|
| Voces-referencia | 54 (29M / 25H) | 40 docs, desambiguados por doc |
| Rango de edades | 18-121 anios (mediana 73) | Cobertura excepcional del eje edad |
| Audio total | **41.5 minutos** | Dato critico: poco para entrenar |
| Clips pareados | 1501 | 6316 utterances totales, solo 1501 con audio |
| Clips <3s | 1323 (88%) | Mediana: 1.33s. Clips de dialogo cortos |
| Clips 3-10s | 177 (12%) | Utiles para prosodia |
| Clips >10s | 1 | Casi inexistentes |
| Combos (edad,sexo) con >=2 voces | 1 de ~53 | Casi un timbre unico por combo |
| Duracion total proyectada | ~2-2.3 h | Con 4500-5000 audios |
| Dialecto | Santiaguero (Cuba oriental) | Valor unico |

## 2. Habilidades del dataset

- **Acento santiaguero unico**: no existe en ningun dataset publico. El modelo base es cubano general; este fine-tune lo afina a Cuba oriental.
- **Rejilla de edad 18→121**: 54 puntos para aprender el eje de envejecimiento (F0 baja con la edad, timbre, cadencia).
- **54 timbres de referencia**: materia prima para clonar/interpolar personajes.
- **Metadatos limpios** (speaker_id, edad, sexo, duracion) en CSV listos.
- **Texto alineado con audio** para supervised fine-tune.

## 3. Pros para el entrenamiento

| Pro | Explicacion |
|---|---|
| Base ya es cubana | No gastamos datos en aprender cubano general; solo el toque santiaguero |
| Zero-shot multi-voz | Sin capa extra de speaker: el ref_file hace el trabajo de personajes |
| Pequeno y manejable | 1501 clips caben en T4 16GB facil (modelo usa ~8GB en fp16) |
| Fine-tune ya conocido | Los autores publicaron checkpoints + config (lr 1e-5, 100 ep) |
| MIT | Sin restricciones de uso comercial |
| Vocoder resuelto | Vocos incluido, no hay que tocar el vocoder |

## 4. Contras para el entrenamiento

| Contra | Severidad | Mitigacion |
|---|---|---|
| **41.5 min es poco** | Alta | Fine-tune corto + early stopping; el acento santiaguero se "insinua" con pocos datos, se consolida conlos 4500-5000 |
| **88% clips <3s** | Media | Filtrar >=1.5s; clips cortos ensenan acento basico no prosodia larga. El base ya aporta prosodia |
| **1 voz por combo (edad,sexo)** | Media | Para la rejilla de edad es suficiente (cada persona = un punto); la varianza intra-combo mejora con mas data |
| Audio conversacional | Media | pyannote para descartar clips con >1 hablante / ruido alto |
| Texto literario vs coloquial del base | Baja | Tu dataset conversacional complementa; puede mezclar registro |
| 4815 utterances sin audio | Baja | Solo texto, util para text-norm no para TTS |
| Vocab/tokenizer (pinyin extendido) | Baja | Verificar que el vocab cubra espanol; el base v1 es multilingue |

## 5. Como usar el dataset existente

### Preparacion de datos (F5-TTS)
```
DTset_organizado/
  metadata.csv  -> columnas base
  train.txt/eval.txt -> split por persona (pipe-separated)
  preparar_f5tts.py -> genera train.csv / eval.csv
        formato:  audio_file|text   (rutas absolutas)
```
- **Split ya hecho por persona** (train.txt/eval.txt no comparten voces).
- Muestra actual: 1369 train (49 voces) / 132 eval (5 voces completas: cecilia, concepcion, idalberto,
  marlen, sergio; M3/H2, edades 29-77).
- La seleccion de eval usa voces cuyo n de clips esta cerca de la media del corpus (ni las mas pesadas ni
  las mas livianas), alternando sexos, para que eval ~ `eval_frac` de voces y ~9% de clips barriendo edades.
- Los wav van a 24k por torchaudio en training (el config lo resamplea); no hace falta conversion previa.

### Fine-tune recomendado (prueba primero)
```
Base cubano (HF) --fine-tune completo (prueba)--> 1501 clips santiagueros
  * pocos pasos (300-800) en la prueba
  * lr ~1e-5, batch chico, fp16, T4
  * LoRA (PEFT) DESPUES del base ok: validar primero, optimizar despues
  * NO tocar Vocos
```

### Uso en inferencia (personajes)
```python
from f5_tts.api import F5TTS
m = F5TTS(model_type="F5TTS_Base", ckpt_file="model_last.pt",
          vocab_file="vocab.txt", device="cuda", use_ema=True)
m.infer(gen_text="El texto del personaje.",
        ref_text="texto del clip de referencia",
        ref_file="voz_ref.wav", nfe_step=32, file_wave="out.wav")
```
Si no construimos audio de referencia interpolado, usamos el clip real mas cercano al personaje pedido.

## 6. Modelos de evaluacion (gratis)

| Modelo | Que evalua | Como usarlo |
|---|---|---|
| **Whisper large-v3 / faster-whisper** | WER del audio sintetizado | Sintetizar -> transcribir -> comparar WER |
| **WavLM / ECAPA-TDNN** | Similitud de hablante | cosine entre embedding real y sintetizado |
| **UTMOS / SpeechMOS** | Naturalidad (MOS auto) | puntaje 1-5 sin humanos |
| **pyannote-audio** | Calidad del clip (1 hablante, ruido) | Pre-filtrado del dataset |
| **pyworld / parselmouth** | F0, formantes | Correlacion edad-F0 |

## 7. Metricas de calidad del entrenamiento

### Obligatorias

| Metrica | Que mide | Herramienta | Umbral sano |
|---|---|---|---|
| Loss train/eval | Aprendizaje real | TensorBoard | Descenso continuo, sin gap grande train/eval |
| **WER** | Inteligibilidad | Whisper | <15% espanol; <10% maduro |
| **Speaker Similarity** | Consistencia de personaje | WavLM/ECAPA | >0.80 mismo personaje |
| **UTMOS** | Naturalidad | SpeechMOS | >3.5/5 |

### Validacion de personajes / interpolacion

| Metrica | Que mide | Umbral sano |
|---|---|---|
| WER sobre personaje inventado (75,M) | Que se entienda el combo no visto | <15% |
| Cosine con vecino mas cercano | Que el personaje derivado sea coherente | dentro de rango de la vecindad |
| Correlacion edad-F0 | Que 75 suene a 75 (F0 baja) | pendiente negativa en H |
| Separacion M/H en embeddings | Timbre diferenciado | 2 clusters visibles |

### Flujo de evaluacion
1. Bashline: sintetizar 10 frases con el modelo base (sin fine-tune) -> WER/UTMOS/SIM
2. Tras fine-tune: mismas frases con tus voces de referencia -> comparar
3. Test de interpolacion: combos no vistos en eval -> WER + listening
4. Escucha humana 5 personas (escala 1-5) para el test final de personajes

## 8. Riesgos conocidos

| Riesgo | Probabilidad | Impacto | Mitigacion |
|---|---|---|---|
| Overfitting (pocos datos) | Media | Alto | early stopping + evaluar en eval.txt + LoRA rank bajo |
| Acento santiaguero incompleto con 41 min | Alta | Medio | mas data (4500-5000) o aug (pitch/speed) |
| Vocab no cubre espanol completo | Baja | Alto | probar inferencia de 1 frase al montar el modelo |
| Clips conversacionales con ruido | Media | Medio | pyannote pre-filtrado |
| T4 OOM con batch alto | Media | Bajo | LoRA rank 8, batch 2, grad accumulation |

## 9. Proximo paso concreto

1. [x] Confirmar arquitectura: F5-TTS cubano, zero-shot multi-voz
2. [ ] Escribir `preparar_f5tts.py` (convierte metadata a train.csv/eval.csv)
3. [ ] Montar notebook Colab: descargar modelo, LoRA, 300-800 pasos T4
4. [ ] Inferencia de prueba (ref real + ref interpolada)
5. [ ] Evaluar con Whisper + Similarity + UTMOS vs baseline