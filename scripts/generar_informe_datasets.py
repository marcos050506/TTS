# -*- coding: utf-8 -*-
"""Genera DATASETS_AUDIO_VOZLATAM.docx a partir del MD fuente.
Tono humano, diseño profesional, sin inventar datos.
"""
import os
import re
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "DATASETS_AUDIO_VOZLATAM.docx")

# ---------- Paleta ----------
AZUL_OSCURO = RGBColor(0x1F, 0x3B, 0x63)
GRIS = RGBColor(0x55, 0x55, 0x55)
TEAL = RGBColor(0x0E, 0x6E, 0x6E)
NEGRO = RGBColor(0x22, 0x22, 0x22)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
GRIS_CLARO = "F2F4F7"
ENCABEZADO_FONDO = "1F3B63"

doc = Document()

# ---------- Estilos base ----------
styles = doc.styles
normal = styles['Normal']
normal.font.name = 'Calibri'
normal.font.size = Pt(10.5)
normal.font.color.rgb = NEGRO
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.12

for name, size in [('Heading 1', 16), ('Heading 2', 13), ('Heading 3', 11.5)]:
    s = styles[name]
    s.font.name = 'Calibri'
    s.font.size = Pt(size)
    s.font.color.rgb = AZUL_OSCURO
    s.font.bold = True
    s.paragraph_format.space_before = Pt(14 if name == 'Heading 1' else 10)
    s.paragraph_format.space_after = Pt(6 if name == 'Heading 1' else 4)
    s.paragraph_format.keep_with_next = True

# ---------- Helpers ----------
def set_cell_bg(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)

def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement('w:tcMar')
    for tag, val in (('top', top), ('bottom', bottom), ('start', left), ('end', right), ('left', left), ('right', right)):
        e = OxmlElement(f'w:{tag}')
        e.set(qn('w:w'), str(val))
        e.set(qn('w:type'), 'dxa')
        m.append(e)
    tcPr.append(m)

def set_table_borders(table, color="B9C2CC", sz="4"):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'), 'single')
        e.set(qn('w:sz'), sz)
        e.set(qn('w:space'), '0')
        e.set(qn('w:color'), color)
        borders.append(e)
    tblPr.append(borders)

def add_runs(paragraph, text):
    parts = re.split(r'(\*\*.*?\*\*|\*.*?\*|`.*?`)', text)
    for part in parts:
        if not part:
            continue
        if part.startswith('**') and part.endswith('**'):
            r = paragraph.add_run(part[2:-2]); r.bold = True
        elif part.startswith('*') and part.endswith('*') and not part.startswith('**'):
            r = paragraph.add_run(part[1:-1]); r.italic = True
        elif part.startswith('`') and part.endswith('`'):
            r = paragraph.add_run(part[1:-1])
            r.font.name = 'Consolas'; r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0x2D, 0x2D, 0x2D)
        else:
            paragraph.add_run(part)

def p(text, align=None, space_after=None):
    para = doc.add_paragraph()
    add_runs(para, text)
    if align is not None:
        para.alignment = align
    if space_after is not None:
        para.paragraph_format.space_after = space_after
    return para

def bullet(text, bold_prefix=None):
    para = doc.add_paragraph(style='List Bullet')
    if bold_prefix:
        r = para.add_run(bold_prefix); r.bold = True
    add_runs(para, text)
    para.paragraph_format.space_after = Pt(3)
    return para

def h1(t): return doc.add_heading(t, level=1)
def h2(t): return doc.add_heading(t, level=2)
def h3(t): return doc.add_heading(t, level=3)

def tabla(headers, rows, widths=None, alt=True):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t)
    hdr = t.rows[0].cells
    for i, htxt in enumerate(headers):
        hdr[i].text = ''
        para = hdr[i].paragraphs[0]
        run = para.add_run(htxt)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = BLANCO
        run.font.name = 'Calibri'
        set_cell_bg(hdr[i], ENCABEZADO_FONDO)
        set_cell_margins(hdr[i])
    for r_idx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ''
            para = cells[i].paragraphs[0]
            add_runs(para, str(val))
            for run in para.runs:
                run.font.size = Pt(9.5)
                run.font.name = 'Calibri'
            set_cell_margins(cells[i])
            if alt and r_idx % 2 == 1:
                set_cell_bg(cells[i], GRIS_CLARO)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(4)
    return t

def callout(titulo, cuerpo, bg="EAF1F1"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t, color="0E6E6E", sz="6")
    cell = t.rows[0].cells[0]
    cell.text = ''
    set_cell_bg(cell, bg)
    set_cell_margins(cell, top=120, bottom=120, left=160, right=160)
    para = cell.paragraphs[0]
    r = para.add_run(titulo); r.bold = True; r.font.color.rgb = TEAL; r.font.size = Pt(10.5)
    para2 = cell.add_paragraph()
    add_runs(para2, cuerpo)
    for run in para2.runs:
        run.font.size = Pt(10)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(6)
    return t

def hr():
    p_ = doc.add_paragraph()
    p_.paragraph_format.space_before = Pt(8)
    p_.paragraph_format.space_after = Pt(8)
    pPr = p_._p.get_or_add_pPr()
    pBdr = pPr.makeelement(qn('w:pBdr'), {})
    bottom = pBdr.makeelement(qn('w:bottom'), {
        qn('w:val'): 'single', qn('w:sz'): '8',
        qn('w:space'): '1', qn('w:color'): ENCABEZADO_FONDO})
    pBdr.append(bottom); pPr.append(pBdr)
    return p_

# ============================================================
# PORTADA
# ============================================================
for _ in range(3):
    doc.add_paragraph()

p('VOZLATAM', align=WD_ALIGN_PARAGRAPH.CENTER, space_after=Pt(2))
runs_par = doc.add_paragraph()
runs_par.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = runs_par.add_run('Informe de datasets de audio')
r.bold = True; r.font.size = Pt(22); r.font.color.rgb = AZUL_OSCURO; r.font.name = 'Calibri'

sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_runs(sub, 'Catálogo y estado de verificación de datasets públicos y privados para construir/evaluar VozLatam LatAm.')
for run in sub.runs:
    run.italic = True; run.font.size = Pt(12); run.font.color.rgb = GRIS; run.font.name = 'Calibri'

