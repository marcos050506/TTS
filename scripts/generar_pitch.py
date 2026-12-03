import os
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "PITCH_VOZLATAM.docx")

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

# ============================================================================
# PORTADA
# ============================================================================
doc.add_heading('VozLatam', level=0)
p('Voces sintéticas que suenan como nuestra gente', italic=True, size=14)
p('Pitch del proyecto · Español de Cuba y América Latina · Octubre 2026', size=10)
p('')

# ============================================================================
# 1. LA IDEA EN 30 SEGUNDOS
# ============================================================================
h1('1. La idea en 30 segundos')
p('Los sistemas de texto-a-voz actuales hablan "español latinoamericano" con voces de locutor '
  'neutro, entrenadas en estudios. Nadie en Cuba, ni en el resto de la región, se reconoce en '
  'esas voces: no dudan, no se ríen, no dicen "asere" ni "qué volá".')
p('VozLatam construye una plataforma de IA de voz que representa con fidelidad el español real '
  'de Cuba — empezando por el santiaguero conversacional — y progresivamente de toda América '
  'Latina. Combinamos dos motores abiertos complementarios (F5-TTS para narración estable e '
  'IndexTTS para diseño y clonación de voces), entrenados con datos conversacionales reales que '
  'no existen en ningún dataset público.', bold=True)
p('El resultado: cualquier comunidad, educador, desarrollador u organización puede generar y '
  'usar voces que suenan como SU gente, con despliegue gratuito, local y sin depender de '
  'servidores extranjeros.')

# ============================================================================
# 2. EL PROBLEMA
# ============================================================================
h1('2. El problema que resolvemos')
tabla(
    ['Síntoma', 'Causa técnica'],
    [
        ['La gente cuelga los IVR porque "suenan a robot"',
         'Voces entrenadas con locutores leyendo guiones, sin prosodia conversacional real '
         '(hesitaciones, risas, solapamientos, "ajá", "mmh")'],
        ['La abuela no confía en lectores de pantalla',
         'Acentos peninsulares o mexicanos estandarizados; cero diversidad interna de cada país'],
        ['Apps de salud/educación no conectan con la diáspora',
         'Los modelos no entienden marcadores culturales: "asere", "resolver", "estar en la lucha"'],
        ['Investigadores sin datos ni benchmarks',
         'No existe ningún dataset conversacional cubano público ni forma de medir calidad TTS local'],
        ['Dependencia de nubes extranjeras',
         'Enviar audio y texto a servidores externos cuesta divisas, añade latencia y compromete privacidad'],
    ],
    widths=[6.0, 11.0],
)
p('')
p('En Cuba este problema tiene una dimensión extra: no se puede pagar servicios en USD. '
  'Cualquier solución que dependa de APIs comerciales (ElevenLabs, OpenAI, Google) está '
  'descartada de raíz. La plataforma debe ser 100% gratuita y soberana.', bold=True)

# ============================================================================
# 3. LA SOLUCIÓN: ARQUITECTURA HÍBRIDA
# ============================================================================
h1('3. La solución: dos motores, una API')
p('Ningún modelo lo hace todo bien. Por eso VozLatam combina dos motores abiertos, cada uno '
  'optimizado para su tarea, bajo un gateway unificado que enruta automáticamente según lo que '
  'el usuario necesita (el usuario nunca elige motor):')
tabla(
    ['', 'Motor A: F5-TTS Patriae', 'Motor B: IndexTTS'],
    [
        ['Arquitectura', 'Diffusion Transformer + Flow Matching (~335M params)',
         'Codec-LM estilo VALL-E (tokens discretos + Language Model)'],
        ['Origen', 'Base SWivid (MIT) + fine-tune "Patriae" (~5h cubanas, SomosNLP 2026)',
         'IndexTeam (Apache 2.0)'],
        ['Nuestro aporte', 'Fine-tune con dataset conversacional santiaguero propio',
         'Fine-tune con mismo dataset + prompts de diseño de voz'],
        ['Se usa para', 'Narración continua: audiolibros, podcasts, IVR, streaming',
         'Diseño de voces por prompt, clonación (5-10s), mezcla de voces, diálogos multi-speaker'],
        ['Por qué él', 'Estable en generación larga; eficiente en GPU modesta (T4, 16GB)',
         'Crea voces desde descripción textual ("mujer 70s santiaguera, cálida"); control emocional por tags'],
    ],
    widths=[3.2, 6.9, 6.9],
)
p('')
p('Sobre esta base, cuatro capacidades transversales: diseño de voz desde lenguaje natural, '
  'clonación zero-shot con consentimiento verbal, mezcla ponderada de identidades (blending) y '
  'control prosódico con tags simples (<risa>, <tono_bajo>). Todo atravesado por un diccionario '
  'fonético cubano: aspiración de /s/, neutralización /r/-/l/, voseo, léxico y entonación propias.')

