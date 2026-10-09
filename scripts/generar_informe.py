import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "INFORME_DATASET.docx")

doc = Document()

# estilos base
styles = doc.styles
normal = styles['Normal']
normal.font.name = 'Calibri'
normal.font.size = Pt(11)

for name in ['Title', 'Heading 1', 'Heading 2', 'Heading 3']:
    s = styles[name]
    s.font.name = 'Calibri'
    s.font.color.rgb = RGBColor(0x1F, 0x3B, 0x63)

def h1(t):  doc.add_heading(t, level=1)
def h2(t):  doc.add_heading(t, level=2)
def h3(t):  doc.add_heading(t, level=3)

def p(txt, bold=False, italic=False, size=None):
    para = doc.add_paragraph()
    run = para.add_run(txt)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    return para

def bullet(txt, bold_prefix=None):
    para = doc.add_paragraph(style='List Bullet')
    if bold_prefix:
        r = para.add_run(bold_prefix)
        r.bold = True
    para.add_run(txt)
    return para

def tabla(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, htxt in enumerate(headers):
        hdr[i].text = ''
        run = hdr[i].paragraphs[0].add_run(htxt)
        run.bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    return t

# ----------------------------------------------------------------------------
# Portada
# ----------------------------------------------------------------------------
title = doc.add_heading('Análisis del Dataset para Fine-Tuning de TTS', level=0)
sub = p('Voces santiagueras · Modelo base F5-TTS (Patriae cubano) · Evaluación del entrenamiento', italic=True)
p('')

# ----------------------------------------------------------------------------
# 0. Resumen ejecutivo
# ----------------------------------------------------------------------------
h1('0. Resumen ejecutivo')
p('El proyecto busca generar voz sintética en español con acento de Santiago de Cuba mediante fine-tuning '
  'del modelo base "patriae-cuban-speech-tts-model" (F5-TTS entrenado sobre ~5 horas de hablantes cubanos). '
  'Nuestro dataset aporta lo que ningún dataset público tiene: 1501 clips de hablantes santiagueros, de 18 a '
  '121 años (54 voces-referencia), con metadatos de edad, sexo y texto alineado.')
p('La organización del dataset se rediseñó de "agrupar por edad" a "identidad por persona", porque el entrenamiento '
  'de TTS requiere: (a) poder audiovisual honesta en voces no vistas, (b) catálogo de voces-referencia para clonar e '
  'interpolar personajes, y (c) compatibilidad directa con el pipeline de entrenamiento de F5-TTS.')
p('El punto crítico es la cantidad de audio: 41.5 minutos en la muestra actual (hasta ~2-2.3 horas con el dataset '
  'completo). Es poco para entrenar un modelo desde cero, pero suficiente para un fine-tuning corto que consolide '
  'el acento santiaguero sobre un modelo que ya habla cubano. La calidad del entrenamiento se medirá con WER '
  '(Whisper), similitud de hablante (WavLM/ECAPA), naturalidad (UTMOS) y pruebas de interpolación de personajes.')

# ----------------------------------------------------------------------------
# 1. Justificación del cambio de organización
# ----------------------------------------------------------------------------
h1('1. Por qué cambiamos la organización del dataset')
p('El dataset pasó de "clips sueltos agrupados por edad" a un formato orientado a personas y a la herramienta de '
  'entrenamiento. Cada decisión se justifica a continuación.', italic=True)

h2('1.1 De "agrupar por edad" a "identidad por persona" (speaker_id)')
p('Antes: cada clip vivía en una carpeta por edad ({edad}/) y se identificaba por un nombre corto + número '
  '(p. ej. Cam_2.wav). No había una identidad de hablante inequívoca: nombres repetidos con edades distintas '
  '(carlos con dos edades distintas) podían mezclar personas distintas. Ahora cada clip tiene un speaker_id único '
  '(p. ej. jimena, ruben, carlos@GB006).')
bullet('Los clips sueltos no permiten saber "quién es quién" con fiabilidad; una misma persona con el mismo nombre '
       'normalizado podía aparecer como dos voces o, peor, dos personas mezclarse en una.', bold_prefix='Problema del esquema anterior: ')
bullet('La evaluación honesta de un TTS clonador no se hace separando clips al azar, sino separando voces: ninguna '
       'voz del conjunto de entrenamiento debe aparecer en evaluación, o la métrica queda inflada por memorización.',
       bold_prefix='Razón principal del cambio: ')
bullet('Para crear personajes por interpolación (edad, sexo) necesitamos el catálogo de voces-referencia y saber a '
       'qué persona pertenece cada clip; el speaker_id es la llave de todo.', bold_prefix='Además: ')

h2('1.2 speakers.csv: catálogo de voces-referencia')
p('Se genera un CSV con una fila por persona: speaker_id, nombre, edad, sexo, n_clips y duración_total.')
bullet('Número de voces-referencia (54) y su distribución por sexo (29M / 25H) y edad (18-121).',
       bold_prefix='Para qué sirve: ')
bullet('Auditar referencias débiles: pocos clips o una sola voz en un combo (edad, sexo).',
       bold_prefix='Para qué sirve: ')
bullet('Seleccionar el audio de referencia para la clonación zero-shot en inferencia.',
       bold_prefix='Para qué sirve: ')

h2('1.3 Split por persona (train.txt / eval.txt)')
p('El dataset se divide en dos ficheros con la regla: ninguna voz-referencia está a la vez en train y en eval. '
  'La selección de voces de eval elige hablantes completos cuyo número de clips está lo más cerca posible de la '
  'media del corpus, alternando sexos y cubriendo edades diversas: ni las voces más pesadas (que se llevarían '
  '30-40% del audio y empobrecerían train), ni las más livianas (que dejarían eval con muy pocos clips para '
  'métricas estables).')
bullet('Si una misma voz aparece en train y eval, el WER y la similitud de hablante resultan optimistas: el modelo '
       'solo está memorizando el timbre.', bold_prefix='Por qué: ')
bullet('eval.txt queda formado por personajes nunca vistos (voces completas fuera de train), que es exactamente lo '
       'que exige nuestro objetivo (personajes nuevos).', bold_prefix='Por qué: ')
bullet('Con --eval-frac=0.1 y --min-eval-speakers=5, eval = ~5 voces completas (~9% de los clips, ~132 en la '
       'muestra actual) con ambos sexos representados.', bold_prefix='Resultado: ')

h2('1.4 Formato F5-TTS (train.csv / eval.csv: audio_file|text, rutas absolutas)')
p('Además de los .txt legibles, se generan CSVs en el formato nativo del entrenador oficial de F5-TTS '
  '(cabecera audio_file|text, separador "|", rutas absolutas).')
bullet('El script oficial de preparación de datos de F5-TTS (prepare_csv_wavs.py) espera exactamente ese CSV; '
       'usarlo evita escribir un loader custom y reduce la superficie de error en el entrenamiento.',
       bold_prefix='Por qué: ')
bullet('F5-TTS clona por audio de referencia (zero-shot), no por ID de hablante; por eso el CSV de entrenamiento '
       'no lleva columna de speaker.', bold_prefix='Detalle: ')

h2('1.5 Cache de texto (_cache_text/)')
p('La extracción del texto de los documentos .docx (vía Word) es el cuello de botella del pipeline. Se añadió una '
  'caché por documento que se regenera solo si el .docx es más nuevo que el .txt cacheado (comparación por fecha de '
  'modificación).')
bullet('Una ejecución sin caché extrae todo desde cero (varios minutos); con caché la re-ejecución toma ~4 segundos.',
       bold_prefix='Por qué: ')
bullet('La validación por mtime garantiza que si el documento fuente cambia, la caché se invalida sola.',
       bold_prefix='Por qué: ')

h2('1.6 Una única instancia de Word + reinicio bajo demanda')
p('En lugar de abrir Word por cada documento, se abre una sola instancia y se reutiliza, cerrándola/forzando su '
  'terminación si se cuelga.')
bullet('Arrancar Word por documento cuesta segundos cada vez; una instancia persistente casi duplica la velocidad '
       'de extracción y sigue siendo robusta gracias al reintento con matar_word().', bold_prefix='Por qué: ')

h2('1.7 Duración por clip')
p('Cada registro de metadata incluye la duración del WAV en segundos.')
bullet('F5-TTS agrupa el batch por frames de audio (batch_size_type=frame); la duración es imprescindible en su '
       'loader y en el batching dinámico.', bold_prefix='Por qué: ')
bullet('Cuantifica el total de horas (41.5 min) y permite filtrar clips demasiado cortos (< 0.8-1.5 s) que aportan '
       'poca prosodia.', bold_prefix='Por qué: ')

h2('1.8 Desambiguación de homónimos por documento')
p('Cuando el mismo nombre normalizado aparece con edades distintas, el speaker_id se cualifica por documento '
  '(p. ej. carlos@GB006 frente a carlos@TC040).')
bullet('Dos personas con el mismo nombre pero edades distintas son personas distintas; sin separarlas, una misma '
       'speaker_id mezclaría dos voces y contaminaría el split por persona.', bold_prefix='Por qué: ')

h2('1.9 Recorte a pares con audio (1501 de 6316)')
p('De los 6316 utterances extraídos, solo 1501 tienen audio pareado. El resto (4815) es texto sin audio.')
bullet('Un TTS entrenado con pares texto-audio (formato LJSpeech) necesita el audio; el texto sin audio no aporta '
       'al modelo acústico.', bold_prefix='Por qué: ')

# ----------------------------------------------------------------------------
# 2. Estado actual del dataset
# ----------------------------------------------------------------------------
h1('2. Estado actual del dataset')
tabla(
    ['Métrica', 'Valor', 'Nota'],
    [
        ['Voces-referencia', '54 (29M / 25H)', '40 documentos, desambiguadas'],
        ['Rango de edades', '18-121 años (mediana 73)', 'Cobertura excepcional'],
        ['Audio total', '41.5 minutos', 'Crítico: poco para entrenar'],
        ['Clips pareados', '1501', '6316 utterances, solo 1501 con audio'],
        ['Clips < 3 s', '1323 (88%)', 'Mediana 1.33 s'],
        ['Clips 3-10 s', '177 (12%)', 'Útiles para prosodia'],
        ['Clips > 10 s', '1', 'Prácticamente inexistentes'],
        ['Combos (edad,sexo) con ≥2 voces', '1 de ~53', 'Casi un timbre por combo'],
        ['Duración proyectada total', '~2-2.3 h', 'Con 4500-5000 audios'],
        ['Dialecto', 'Santiaguero', 'Único en datasets públicos'],
    ],
    widths=[6.5, 4.5, 7.5],
)
p('Split actual: 1369 clips de train (49 voces) / 132 de eval (5 voces completas: cecilia, concepcion, '
  'idalberto, marlen, sergio; M3/H2, edades 29-77; sin voces compartidas con train).')

# ----------------------------------------------------------------------------
# 3. Habilidades del dataset
# ----------------------------------------------------------------------------
h1('3. Habilidades del dataset')
bullet('Acento santiaguero único, inexistente en datasets públicos; el modelo base ya es cubano, solo hay que '
       'afinar el toque oriental.', bold_prefix='Acento propio: ')
bullet('Rejilla de edad 18→121 años con 54 puntos, ideal para aprender el eje de envejecimiento (F0, timbre, '
       'cadencia) como dimensión continua.', bold_prefix='Eje de edad: ')
bullet('29 mujeres y 25 hombres permiten diferenciar y luego interpolar entre ambos timbres.',
       bold_prefix='Dualidad de sexo: ')
bullet('Metadatos limpios (speaker_id, edad, sexo, duración, texto) listos para consumir.',
       bold_prefix='Metadatos: ')
bullet('1501 pares texto-audio alineados, suficientes para un fine-tuning corto.', bold_prefix='Alineación: ')

# ----------------------------------------------------------------------------
# 4. Pros del entrenamiento
# ----------------------------------------------------------------------------
h1('4. Pros del entrenamiento')
tabla(
    ['Pro', 'Por qué ayuda'],
    [
        ['Base ya es cubana', 'No gastamos datos en aprender cubano general; solo consolidamos el santiaguero'],
        ['Multi-voz sin capa extra', 'La clonación zero-shot (ref_file + ref_text) resuelve los personajes'],
        ['Modelo pequeño y manejable', '~335M params; entrenado por los autores en fp16 ~8 GB → cabe en T4 16 GB'],
        ['Fine-tune documentado', 'Autores publicaron checkpoints y config (lr 1e-5, fp16)'],
        ['Licencia MIT', 'Sin restricciones de uso comercial'],
        ['Vocoder resuelto', 'Vocos incluido; no hay que entrenar el vocoder'],
        ['Texto conversacional real', 'El dataset de los compañeros es literatura; el nuestro aporta coloquial santiaguero'],
    ],
    widths=[6.0, 12.0],
)

# ----------------------------------------------------------------------------
# 5. Contras del entrenamiento
# ----------------------------------------------------------------------------
h1('5. Contras del entrenamiento')
tabla(
    ['Contra', 'Severidad', 'Mitigación'],
    [
        ['41.5 min es poco', 'Alta',
         'Fine-tune corto con early stopping; el acento se consolida más con los 4500-5000 audios'],
        ['88% de clips < 3 s', 'Media',
         'Filtrar >=1.5 s; clips cortos enseñan acento, no prosodia larga (el base ya aporta prosodia)'],
        ['1 voz por combo (edad, sexo)', 'Media',
         'El eje de edad se aprende entre combos distintos; más datos dan más varianza intragrupo'],
        ['Audio conversacional/ruido', 'Media',
         'pyannote para descartar clips con >1 hablante o ruido alto'],
        ['Registro: literatura vs coloquial', 'Baja',
         'Nuestro texto conversacional complementa al literario del base'],
        ['4815 utterances sin audio', 'Baja',
         'Útiles para normalización de texto, no para el modelo acústico'],
        ['Tokenizer pinyin', 'Baja',
         'Verificar en la primera inferencia que el vocab cubre el español (el base v1 es multilingüe)'],
    ],
    widths=[5.5, 2.0, 10.5],
)

# ----------------------------------------------------------------------------
# 6. Cómo usar el dataset existente
# ----------------------------------------------------------------------------
h1('6. Cómo usar el dataset existente')

h2('6.1 Pipeline de preparación')
p('1. organizar_dataset.py extrae los .docx, cachea el texto, calcula duraciones y genera metadata.csv, '
  'speakers.csv, train.txt y eval.txt.')
p('2. preparar_f5tts.py convierte train.txt/eval.txt al formato F5-TTS (train.csv/eval.csv, rutas absolutas).')
p('3. En Colab: se copia DTset_organizado/, se ejecuta prepare_csv_wavs.py del repo F5-TTS para producir los '
  'mels + vocab, y se lanza el entrenamiento.')

h2('6.2 Estrategia de fine-tuning (primero prueba, luego real)')
p('Objetivo de la PRUEBA: validar de punta a punta el script de entrenamiento oficial de F5-TTS en T4 gratis '
  '(sin OOM, loss bajando, audio inteligible). Por eso la prueba usa el fine-tuning COMPLETO oficial '
  '(train.py con la config F5TTS_v1_Base.yaml, fp16), que los autores de Patriae ya usaron en ~8 GB de VRAM; '
  'esto valida el pipeline sin añadir riesgo de código propio.')
bullet('F5-TTS no trae LoRA oficial ("lora or adapter not yet" según el mantenedor). Se evaluará LoRA (PEFT sobre '
       'las capas de atención del DiT) DESPUÉS de que el pipeline base funcione: validar primero, optimizar después.',
       bold_prefix='Sobre LoRA: ')
bullet('Modelo base cubano (HF ~5h) + fine-tuning sobre nuestros 1501 clips santiagueros.', bold_prefix='Partida: ')
bullet('300-800 pasos (prueba) → lr ~1e-5 → batch pequeño (frames) con grad accumulation → fp16.',
       bold_prefix='Hiperparámetros de arranque: ')
bullet('No tocar el vocoder (Vocos).', bold_prefix='Importante: ')
bullet('Evaluar contra baseline (sin fine-tune) usando exactamente las 5 voces de eval.txt.',
       bold_prefix='Control: ')

h2('6.3 Uso en inferencia (personajes)')
p('F5-TTS genera clonando un audio de referencia:')
p('model.infer(gen_text="…", ref_text="…", ref_file="voz_ref.wav", …)')
p('La estrategia para personajes por (edad, sexo):')
bullet('54 voces-referencia tienen cada una un embedding de voz (WavLM/ECAPA).',
       bold_prefix='Paso 1: ')
bullet('El usuario pide (75, M) → se interpola/predice un embedding nuevo (regresión sobre edad+sexo) o se elige '
       'la referencia real más cercana.', bold_prefix='Paso 2: ')
bullet('Ese embedding se convierte en un audio de referencia y se pasa como ref_file al modelo.',
       bold_prefix='Paso 3: ')

# ----------------------------------------------------------------------------
# 7. Modelos de evaluación
# ----------------------------------------------------------------------------
h1('7. Modelos de evaluación (gratuitos)')
tabla(
    ['Modelo', 'Qué evalúa', 'Cómo se usa'],
    [
        ['Whisper large-v3 / faster-whisper', 'WER del audio sintetizado', 'Sintetizar → transcribir → comparar'],
        ['WavLM / ECAPA-TDNN', 'Similitud de hablante', 'Cosine entre embeddings real y sintetizado'],
        ['UTMOS / SpeechMOS', 'MOS automático', 'Puntuación 1-5 sin humanos'],
        ['pyannote-audio', 'Calidad del clip', 'Pre-filtrado (1 hablante, SNR)'],
        ['pyworld / parselmouth', 'F0 y formantes', 'Correlación edad-F0'],
    ],
    widths=[5.5, 5.5, 7.0],
)

# ----------------------------------------------------------------------------
# 8. Métricas de calidad del entrenamiento
# ----------------------------------------------------------------------------
h1('8. Métricas para determinar la calidad del entrenamiento')

h2('8.1 Obligatorias')
tabla(
    ['Métrica', 'Qué mide', 'Herramienta', 'Umbral sano'],
    [
        ['Loss train/eval', 'Aprendizaje real', 'TensorBoard/CLI', 'Descenso continuo, sin gran gap'],
        ['WER', 'Inteligibilidad', 'Whisper', '<15% español; <10% maduro'],
        ['Speaker similarity', 'Consistencia del personaje', 'WavLM/ECAPA', '>0.80 mismo personaje'],
        ['UTMOS', 'Naturalidad', 'SpeechMOS', '>3.5/5'],
    ],
    widths=[4.0, 4.0, 4.0, 6.0],
)

h2('8.2 Validación de personajes / interpolación')
tabla(
    ['Métrica', 'Qué mide', 'Umbral sano'],
    [
        ['WER sobre personaje inventado (75,M)', 'Combo no visto se entiende', '<15%'],
        ['Cosine con vecino más cercano', 'Personaje derivado coherente', 'Dentro del rango vecinal'],
        ['Correlación edad-F0', 'Que 75 suene a 75', 'F0 desciende con la edad en hombres'],
        ['Separación M/H (embeddings)', 'Timbre diferenciado', '2 clusters visibles'],
    ],
    widths=[6.0, 6.5, 5.5],
)

h2('8.3 Flujo de evaluación propuesto')
bullet('Baseline: sintetizar ~10-20 frases con el modelo base (sin fine-tune) usando voces de eval.txt '
       '(5 voces no vistas) → WER/UTMOS/similitud.', bold_prefix='1. ')
bullet('Tras el fine-tune: mismas frases y mismas voces → comparar contra baseline (debe mejorar el WER y el '
       'acento sin perder la voz).', bold_prefix='2. ')
bullet('Test de interpolación: combos no vistos (75,M), (25,H), (50,M) → WER + salida.', bold_prefix='3. ')
bullet('Escucha humana (5 personas, escala 1-5) para el test final de personajes.', bold_prefix='4. ')

# ----------------------------------------------------------------------------
# 9. Riesgos
# ----------------------------------------------------------------------------
h1('9. Riesgos y mitigaciones')
tabla(
    ['Riesgo', 'Prob.', 'Impacto', 'Mitigación'],
    [
        ['Overfitting (pocos datos)', 'Media', 'Alto',
         'Early stopping, evaluar en eval.txt, LoRA rank bajo'],
        ['Acento incompleto con 41 min', 'Alta', 'Medio',
         'Más datos (4500-5000) o aumento (pitch/speed)'],
        ['Vocab sin español completo', 'Baja', 'Alto',
         'Probar 1 frase al montar el modelo'],
        ['Clips con ruido/multi-hablante', 'Media', 'Medio',
         'pyannote pre-filtrado'],
        ['OOM en T4 con batch alto', 'Media', 'Bajo',
         'LoRA rank 8, batch pequeño, grad accumulation'],
    ],
    widths=[6.0, 1.8, 2.2, 7.5],
)

# ----------------------------------------------------------------------------
# 10. Próximos pasos
# ----------------------------------------------------------------------------
h1('10. Próximos pasos')
bullet('Confirmar arquitectura: F5-TTS cubano, zero-shot multi-voz. (hecho)', bold_prefix='1. ')
bullet('preparar_f5tts.py genera train.csv/eval.csv (1369/132). (hecho)', bold_prefix='2. ')
bullet('Eval por voces completas (5 voces, ~9% clips, 0 solapamiento). (hecho)', bold_prefix='3. ')
bullet('Notebook Colab: instalar F5-TTS, descargar el modelo, fine-tune completo (prueba) y luego LoRA, '
       '300-800 pasos en T4. (pendiente)', bold_prefix='4. ')
bullet('Inferencia de prueba (referencia real + interpolada). (pendiente)', bold_prefix='5. ')
bullet('Evaluar con Whisper + similitud + UTMOS contra baseline. (pendiente)', bold_prefix='6. ')

doc.save(OUT)
print(f"OK: {OUT}")