meta = doc.add_paragraph(); meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_runs(meta, 'Fecha de revisión: *29-nov-2026*   ·   Equipo VozLatam   ·   Informe interno')
for run in meta.runs:
    run.font.size = Pt(10); run.font.color.rgb = GRIS; run.font.name = 'Calibri'

doc.add_paragraph()
hr()
doc.add_paragraph()

p('**Qué es este documento.** Es el inventario honesto de los datasets de audio que hemos revisado para VozLatam: '
  'qué hay, qué falta, qué no pudimos confirmar y cómo pensamos usarlos. No inventa tamaños, países, etiquetas, '
  'licencias ni conclusiones. Todo lo que no se pudo verificar en una fuente primaria está marcado como '
  '**NO VERIFICADO**. No garantiza exhaustividad absoluta de Internet.', space_after=Pt(10))

p('**Qué no es.** No es una guía de compra, no es una lista de recomendaciones cerrada y no sustituye la revisión '
  'legal de licencias antes de entrenar o redistribuir.', space_after=Pt(10))

doc.add_page_break()

# ============================================================
# 0. RESUMEN EJECUTIVO
# ============================================================
h1('0. Resumen ejecutivo')
p('Revisamos datasets públicos y nuestro corpus privado para decidir con qué construir y evaluar VozLatam. '
  'Esto es lo que hay: públicos para acento, pero conversación LatAm por país con calidad TTS y licencia permisiva '
  'sigue siendo el cuello de botella.')

tabla(
    ['Necesidad', 'Mejores datasets verificados', 'Uso para VozLatam'],
    [
        ['Acento LatAm antes de conversación',
         'OpenSLR `SLR61/71/72/73/74/75`, Common Voice Spanish, FLEURS `es_419`, CML-TTS Spanish',
         'Fase A: aprender español por país/variedad antes de conversación'],
        ['País etiquetado',
         'OpenSLR país por dataset (`SLR61` Argentina, `SLR71` Chile, `SLR72` Colombia, `SLR73` Perú, `SLR74` Puerto Rico, `SLR75` Venezuela)',
         'No mezclar todo como `es` genérico; preservar `country`'],
        ['Cubano',
         'VozLatam privado santiaguero + Patriae `Voces Cubanas` (modelo TTS, no dataset público verificado)',
         'Cubano fuerte, pero no representa LatAm completo'],
        ['Conversacional',
         '`CALLHOME Spanish` `LDC96S35` + transcripts `LDC96T17`, `TEDx Spanish` `SLR67`',
         'Fase B/C; `CALLHOME` es teléfono 8 kHz restringido; `TEDx` es monólogo no-comercial/no-derivativo'],
        ['Teléfono',
         '`CALLHOME Spanish`',
         'Robustez conversacional y diarización; **no ideal para TTS limpio**'],
        ['Ruido / reverb / separación',
         'MUSAN `SLR17`, RIR/noise `SLR28`, `DNS Challenge`, VoiceBank, WHAM!, WHAMR!, LibriMix, FUSS',
         'Limpieza y aumentación; **no son habla LatAm**'],
        ['Fácil + permisivo + TTS + conversacional + país LatAm',
         '**No encontré ningún dataset público que cumpla todo a la vez.**',
         'Combinar público + corpus propio consentido + sintético filtrado'],
    ],
    widths=[4.2, 6.6, 6.2],
)

p('**Conclusión:** hay públicos para **acento**, pero **conversación LatAm por país + calidad TTS + licencia '
  'permisiva** sigue siendo el cuello de botella.')

callout(
    'LIMITACIONES CRÍTICAS',
    'No hay dataset público + conversacional + con país por clip + gratis + licencia permisiva + calidad TTS + '
    'LatAm completo. No hay dataset público cubano conversacional verificado equivalente a VozLatam. Patriae es '
    'Cuban TTS, no conversacional. Common Voice no garantiza `country` por clip (`accent` no es país). '
    'CALLHOME no es gratis confirmado, no es país por clip, no es LatAm-only y va a 8 kHz (no TTS de estudio). '
    'TEDx Spanish es no-comercial/no-derivativos. CML-TTS no confirma LatAm. CIEMPIESS licencia/conversacional no '
    'verificada. Patriae raw `Voces Cubanas` no verificado; el modelo MIT no implica dataset MIT.',
)

# ============================================================
# 1. DATASET PRIVADO PROPIO: VOZLATAM SANTIAGUERO
# ============================================================
h1('1. Dataset privado propio: VozLatam santiaguero')

h2('1.1 Qué es')
p('Corpus privado conversacional santiaguero real, con audios WAV y transcripciones `.doc`, extraído y organizado '
  'por `organizar_dataset.py`. No es un dataset público externo; es tu activo propio si tu consentimiento/licencia '
  'lo permite.')

h2('1.2 Datos medidos en este repo')
tabla(
    ['Campo', 'Valor'],
    [
        ['Clips totales con audio', '**1.501**'],
        ['Audio curado total', '**41,52 min**'],
        ['Duración mediana', '**1,3345 s**'],
        ['Clips `<3 s`', '**88 %**'],
        ['Clips `≥1,5 s`', '**28,9 min**'],
        ['Speakers', '**54**'],
        ['Sexo', '**29 M / 25 H**'],
        ['Edades', '**18–121 años**, **51 edades únicas** medidas'],
        ['Train', '**1.356 clips / 48 speakers**'],
        ['Eval', '**145 clips / 6 speakers**'],
        ['Utterances sin audio', '**4.815**'],
        ['Infiltrados sin edad real', '**14 clips** (`berta`, `fátima`; `es_infiltrado=True`)'],
        ['Base académica original', '`Muñoz Alvarado (2019)`, **26 h** grabaciones santiagueras; `INVESTIGACION_VOZLATAM.md`'],
    ],
    widths=[5.5, 11.5],
)

h2('1.3 Qué te sirve')
p('Conversación santiaguera real, no lectura de estudio. Prosodia, pausas, risas, interrupciones, velocidad y '
  'léxico cubano. Speaker-disjoint real y `speaker_id`. Metadata útil: `short_name`, `utt_num`, `speaker_id`, '
  '`speaker_code`, `nombre`, `edad`, `sexo`, `texto`, `archivo`, `duracion`, `es_infiltrado`, '
  '`valor_edad_original`. Referencias por voz para zero-shot y adapter cubano.')
