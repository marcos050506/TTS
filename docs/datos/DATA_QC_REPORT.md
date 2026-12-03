# DATA QC REPORT — VozLatam

> **Fecha:** 01-dic-2026. **Fuente única:** `DTset_organizado/metadata.csv` (1.501 filas = 1.500 clips únicos). **Script:** `scripts/regenerar_manifiestos_qc.ps1` (versionado, RNG semilla 42).

## 1. Resumen

| Métrica | Valor |
|---|---|
| Clips totales | 1.501 filas = 1.500 clips únicos (41,52 min) / 54 speakers |
| train | 1.194 clips / 41 speakers / 32,87 min (mediana 1,34 s) |
| dev | 162 filas = 161 clips únicos / 7 speakers / 4,17 min |
| eval | 145 clips / 6 speakers / 4,52 min (mediana 1,48 s) |
| Audio faltante | **0 / 1.500** |
| Encoding | metadata.csv UTF-8 correcto; los manifiestos viejos tenían mojibake |

## 2. Manifiestos regenerados (bloqueo resuelto)

- **Evidencia del bloqueo:** `train.csv`/`eval.csv` viejos eran formato F5 con rutas absolutas a `D:\Marcos\Prog\TTS\DTset_organizado\...` (inexistente en este repo), sin `speaker_id`, y con texto en mojibake (`prestó` → `prest??`, línea 2 del train.csv viejo).
- **Resuelto:** `manifests/train.csv`, `dev.csv`, `eval.csv` (pipe-separados, header `audio_path|speaker_id|text|duracion`, rutas relativas a `DTset_organizado`, UTF-8 sin BOM — verificado con "prestó" correcto). `eval.csv` viejo reconstruido por basename: **145/145 match, 0 sin match, 6 speakers** (berta, cecilia, concepcion, idalberto, marlen, sergio).
- El split eval quedó **idéntico** al original por construcción; solo se añadió `dev`.

## 3. Dev split (regla pre-registrada, 3 revisiones antes de entrenar — todas documentadas)

- Rev 1 (plan v2.2): 20–45 clips → solo **2 candidatos** (la mayoría de speakers medios tienen edad 100+ sospechosa o <20 clips).
- Rev 2: ≥15 clips → permitía que helena (206 clips) dominara el dev y lo dejara en 1–2 speakers.
- **Rev 3 (final):** candidatos 15–60 clips, sin infiltrados, edad < 100; semilla 42, estratificado por sexo (máx 4/sexo), meta ≥150 clips y ≥6 speakers, tope 250.
- **Resultado congelado — 7 speakers / 162 clips:** amalia (M, 16, ≤42), adelaida (M, 17, ≤30), liliana (M, 32, ≤86), sucel (M, 50, ≤27), martinez (H, 16, ≤44), pedro@Hoy (H, 16, ≤31), saldivar (H, 15, ≤78).
- Los 8 speakers grandes (helena 206, ivon 129, liuba 115, ruben 110, nelson 104, jimena 97, carlos@Coo 88, orlando 73) **se quedan en train**.

## 4. Infiltrados — nomenclatura corregida

- Los **12 códigos de hablante a nivel PDF** provienen del registro `Identificac-gral-grabaciones.pdf` (no hay `infiltrados.json` versionado: `.gitignore` excluye `*.json`): son etiquetas por-grabación (letras `b`, `c`, `d`… o valores ambiguos: celia="b", graciela="c", berta="24", maría="108") que el parser no pudo mapear a personas únicas.
- En metadata, la columna `es_infiltrado=True` marca **2 speakers / 14 clips** (berta 13 + fátima 1), que son exactamente los **14 clips sin edad numérica**.
- ⚠️ **berta es speaker de eval.** Impacto en el gate: nulo (SIM/WER no usan edad). Riesgo residual: identidad incierta (código por-grabación) — verificación pendiente de que sus clips de eval suenan a una sola voz (check de Fase 0, escucha de ~13 clips).
- fátima (1 clip, train) queda en train por defecto, excluida de dev y sintético por la regla.

## 5. Edades extremas (100–121) — 14 speakers, 361 clips / 9,76 min / 24,1 %

| Speaker | Clips | Edad | Speaker | Clips | Edad |
|---|---|---|---|---|---|
| liuba | 115 | 103 | fonseca | 8 | 121 |
| nelson | 104 | 104 | pedro@Car | 7 | 100 |
| puchunga | 39 | 106 | gorriaran | 6 | 120 |
| patricia | 33 | 111 | carlos@Cli | 4 | 109 |
| vilma | 23 | 110 | froilan | 3 | 102 |
| carlos@Cono | 12 | 109 | calixta | 3 | 107 |
| carmela | 2 | 112 | silvia | 2 | 113 |

Los valores vienen de la fuente (`valor_edad_original` coincide). **Verificación contra `Identificac-gral-grabaciones.pdf`: COMPLETADA (01-dic-2026)** — el PDF declara literalmente, en el formato `código-letra = Nombre = edad` (grabaciones TD059–TD096): `L = Liuba = 103`, `N = Nelson = 104`, `P = Puchunga = 106`, `V = Vilma = 110`, `P = Patricia = 111`, `F = Fonseca = 121`. **No hay error de parseo**: los valores son los declarados en el registro. Que 103–121 sean edades biológicas o códigos de otra índole no se puede resolver desde el PDF — se reporta como dato de origen fiel pero implausible; decisión de producto: no usar `edad` de estos speakers en la interpolación hasta confirmación del dueño del corpus. Nótese que maría (código infiltrado del PDF) tiene valor_pdf="108", y carlos/pedro reutilizados tienen edades 109/100 — patrón consistente con valores del PDF que **no son edades biológicas**. Si el PDF confirma que no son edades: excluir la columna edad de estos speakers de la interpolación (edad, sexo) del producto; el audio y el entrenamiento no cambian.