# ============================================================================
# 4. EL DATASET: DECISIONES EXPLICADAS
# ============================================================================
h1('4. El dataset: cada decisión, justificada')
p('El corazón del proyecto es un corpus conversacional santiaguero: 40 transcripciones Word '
  '(6.316 intervenciones) y 1.570 audios WAV, de los cuales 1.501 pares audio-texto pudieron '
  'alinearse (41.5 minutos, 54 personas, edades de 18 a 121 años). Transformamos ese material '
  'crudo en un dataset de entrenamiento mediante decisiones explícitas:')

h2('4.1 Identidad por persona (speaker_id), no carpetas sueltas')
p('El corpus original agrupaba clips sueltos por edad, sin identidad de hablante fiable. Pasamos '
  'a un esquema donde cada clip pertenece a una persona inequívoca.')
bullet('La evaluación honesta de un TTS clonador separa voces, no clips: si la misma voz aparece '
       'en train y en eval, el modelo solo memoriza el timbre y las métricas quedan infladas.',
       bold_prefix='Por qué: ')
bullet('Si el mismo nombre aparece con edades distintas en grabaciones distintas, son personas '
       'distintas: se desambiguan por documento (carlos@GB006 vs carlos@TC040) para no fusionar '
       'voces de referencia diferentes.', bold_prefix='Además: ')

h2('4.2 Split train/eval por personas completas')
p('Ninguna voz aparece a la vez en entrenamiento y evaluación (1.356 clips / 48 voces vs 145 '
  'clips / 6 voces, cero solapamiento). Así eval mide lo que exigirá producción: generalizar a '
  'voces nunca vistas.')
bullet('No se eligen las voces más pesadas (se llevarían 30-40% del audio y empobrecerían train) '
       'ni las más livianas (dejarían eval sin clips suficientes). Se eligen voces "típicas": '
       'las cercanas a la media de clips del corpus, alternando sexos y cubriendo edades.',
       bold_prefix='Criterio de selección de eval: ')

h2('4.3 Infiltrados: edad desconocida, audio conservado')
p('El PDF maestro de identificación marca con ~ a personas infiltradas en los grupos etarios, '
  'cuyo valor de "edad" es un código sin relación con su edad real (Berta "=24", Alina "=e", '
  'Domitila "=h"...). El parser detecta 12 infiltrados; 2 tienen audio en la muestra (14 clips, '
  'el 0.56% del corpus).')
bullet('Desechar esos audios perdería diversidad de voces sin necesidad; asignarles la edad falsa '
       'contaminaría el eje de edad con el que se interpolan personajes.', bold_prefix='Por qué: ')
bullet('Los infiltrados van a carpeta "unknown/", su edad se registra como nula y se reparten '
       'entre train/eval con la misma proporción que el resto. Aportan al modelado acústico '
       'general y al pool de referencias, pero nunca a la interpolación por edad.',
       bold_prefix='Decisión: ')
bullet('La lista de infiltrados se re-extrae del PDF en cada corrida (si el corpus crece, la '
       'detección se actualiza sola) y la carpeta de edad falsa se elimina para no dejar residuos.',
       bold_prefix='Automatización: ')

h2('4.4 Formato nativo del entrenador, sin adaptadores a medida')
p('El dataset se exporta directamente al formato que el script oficial de F5-TTS espera '
  '(audio_file|text, rutas absolutas).')
bullet('Usar el pipeline oficial (prepare_csv_wavs.py) evita loaders custom, reduce la superficie '
       'de error y permite re-escribir las rutas con --root al montar el dataset en Colab.',
       bold_prefix='Por qué: ')
bullet('F5-TTS clona por audio de referencia (zero-shot), no por ID de hablante; por eso el CSV '
       'de entrenamiento no necesita columna de speaker.', bold_prefix='Detalle: ')

h2('4.5 Ingeniería del pipeline de extracción')
tabla(
    ['Decisión', 'Justificación'],
    [
        ['Extracción de texto vía Word COM (una sola instancia con reinicio ante cuelgue)',
         'Los .doc son Word 97-2003 (OLE2); olefile produce artefactos de codificación. Una '
         'instancia persistente casi duplica la velocidad frente a abrir Word por archivo'],
        ['Caché de texto por documento (se invalida solo si el .doc cambia)',
         'La extracción es el cuello de botella: de minutos a ~4 segundos en re-ejecuciones'],
        ['Duración de cada clip en los metadatos',
         'F5-TTS agrupa el batch por frames de audio (no por clips); la duración es obligatoria '
         'para el batching dinámico y para filtrar clips demasiado cortos'],
        ['Solo pares con audio (1.501 de 6.316 intervenciones)',
         'Un TTS aprende de pares texto-audio alineados; el texto sin audio no aporta al modelo '
         'acústico (queda útil para normalización de texto)'],
        ['Validación de UTF-8 en todo el pipeline',
         'Se verificó byte a byte que acentos y ñ viajan íntegros de .doc → caché → CSV final '
         '(sin caracteres de reemplazo)'],
    ],
    widths=[7.0, 10.0],
)

p('')
p('Estado actual: el dataset está validado (1.501 pares, 0 archivos faltantes, 0 solapamiento de '
  'voces) y listo para el fine-tuning en GPU gratuita.', bold=True)