p('Las **4.815 utterances sin audio** no sirven como horas de entrenamiento TTS, pero sirven para '
  'text-normalization, diccionario, corpus lingüístico, LLM y prompts/textos para sintético si no rompen anti-fuga.')

h2('1.4 Cómo explotarlo al máximo')
bullet('Usar como **ancla cubana/santiaguera**, no como representación LatAm.')
bullet('Limpiar `None/unknown` y decidir si los **14 infiltrados** van fuera del entrenamiento principal.')
bullet('Mantener **raw + enhanced + separated**, no destruir originales.')
bullet('Extraer **single-speaker segments**, evitar solapes; revisar `cross-talk`.')
bullet('Preservar backchannels/risas si el objetivo es conversación.')
bullet('Speaker-disjoint por país/variante y por speaker; no contaminar eval con sintético.')
bullet('Combinar con públicos LatAm como **replay** con peso bajo; no dejar que 1.501 clips ahoguen países pequeños.')

h2('1.5 Limitaciones')
bullet('**41,52 min** es poco para LatAm completa.')
bullet('**88 % clips <3 s**; pocos clips largos para prosodia sostenida.')
bullet('Principalmente santiaguero; no cubre otros países/variantes cubanas.')
bullet('**Consentimiento/licencia real debe verificarse**; no asumir que se puede redistribuir audio raw ni modelo fusionado.')
bullet('La base original de **26 h** no equivale a **26 h públicas** ni a **26 h verificadas en este repo**.')
bullet('Metadata `accent/country` no debe inventarse; revisar calidad transcripciones.')

p('**Fuente local:** `DTset_organizado/metadata.csv`, `DTset_organizado/speakers.csv`, '
  '`DTset_organizado/train.txt`, `DTset_organizado/eval.txt`, `README.md`, `ANALISIS_DATASET.md`, '
  '`INVESTIGACION_VOZLATAM.md`.', space_after=Pt(2))
p('**Original académica:** Muñoz Alvarado (2019). *Entonación coloquial santiaguera*. Santiago de Cuba: Ediciones '
  'Centro de Lingüística Aplicada. ISBN 978-959-7174-35-6. (`INVESTIGACION_VOZLATAM.md` §10).')

# ============================================================
# 2. HABLA PÚBLICA LATAM / CUBANA PARA ACENTO BÁSICO
# ============================================================
h1('2. Habla pública LatAm / Cubana para acento básico')
p('Estos datasets sirven para la Fase A: aprender acento por país antes de pasar a conversación. Ninguno es '
  'conversacional; todos son habla leída o de estudio.')

h2('2.1 Mozilla Common Voice Spanish')
p('**Fuente:** Mozilla Data Collective `https://mozilladatacollective.com`; stale HF '
  '`mozilla-foundation/common_voice_17_0`.', space_after=Pt(2))
p('**Estado verificado:** HF dice: *“Effective October 2025, Mozilla Common Voice datasets are now exclusively '
  'available through Mozilla Data Collective.”**')
p('**Qué es:** corpus comunitario multilingüe. Spanish existe, con habla validada y metadata de usuario si el '
  'download actual la incluye. **No confirmé que todos los clips sean conversación.**')
p('**Qué te sirve:** habla leída validada en gran escala; `locale`, `accent`, `accent_name`, `age`, `gender`, '
  '`client_id`, etc. cuando presentes; países/variantes si aparecen en metadata actual, por ejemplo accentos '
  'cubanos/latinoamericanos — **no asumir `country`**; minado de referencias, replay, acento, augmentation, '
  'transcript/text corpus.')
p('**Cómo explotarlo al máximo:** descargar versión actual desde MDC, no depender de `common_voice_17_0` stale; '
  'filtrar `locale=es`, `accent`, calidad, `client_id`, duplicados, texto repetido; normalizar `country` **solo** '
  'si el dato lo confirma (`accent != country`); speaker-disjoint por `client_id`; mantener raw; mezclar por '
  'país/variante para evitar dominancia.')
p('**Limitaciones:** licencia actual **NO VERIFICADA aquí** (Common Voice ha sido CC0 históricamente, pero esta '
  'revisión no pudo extraer licencia actual de MDC; confirmar términos descarga); no es conversacional garantizado; '
  '`accent` incompleto/no estandarizado; **no etiqueta país fiable por clip** confirmada; calidad variable; no hay '
  'eval pública automática completa.')
p('**Referencias:** `https://mozilladatacollective.com`, '
  '`https://huggingface.co/datasets/mozilla-foundation/common_voice_17_0/raw/main/README.md`, MDC FAQ '
  '`community.mozilladatacollective.com/faq-can-i-get-the-common-voice-or-other-mdc-datasets-from-other-platforms-like-github-or-hugging-face/`.')

h2('2.2 Google FLEURS — español LatAm `es_419`')
p('**Fuente:** `https://huggingface.co/datasets/google/fleurs`, raw README.', space_after=Pt(2))
p('**ID:** `google/fleurs`, config `es_419`.')
p('**Qué es:** FLEURS, benchmark **XTREME-S** para habla. **Task: automatic-speech-recognition**. **License: '
  'CC-BY-4.0**. Metadata incluye `transcription`, `raw_transcription`, `gender`, `lang_id`, `language`, '
  '`lang_group_id`, `num_samples`, `audio`, `path`, `id`. Audio **16 kHz**.')
p('**Qué te sirve:** `es_419` = **español de América Latina**; **no da país por clip**; habla/transcripción para '
  'replay, evaluación cross-variety, accent básico; no es conversacional; no es teléfono. `spa` también aparece '
  'como idioma, pero usar `es_419` para LatAm según card.')
p('**Cómo explotarlo al máximo:** usar `es_419` como **replay/eval LatAm general**; no mezclar `es_419` con país '
  'conocido si no se verifica país; no usar como conversacional; separar eval fijo; no entrenar sobre eval y luego '
  'medirla.')
p('**Limitaciones:** **Lectura**, no conversación; **No country label** verificado; 16 kHz, no garantiza calidad '
  'TTS 24 kHz; no sustituye país/variante propia.')