## 6. Códigos de speaker reutilizados (riesgo de identidad)

- **carlos:** carlos@Coo (edad 34, 88 clips) | carlos@Cono (edad 109, 12) | carlos@Cli (edad 109, 4) — posiblemente la misma persona con edades contradictorias.
- **pedro:** pedro@Hoy (edad 31, 16) | pedro@Car (edad 100, 7).
- Tratamiento: como speakers separados para entrenar no hay daño; **para la interpolación (edad, sexo) del producto, estos campos NO son confiables** para speakers reutilizados. QC pendiente: confirmar por escucha si carlos@Coo/Cono/Cli son la misma voz.

## 7. `DTset_organizado/None/` — eliminado

- 28 archivos; **28/28 con gemelo byte-idéntico en `unknown/`** (SHA-256), **0 referencias** en metadata.
- El plan (v2.2, QC paso 1) pre-autorizaba el borrado bajo exactamente esas condiciones. **Eliminado el 01-dic-2026.** `unknown/` se conserva (eval lo referencia).

## 8. Inventario de patrones textuales (auditoría TN de S1)

De 1.501 filas (1.500 clips únicos; case-sensitive):

| Patrón | Clips | % | Implicación |
|---|---|---|---|
| Con dígitos | 92 | 6,1 % | El TN usa `inflect` en inglés — auditoría obligatoria en S1 con estos textos |
| Marcas `< >` (artefactos de transcripción) | 46 | 3,1 % | Ej: `< MINFAR >`, `< que va a >`, `>3` — definir política de limpieza en preprocesamiento |
| Montos en palabra (peso/pesos/cuc/cup) | 13 | 0,9 % | Términos monetarios cubanos — pronunciación a validar |
| Siglas 2+ MAYÚSC | 9 | 0,6 % | Ej: MINFAR |
| Porcentajes / `$` / abrev (q, x, tb) / >200 chars / vacíos | 0 | 0 % | — |

Ejemplos con dígitos (para S1): "1 va el esposo de Mirta >3.", "1,", "Fíjate que yo quería su dirección y todo para 2".

## 9. Decisiones abiertas

1. **Edades 100–121:** verificadas contra el PDF (§5); el problema no es de parseo. No usar la columna `edad` de estos 14 speakers en la interpolación hasta confirmación del dueño del corpus.
2. **berta en eval:** sin edad y con identidad incierta — mantener (no afecta el gate); escucha de verificación en Fase 0.
3. **Artifacts `< >`:** **resuelto (02-dic-2026)** — política `strip_angle` en `kit/build_dataset.py`: se eliminan `<` y `>` del texto de entrenamiento (marcas de interrupción del transcriptor, 3,1 % de los clips). No se toca el texto de dev/eval que consume `EVAL_PROTOCOL.md`; solo el corpus de entrenamiento. Justificación: son ruido de transcripción, no contenido.

## 10. Formatos de audio y duraciones (hallazgo del kit de entrenamiento)

- **1 archivo con extensión `.wav` es en realidad AIFF-C**: `73/Deje_18.wav` (speaker `andres`, train), cabecera `FORM/AIFF`, 1 canal, 16 bits, 113.789 frames a 44,1 kHz = **2,58 s**. Su `duracion` venía **vacía** en `metadata.csv` (el sondeo del organizador falló) y por eso `manifests/train.csv` tenía esa fila sin duración.
- **Corregido**: la fila de `train.csv` ahora declara `2.58` (valor medido en la cabecera AIFF, no estimado). Reproducibilidad: `regenerar_manifiestos_qc.ps1` sigue sin soportar AIFF; `kit/build_dataset.py` **re-mide la duración desde el audio** y normaliza todo a PCM16 24 kHz, de modo que la duración del manifiesto ya no se usa para el filtro.
- **Resto del corpus**: 1.500/1.501 archivos son RIFF/WAVE canónicos, 44,1 kHz, 16 bits, mono (muestreo de 3 clips + verificación de cabecera de los 1.501).
- **Clips cortos** (recuento exacto tras deduplicar y medir el AIFF): train 27 < 0,25 s · 114 < 0,50 s · 397 < 1,0 s · **32,87 min**. El yaml oficial (`min_length: 100` = 1 s) descartaría el 33 % del corpus; el config del kit usa `min_length: 25` (0,25 s) y solo pierde los 27 clips más cortos.
- **1 fila duplicada en `metadata.csv`**: `44/Dat_2.wav` aparece dos veces (textos `OK.` y `Yo sí tengo, pero en mi oficina.`), ambas en **dev**. Dev son por tanto **162 filas = 161 clips únicos** (4,17 min). No se regeneran los manifiestos (cambiaría el split congelado): `kit/build_dataset.py` deduplica por audio conservando la transcripción más larga, y el plan de eval deduplica por `utt`. Sin fuga entre splits (intersección de rutas train∩dev∩eval = 0, verificado).