# ============================================================================
# 5. DECISIONES DE ENTRENAMIENTO
# ============================================================================
h1('5. Estrategia de entrenamiento')
bullet('Primero validar el pipeline completo con el fine-tuning oficial en Colab T4 gratuito '
       '(300-800 pasos, fp16, batch pequeño por frames + acumulación de gradientes); después '
       'optimizar con LoRA propio. Validar primero, optimizar después.', bold_prefix='Orden: ')
bullet('F5-TTS no trae LoRA oficial, así que el nuestro se implementa con PEFT sobre las '
       'proyecciones de atención del DiT (rank 32, alpha 64) y se distribuye APARTE de los pesos '
       'base: así las restricciones de la base Patriae (CC-BY-NC-SA) no contaminan nuestra '
       'licencia (Apache 2.0) y el usuario fusiona localmente.', bold_prefix='LoRA separado: ')
bullet('El vocoder (Vocos) ya está resuelto en el modelo base; no se toca. Todo el esfuerzo se '
       'concentra en el acento y la prosodia.', bold_prefix='Vocoder: ')
bullet('Whisper (WER), similitud de hablante (WavLM/ECAPA) y naturalidad (UTMOS), siempre contra '
       'un baseline sin fine-tune y evaluando en las voces reservadas de eval. KPI objetivo: '
       'WER ≤ 8%, MOS cubano ≥ 4.0/5, latencia streaming ≤ 200ms.', bold_prefix='Evaluación: ')

# ============================================================================
# 6. INFRAESTRUCTURA Y SOBERANÍA
# ============================================================================
h1('6. Infraestructura: gratuito, local, soberano')
bullet('Entrenamiento en Colab/Kaggle (GPU T4 gratuita); inferencia en GPU modesta de 16GB o CPU '
       'cuantizada (ONNX, INT4/INT8) para Raspberry Pi, Jetson o PC sin GPU.',
       bold_prefix='Cero USD: ')
bullet('Cloud SaaS opcional, Docker/Kubernetes para on-premise, y modo air-gapped donde los datos '
       'nunca salen del edificio.', bold_prefix='Despliegue flexible: ')
bullet('API FastAPI unificada con WebSocket para streaming; el gateway enruta al motor adecuado '
       'según la tarea (narración → F5-TTS, diseño/clonación → IndexTTS).',
       bold_prefix='Una sola API: ')

# ============================================================================
# 7. ÉTICA DESDE EL DISEÑO
# ============================================================================
h1('7. Ética desde el diseño')
bullet('Consentimiento informado, firmado y revocable de cada hablante del dataset; el corpus '
       'conversacional crudo no se comparte.', bold_prefix='Consentimiento: ')
bullet('Watermarking imperceptible (SynthID) y credenciales C2PA en todo audio generado: trazable '
       'y auditable.', bold_prefix='Trazabilidad: ')
bullet('Clonación solo con grabación de consentimiento verbal; sin deepfakes, sin suplantación.',
       bold_prefix='Anti-abuso: ')
bullet('Los paquetes que se licencian son outputs sintéticos del modelo (audio generado, '
       'benchmarks, diccionarios), nunca los datos originales de terceros.', bold_prefix='Datos: ')

# ============================================================================
# 8. POR QUÉ AHORA Y HACIA DÓNDE
# ============================================================================
h1('8. Por qué ahora y hacia dónde vamos')
p('Tres convergencias hacen este el momento exacto: (1) existen modelos abiertos de TTS de '
  'primera línea que caben en GPU gratuita; (2) la ola de voces IA está estandarizando el '
  '"español neutro" y borrando las variedades regionales justo cuando la tecnología puede '
  'preservarlas; (3) el corpus santiaguero conversacional — el activo más difícil de conseguir — '
  'ya está curado y listo.')
p('')
tabla(
    ['Fase', 'Qué', 'Cuándo'],
    [
        ['0 · Fundamentación', 'Fine-tunes LoRA de ambos motores + pipeline de audiolibros + API unificada', 'Hoy'],
        ['1 · Validación', 'Beta con 10 autores cubanos, piloto IVR, benchmark público v1, playground gratuito', 'Mes 1-2'],
        ['2 · Cuba completa', 'Habanero, oriental, guajiro, neutro: 20+ voces por variedad', 'Mes 3-4'],
        ['3 · Latinoamérica', 'Pipeline replicable por país (México, Colombia, Venezuela, Argentina...)', 'Mes 5-12'],
        ['4 · Plataforma', 'Marketplace de voces comunitarias, integraciones IVR, herramientas no-code', 'Año 2+'],
    ],
    widths=[3.5, 9.5, 4.0],
)
p('')
p('El moat no es el modelo — es el dataset conversacional real, el conocimiento cultural '
  'integrado y una comunidad que aporta su propia voz. Eso no se copia con presupuestos.',
  bold=True)

# ============================================================================
# CIERRE
# ============================================================================
h1('9. En una frase')
p('"VozLatam hace que la IA hable como la gente: primero santiaguera, luego cubana, luego '
  'latinoamericana — gratis, local y con el consentimiento de cada voz que la construye."',
  italic=True, size=13)

doc.save(OUT)
print(f"OK: {OUT}")