p('**Referencias:** `https://huggingface.co/datasets/google/fleurs/raw/main/README.md`.')

h2('2.3 OpenSLR LatAm por país — `SLR61`, `SLR71`, `SLR72`, `SLR73`, `SLR74`, `SLR75`')
p('Todos son **OpenSLR**, **Category: Speech**, **CC-BY-SA 4.0**, WAV + TSV `line_index.tsv`, transcripción, '
  'audio manually quality checked pero puede tener errores. Paper asociado: *Crowdsourcing Latin American Spanish '
  'for Low-Resource Text-to-Speech* (LREC 2020). **No son conversacionales.**', space_after=Pt(4))
tabla(
    ['ID', 'País/región', 'Tamaño verificado', 'Notas'],
    [
        ['**SLR61**', '**Argentina**, Buenos Aires', '**5.739 recordings**', 'Incluye mensajes meteorológicos `Argentinian Spanish` + **90 `Peninsular Spanish`**; filtrar peninsular'],
        ['**SLR71**', '**Chile**', 'No confirmado', 'Chilean Spanish'],
        ['**SLR72**', '**Colombia**', 'No confirmado', 'Colombian Spanish; página dice “Columbian Spanish”, pero país es Colombia'],
        ['**SLR73**', '**Perú**', 'No confirmado', 'Peruvian Spanish'],
        ['**SLR74**', '**Puerto Rico**', 'No confirmado', 'Puerto Rico Spanish; **no país LatAm independiente pero hispanohablante**'],
        ['**SLR75**', '**Venezuela**', 'No confirmado', 'Venezuelan Spanish'],
    ],
    widths=[1.6, 3.2, 3.0, 9.2],
)
p('**Qué te sirve:** país por dataset, claro; habla transcrita de voluntarios, alta calidad indicada; Fase '
  '**acento básico** antes de conversación; entrenamiento/replay por país; no usar como eval santiaguero.')
p('**Cómo explotarlo al máximo:** crear `country` manual por dataset; no depender de `client_id`; `SLR61`: separar '
  'Buenos Aires vs `Peninsular Spanish`; speaker-disjoint si `line_index.tsv` trae IDs; inspeccionar si `FileID` '
  'permite agrupar por speaker. **No confirmado automático speaker_id**; no asumir; balancear tamaño por país; peso '
  'por país, no por número de clips; revisar transcripts y audio QC.')
p('**Limitaciones:** **CC-BY-SA 4.0**: atribución + share-alike; revisar obligaciones si distribuyes derivados; '
  '**habla leída**, no conversación; no hay metadatos de emoción/rol; no todos los tamaños verificados; país por '
  'dataset, **no por clip**; speaker IDs no confirmados en la card.')
p('**Referencias:** `https://openslr.org/61/`, `https://openslr.org/71/`, `https://openslr.org/72/`, '
  '`https://openslr.org/73/`, `https://openslr.org/74/`, `https://openslr.org/75/`, paper '
  '`https://www.aclweb.org/anthology/2020.lrec-1.801`, `https://github.com/googlei18n/language-resources/issues`.')

h2('2.4 CIEMPIESS-UNAM — México')
p('**Fuente:** `https://www.ciempiess.org/about`. **Nombre:** `CIEMPIESS Corpus`, *“Corpus de Investigación en '
  'Español de México del Posgrado de Ingeniería Eléctrica y Servicio Social”*. **Country:** **México**, no LatAm '
  'completa. **Open source:** proyecto dice *“develop and share free and open-source tools for speech processing '
  'in Spanish”* y contribuir a tecnologías para México/LatAm.', space_after=Pt(4))
p('**Qué te sirve:** Mexican Spanish real; complemento para México antes de conversación.')
callout(
    'CIEMPIESS-UNAM — NO VERIFICADO',
    '**Conversacional vs lectura no confirmado**. **Tamaño no confirmado**. **Licencia exacta no confirmada**. '
    '**URL de descarga no verificada**. No confirma speaker metadata/country por clip.',
)
p('**Referencias:** `https://www.ciempiess.org/about`, `https://www.ciempiess.org`. **No incluir como garantía:** '
  '`CIEMPIESS-LIGHT`, `CIEMPIESS-BALANCE`, `CIEMPIESS-MOTRICIDAD`, etc. no verificados.')

h2('2.5 CIEMPIESS-PNPD — diccionario, no audio')
p('**Fuente:** `https://www.ciempiess.org/articulo/12/releasing-of-the-ciempiess-pnpd-in-the-opencor2019-conference`. '
  '**Qué es:** `CIEMPIESS Proper-Names Pronouncing Dictionary`, **>200.000 entradas**, recurso fonético/pronunciación. '
  '**No es dataset de audio**; sirve para normalización/pronunciación, no entrenar voz. **Licencia no verificada '
  'aquí.** **Recurso lista:** `opencor.gitlab.io/corpora-list/`. **No es conversacional.**')

h2('2.6 CML-TTS Spanish — `SLR146`')
p('**Fuente:** `https://openslr.org/146/`. **Qué es:** **CML-TTS**, *“Multilingual Dataset for Speech Synthesis in '
  'Low-Resource Languages”*. **Tipo:** **TTS**, audiolibros **reading** desde **LibriVox2**, books public domain '
  'desde Project Gutenberg. **Spanish file:** `cml_tts_dataset_spanish_v0.1.tar.bz`. **Sample rate:** **24 kHz**. '
  '**License:** **CC-BY 4.0**. **Checksums:** OpenSLR lista `md5sum`; debe verificarse tras descarga.', space_after=Pt(4))
p('**Qué te sirve:** material **TTS**, no solo ASR; habla leída, posible multi-speaker según audiolibros, sin '
  'conversación confirmada; 24 kHz adecuado a CosyVoice.')
p('**Limitaciones:** **No confirma LatAm** ni país por clip; **no conversacional**; no confirma duración exacta '
  'Spanish; habla de audiolibros/prosodia narrada, no santiaguera; atribución + verificar variante española.')
p('**Referencias:** `https://openslr.org/146/`; cita BibTeX listada en OpenSLR.')

h2('2.7 Patriae `Voces Cubanas` — relacionado con modelo, no raw dataset público confirmado')
p('**Fuente:** `https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`.', space_after=Pt(4))
tabla(
    ['Campo verificado', 'Valor'],
    [
        ['Modelo', 'Patriae TTS español acento cubano, F5-TTS base `F5TTS_Base (model_1200000.pt)`'],
        ['Dataset nombrado', '`Voces Cubanas`'],
        ['Muestras', '**2.820**'],
        ['Duración', '**~5 horas**'],
        ['Duración media', '**6.4 s**'],
        ['Audio', 'WAV **24-bit 24 kHz mono**'],
        ['Speakers', 'múltiples hombres/mujeres, diversas provincias'],
        ['Textos', 'obras literarias cubanas + universales; lista 8 obras'],
        ['Conversacional', '**No**; grabaciones limpias estudio y textos literarios'],
        ['Licencia modelo', '**MIT** en card'],
        ['Licencia dataset', '**No confirmada**'],
        ['Licencia base F5-TTS', 'F5-TTS original separado; **no mezclar automáticamente**; ver `SWivid/F5-TTS`: código MIT / pesos CC-BY-NC'],
    ],
    widths=[4.4, 12.6],
)
p('**Qué te sirve:** teacher cubano para synthetic data, si su uso está permitido; Cuban Spanish base, no LatAm '
  'completo; referencias cubanas.')
p('**Limitaciones:** **No es raw dataset público verificado**; es model card; **no conversacional**; `Voces Cubanas` '
  'raw download/licencia no verificado; `MIT` del modelo no prueba licencia del dataset subyacente; `F5-TTS` pesos '
  'base CC-BY-NC; revisar compatibilidad.')
p('**Referencias:** `https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`, '
  '`https://github.com/SWivid/F5-TTS`, `https://arxiv.org/abs/2410.06885`.')

# ============================================================
# 3. HABLA CONVERSACIONAL / ESPONTÁNEA
# ============================================================
h1('3. Habla conversacional / espontánea')
p('Esta es la fase más difícil. Revisamos qué hay de conversación real y por qué ninguna opción pública cumple '
  'todos los requisitos a la vez.')

h2('3.1 CALLHOME Spanish Speech `LDC96S35` + transcripts `LDC96T17`')
p('**Fuente:** `https://catalog.ldc.upenn.edu/LDC96S35`, `https://catalog.ldc.upenn.edu/LDC96T17`, lexicon '
  '`https://catalog.ldc.upenn.edu/LDC96L16`. **IDs reales verificados:** speech `LDC96S35`, transcripts '
  '`LDC96T17`, lexicon `LDC96L16`.', space_after=Pt(4))
p('**Qué es:** ~**38 horas**. **120 conversaciones telefónicas no guionizadas** (`unscripted telephone '
  'conversations`) entre hispanohablantes nativos. Llamadas originadas en **North America** y dirigidas a '
  'ubicaciones en el extranjero. Temas propios; la mayoría llama a familia/amigos. Hasta **30 min** por llamada. '
  '**8 kHz u-law SPHERE compressed with SHORTEN**. Train/dev/eval; algunos SPHERE corregidos actualización 2018. '
  '**Transcripts separados** `LDC96T17`. `CALLHOME Spanish` parte de serie CALLHOME; no confundir con otros '
  'idiomas de la serie.')
p('**Qué te sirve:** **conversación real**, no lectura; diarización, solapes, turnos, acústica telefónica, '
  'robustez; train/dev + eval subset; base conversacional antes de fine-tuning conversacional, si licencia '
  'permite; combinar con audio limpio de otras fuentes.')
p('**Cómo explotarlo al máximo:** **no entrenar TTS limpio solo con esto**; usar como **augmentación/replay** + '
  'paquete acústico limpio; diarizar, separar single-speaker; excluir segmentos solapados si objetivo es voz limpia; '
  'probar raw vs enhanced vs source-separated vs mixed; **8 kHz no permite recuperar 24 kHz real**; validar '
  'transcripts contra ASR actual y muestra humana; crear eval separado; no mezclar train/eval de LDC.')
p('**Limitaciones:** **no gratis confirmado**; LDC `View Fees`, requiere acceso/licencia. No declarar CC; **no '
  'etiqueta país por clip**; nativo hispanohablante, **no específicamente LatAm**, ni por país; **8 kHz**, no TTS '
  'de estudio; ruido telefónico, solapes, family/private content; revisar privacidad; transcripciones separadas y '
  'posibles errores.')

h2('3.2 TEDx Spanish Corpus `SLR67`')
p('**Fuente:** `https://openslr.org/67/`. **ID:** `SLR67`.', space_after=Pt(4))
p('**Qué es:** Spanish desde TEDx. **24 h**. Habla **espontánea** de varios expositores. **Monólogo, no diálogo.** '
  'Transcripciones lowercase sin puntuación. Mayormente hombres. Collected process parcialmente UNAM México City + '
  'CIEMPIESS-UNAM; cita `Mexico City`. **CC-BY-NC-ND-4.0**.')
p('**Qué te sirve:** habla espontánea real; no país por hablante; **México como lugar de recolección**, no '
  '`country=MX` por clip confirmado.')
p('**Limitaciones:** **no comercial**; **no derivados**. No sirve para fine-tuning que produce modelo derivado si '
  'se interpreta ND estrictamente; no conversación multi-parlante; transcripts sin puntuación; necesita limpieza '
  'pero **ND limita redistribución**, no necesariamente uso interno; revisar legal; gender imbalance; no confirma '
  'calidad TTS.')
p('**Conclusión:** útil para investigación no comercial si se permiten transformaciones; **no recomendado para tu '
  'modelo comercial**.')

h2('3.3 No encontrado / NO VERIFICADO conversacional LatAm')
callout(
    'No encontramos un dataset conversacional LatAm que cumpla todo',
    'No se pudo verificar con fuente primaria accesible un dataset que sea simultáneamente: **conversacional/'
    'diarizado multi-parlante**; **LatAm por país por clip**; **gratis**; **licencia permisiva**; **calidad TTS**; '
    '**transcrito**. Tampoco se verificó **`Common Voice Spontaneous Speech` español**. No lo incluyas como hecho; '
    'buscar manualmente en **Mozilla Data Collective**. **Fisher Spanish**, **CALLFRIEND Spanish**, **C-ORAL-ROM**, '
    '**C-ORAL-ES**, etc. no se incluyen como verificados porque no se pudieron revisar licencias/tamaños primarios '
    'en esta revisión.',
)

doc.add_page_break()

# ============================================================
# 4. ESPAÑOL GENERAL / NO LATAM POR PAÍS
# ============================================================
h1('4. Español general / no LatAm por país')
p('Estos datasets son español, pero no están etiquetados por país LatAm. Sirven como replay o volumen, no como '
  'acento regional.')

h2('4.1 VoxPopuli Spanish `ES`')
p('**Fuente:** `https://huggingface.co/datasets/facebook/voxpopuli`, raw README. **ID:** `facebook/voxpopuli`, '
  'config `es`. **Language:** Spanish `es`. **Spanish transcribed hours:** **166 h**. **Spanish speakers:** **305**. '
  '**Audio:** **16 kHz**. **Source:** European Parliament recordings 2009–2020. **License:** `cc0-1.0` + `other`; '
  'raw dice dataset CC0 + revisar European Parliament legal notice. **Metadata:** `audio_id`, `language`, `audio`, '
  '`raw_text`, `normalized_text`, `gender`, `speaker_id`, `is_gold_transcript`, `accent`. **Speakers:** EU '
  'officials, not necessarily LatAm. **Speaking style:** spontaneous parliamentary speech + forced alignment; '
  '**not guaranteed conversational dialogue**.', space_after=Pt(4))
p('**Qué te sirve:** replay multilingüe español; **no conversación LatAm**; no country label fiable por país LatAm.')
p('**Referencias:** `https://huggingface.co/datasets/facebook/voxpopuli`, `https://github.com/facebookresearch/voxpopuli`, '
  '`https://arxiv.org/abs/2101.00390`, `https://www.europarl.europa.eu/legal-notice/en/`.')

h2('4.2 Multilingual LibriSpeech Spanish `MLS`')
p('**Fuente:** `https://huggingface.co/datasets/facebook/multilingual_librispeech`, raw README; '
  '`https://openslr.org/94`. **ID:** `facebook/multilingual_librispeech`, config `spanish`. **Qué es:** MLS, read '
  'audiobooks LibriVox, no conversación. **Spanish hours:** **917.68 h train** + **9.99 h dev** + **10 h test** '
  'según card. **Spanish speakers train:** **36 M / 50 F** + eval stats según card. **Audio:** **16 kHz**. '
  '**Tasks:** ASR + `text-to-speech` + `text-to-audio` según card. **License:** `cc-by-4.0`; raw dice **Public '
  'Domain + CC-BY-4.0**, revisar. **Metadata:** `audio`, `original_path`, `begin_time`, `end_time`, `transcript`, '
  '`audio_duration`, `speaker_id`, `chapter_id`, `file`, `id`. **Country:** no confirmado.', space_after=Pt(4))
p('**Qué te sirve:** **volumen grande español**; speaker IDs; TTS posible, no conversación; pretraining/replay, no '
  'acento LatAm garantizado.')
p('**Referencias:** `https://huggingface.co/datasets/facebook/multilingual_librispeech`, `https://arxiv.org/abs/2012.03411`, '
  '`https://openslr.org/94`.')

h2('4.3 MediaSpeech Spanish `SLR108`')
p('**Fuente:** `https://openslr.org/108/`, repo `https://github.com/NTRLab/MediaSpeech`, file `ES.zip`. **ID:** '
  '`SLR108`. **Qué es:** MediaSpeech Spanish. **Spanish hours:** **10 h**. **Source:** short segments automatically '
  'extracted from YouTube media videos + manual transcription + processing. **Purpose:** testing **ASR**, not TTS. '
  '**License:** **CC-BY-4.0**. **Country:** no confirmado. **Conversational:** no garantizado.', space_after=Pt(4))
p('**Qué te sirve:** ASR eval / replay; **no recomendado como audio limpio TTS** sin QC fuerte.')
p('**Referencias:** `https://openslr.org/108/`, `https://arxiv.org/abs/2103.16193`.')

doc.add_page_break()

# ============================================================
# 5. AUDIO PARA LIMPIEZA, NOISE ROBUSTNESS Y SOURCE SEPARATION
# ============================================================
h1('5. Audio para limpieza, noise robustness y source separation')
p('Estos datasets **no son habla española LatAm** ni sirven para aprender acento. Sirven para entrenar/probar '
  '**speech enhancement, denoising, source separation, reverb robustness**. Usar con **raw + enhanced + mixed**, '
  'no reemplazar habla real por limpia sintética sin evaluar.')

h2('5.1 Datasets verificados por nombre/fuente')
tabla(
    ['Dataset', 'Fuente verificada', 'Uso'],
    [
        ['**MUSAN `SLR17`**', '`https://openslr.org/resources.php`, `https://openslr.org/17/`', 'corpus audio con **music, speech, noise**; aumentación/noise; no habla LatAm'],
        ['**Room Impulse Response and Noise Database `SLR28`**', '`https://openslr.org/resources.php`, `https://openslr.org/28/`', '**simulated + measured RIR**, noise; 16 kHz 16-bit; reverb/noise augmentation; no habla LatAm'],
        ['**Simulated Room Impulse Response Database `SLR26`**', '`https://openslr.org/resources.php`, `https://openslr.org/26/`', 'RIR simulado; reverb augmentation'],
        ['**Aachen Impulse Response Database `SLR20`**', '`https://openslr.org/resources.php`, `https://openslr.org/20/`', 'RIR; reverb augmentation'],
        ['**Microsoft DNS Challenge**', '`speechbrain` recipe `recipes/DNS`; `denoiser` DNS; `asteroid` `egs/dns_challenge`', 'speech enhancement/noise suppression; no Spanish garantizado'],
        ['**VoiceBank**', '`speechbrain` recipe `recipes/Voicebank`', 'speech enhancement benchmark; no Spanish garantizado'],
        ['**Valentini**', '`denoiser` `launch_valentini.sh`, `egs/val`', 'speech enhancement; no Spanish garantizado'],
        ['**WHAM!**', '`speechbrain` `recipes/WHAMandWHAMR`, `asteroid` `egs/wham`', 'noisy speech separation; no Spanish garantizado'],
        ['**WHAMR!**', '`speechbrain` `recipes/WHAMandWHAMR`, `asteroid` `egs/whamr`', 'noisy + reverberant speech separation; no Spanish garantizado'],
        ['**LibriMix**', '`asteroid` `egs/librimix`; `speechbrain` `recipes/LibriMix`', 'source separation; no Spanish garantizado'],
        ['**FUSS**', '`asteroid` `data/fuss_dataset.py`', 'sound separation; no Spanish conversacional garantizado'],
        ['**RNNoise noise/RIR data**', '`https://github.com/xiph/rnnoise` README', '`background_noise.sw`, `foreground_noise.sw`, `rnnoise_contributions.tar.gz`, `measured_rirs-v2.tar.gz`; para entrenar enhancer; no Spanish TTS'],
    ],
    widths=[4.6, 5.6, 6.8],
)

h2('5.2 Limitaciones')
bullet('No garantizan español.')
bullet('No son datasets de voz LatAm.')
bullet('Licencias deben revisarse por dataset/modelo, no inferirse de la toolkit.')
bullet('Calidad de limpieza no implica mejor TTS.')

p('**Referencias:** `https://openslr.org/resources.php`, `https://github.com/speechbrain/speechbrain`, '
  '`https://github.com/asteroid-team/asteroid`, `https://github.com/facebookresearch/denoiser`, '
  '`https://github.com/xiph/rnnoise`, `https://github.com/microsoft/DNS-Challenge`.')

doc.add_page_break()

# ============================================================
# 6. CÓMO EXPLOTARLOS AL MÁXIMO PARA VOZLATAM LATAM
# ============================================================
h1('6. Cómo explotarlos al máximo para VozLatam LatAm')

h2('6.1 Orden recomendado')
p('```text\n0. QC + licencia + metadata\n1. CosyVoice 3 base\n2. Fase A — ACENTO:\n   public LatAm read speech + Common Voice + FLEURS + CML-TTS + VozLatam real\n   replay por país + eval speaker-disjoint por país\n3. Fase B — ROBUSTEZ:\n   CALLHOME + telefonía propia + ruido/reverb datasets\n   raw + enhanced + source-separated + noise augmentation\n4. Fase C — CONVERSACIÓN:\n   corpus conversacional propio por país + diarización + single-speaker\n   preservar turnos/backchannels + synthetic filtered + eval conversacional\n5. Modelo LatAm + adapters país/variante\n```', space_after=Pt(6))

h2('6.2 Maximizar datos escasos')
bullet('No tratar país = idioma. Preservar `country`, `region`, `accent`, `variant`, `native_country`, `residence_country`.')
bullet('No mezclar Cuba santiaguero como LatAm general.')
bullet('No entrenar solo con dataset más grande. Balancear país/variante; caps por país; oversampling países pequeños.')
bullet('No usar eval en synthetic. Anti-fuga texto + speaker + referencias.')
bullet('No romper speaker-disjoint. `client_id`, `speaker_id`, `native_country` etc.')
bullet('No usar outputs sin licencia. Dataset original + tool license + model license + output license + output training rights.')
bullet('No inferir country/accent si no está etiquetado. Crear metadata manual verificada o `unknown`.')
bullet('No borrar raw. `raw`, `enhanced`, `separated`, `augmented`, `synthetic`.')
bullet('No limpiar todo. En conversación, preservar risas, respiraciones, pausas, backchannels si son objetivo.')
bullet('No dejar ruido/solapes pasar. Single-speaker para TTS, diarización para conversación.')
bullet('No confiar en transcripts. WER ASR + sample manual.')
bullet('No confiar en enhancer. `raw vs enhanced vs mixed` + downstream TTS metrics.')
bullet('No solo habla leída. Lectura = acento; conversación = prosodia real.')
bullet('No solo datos propios. Público + propio + sintético filtrado.')
bullet('No solo sintético. Real anchor + quality gates + max rounds + drift checks.')

h2('6.3 Evaluación que te falta añadir')
tabla(
    ['Benchmark', 'Por qué'],
    [
        ['`BASELINE_ZEROSHOT.md`', 'Medir CosyVoice3 base antes de entrenar'],
        ['Eval speaker-disjoint **por país/variante**', 'No medir solo santiaguero'],
        ['`EVAL_PROTOCOL.md`', 'WER normalización, SIM refs, UTMOS, MOS panel, RTF/latencia'],
        ['`DATA_QC_REPORT.md`', 'Clips filtrados, ruido, solapes, transcript errors, speaker outliers'],
        ['`LICENSE_ANALYSIS.md`', 'Dataset + base + teacher + LoRA + output'],
        ['Raw vs enhanced vs mixed', 'Probar limpieza real'],
        ['Conversational eval', 'Turn-taking, solapes, backchannels no solo WER'],
    ],
    widths=[6.2, 10.8],
)
p('**Métricas:** WER/Whisper; ECAPA/WavLM speaker similarity; UTMOS/DNSMOS/NISQA; human MOS por país; RTF/latency; '
  'diarization accuracy; conversation quality; speaker-disjoint. Para limpieza: PESQ/POLQA, STOI/ESTOI, SI-SDR, SNR '
  'si hay referencia; DNSMOS/UTMOS si no.')

doc.add_page_break()

# ============================================================
# 7. LIMITACIONES GLOBALES (NO NEGOCIABLES)
# ============================================================
h1('7. Limitaciones globales (no negociables)')
limitaciones = [
    'No hay public + conversational + country-labeled + permissive + TTS-quality + LatAm-completo dataset encontrado.',
    'No hay public Cuban conversational dataset verificado equivalente a VozLatam; Patriae es Cuban TTS no conversacional.',
    'No hay garantía `country` en Common Voice; `accent` no es país.',
    'OpenSLR country sets son país por dataset, no conversacional.',
    'FLEURS `es_419` no es país.',
    'CALLHOME no es gratis confirmado, no país por clip, no LatAm-only, 8 kHz no-TTS.',
    'TEDx Spanish no comercial/no derivatives.',
    'CML-TTS no LatAm confirmado.',
    'CIEMPIESS licencia/conversacional no verificada.',
    'Patriae raw `Voces Cubanas` no verificado; model MIT no implica dataset MIT.',
    'F5-TTS pesos base CC-BY-NC no es libre comercial automático.',
    'Speech enhancement no recupera bandwidth perdido ni garantiza mejor TTS.',
    'Ruido/separación datasets no son habla LatAm.',
    'No se verificó exhaustividad total Internet; websearch bloqueado en algunas consultas; revisar MDC/OpenSLR/LDC manualmente.',
    'Licencias pueden cambiar; releer términos antes de entrenar/redistribuir.',
]
for i, lim in enumerate(limitaciones, 1):
    bullet(lim, bold_prefix=f'{i}. ')

doc.add_page_break()

# ============================================================
# 8. REFERENCIAS PRIMARIAS
# ============================================================
h1('8. Referencias primarias')

h2('8.1 Dataset privado / proyecto')
for ref in [
    '`DTset_organizado/metadata.csv`',
    '`DTset_organizado/speakers.csv`',
    '`DTset_organizado/train.txt`',
    '`DTset_organizado/eval.txt`',
    '`README.md`',
    '`ANALISIS_DATASET.md`',
    '`INVESTIGACION_VOZLATAM.md`',
    '`PLAN_MAESTRO_VOZLATAM.md`',
]:
    bullet(ref)

h2('8.2 Common Voice / MDC')
for ref in [
    '`https://mozilladatacollective.com`',
    '`https://huggingface.co/datasets/mozilla-foundation/common_voice_17_0/raw/main/README.md`',
    '`https://community.mozilladatacollective.com/faq-can-i-get-the-common-voice-or-other-mdc-datasets-from-other-platforms-like-github-or-hugging-face/`',
]:
    bullet(ref)

h2('8.3 FLEURS')
for ref in [
    '`https://huggingface.co/datasets/google/fleurs`',
    '`https://huggingface.co/datasets/google/fleurs/raw/main/README.md`',
]:
    bullet(ref)

h2('8.4 OpenSLR')
for ref in [
    '`https://openslr.org/resources.php`',
    '`https://openslr.org/61/`',
    '`https://openslr.org/71/`',
    '`https://openslr.org/72/`',
    '`https://openslr.org/73/`',
    '`https://openslr.org/74/`',
    '`https://openslr.org/75/`',
    '`https://openslr.org/146/`',
    '`https://openslr.org/67/`',
    '`https://openslr.org/108/`',
    '`https://openslr.org/94/`',
    '`https://openslr.org/17/`',
    '`https://openslr.org/28/`',
    '`https://openslr.org/26/`',
    '`https://openslr.org/20/`',
    '`https://www.aclweb.org/anthology/2020.lrec-1.801`',
    '`https://github.com/googlei18n/language-resources/issues`',
]:
    bullet(ref)

h2('8.5 CIEMPIESS')
for ref in [
    '`https://www.ciempiess.org`',
    '`https://www.ciempiess.org/about`',
    '`https://www.ciempiess.org/articulo/12/releasing-of-the-ciempiess-pnpd-in-the-opencor2019-conference`',
    '`https://www.ciempiess.org/articulo/16/updated-transcriptions-for-ciempiess-test`',
    '`https://www.ciempiess.org/articulo/13/librivox-spanish-corpus-published-by-ldc`',
    '`https://opencor.gitlab.io/corpora-list/`',
]:
    bullet(ref)

h2('8.6 CALLHOME / LDC')
for ref in [
    '`https://catalog.ldc.upenn.edu/LDC96S35`',
    '`https://catalog.ldc.upenn.edu/LDC96T17`',
    '`https://catalog.ldc.upenn.edu/LDC96L16`',
]:
    bullet(ref)

h2('8.7 VoxPopuli / MLS')
for ref in [
    '`https://huggingface.co/datasets/facebook/voxpopuli`',
    '`https://github.com/facebookresearch/voxpopuli`',
    '`https://arxiv.org/abs/2101.00390`',
    '`https://www.europarl.europa.eu/legal-notice/en/`',
    '`https://huggingface.co/datasets/facebook/multilingual_librispeech`',
    '`https://arxiv.org/abs/2012.03411`',
]:
    bullet(ref)

h2('8.8 Patriae / F5-TTS')
for ref in [
    '`https://huggingface.co/somosnlp-hackathon-2026/patriae-cuban-speech-tts-model`',
    '`https://github.com/SWivid/F5-TTS`',
    '`https://arxiv.org/abs/2410.06885`',
]:
    bullet(ref)

h2('8.9 CML-TTS')
bullet('`https://openslr.org/146/`')

h2('8.10 MediaSpeech')
for ref in [
    '`https://openslr.org/108/`',
    '`https://github.com/NTRLab/MediaSpeech`',
    '`https://arxiv.org/abs/2103.16193`',
]:
    bullet(ref)

h2('8.11 Limpieza / separación')
for ref in [
    '`https://github.com/speechbrain/speechbrain`',
    '`https://github.com/asteroid-team/asteroid`',
    '`https://github.com/facebookresearch/denoiser`',
    '`https://github.com/xiph/rnnoise`',
    '`https://github.com/Rikorose/DeepFilterNet`',
    '`https://github.com/microsoft/DNS-Challenge`',
]:
    bullet(ref)

doc.add_page_break()

# ============================================================
# 9. ESTADO DE VERIFICACIÓN
# ============================================================
h1('9. Estado de verificación')
p('**Revisión secundaria realizada:** se re-visitaron fuentes para FLEURS, Common Voice notice, OpenSLR '
  '`SLR61/71/72/73/74/75/146/67/108`, CML-TTS, VoxPopuli, MLS, CALLHOME, Patriae, CIEMPIESS, F5-TTS y herramientas '
  'de limpieza. **No se inventaron URLs, tamaños, etiquetas ni licencias.** Cuando no se pudo confirmar, se marcó '
  '`NO VERIFICADO`.')
p('**Pendiente manual antes de usar:** revisar actual `validated.tsv` de Common Voice, términos MDC, LDC fees, '
  'licencia raw `Voces Cubanas`, `Patriae`, CIEMPIESS, output rights, consentimiento y share-alike.')

doc.save(OUT)
print(f'OK: {OUT}')


