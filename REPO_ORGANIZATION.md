# Propuesta de organización del repositorio VozLatam

> **Estado:** propuesta. **No se ha movido nada** salvo lo indicado como «ya hecho».
> **Objetivo:** que el repo se lea por capas (docs / datos / código / entregables) sin romper rutas que el código usa.

## 0. Diagnóstico: qué hay hoy en la raíz

**Código del proyecto (estructurado, se queda):** `kit/` (fine-tuning/eval), `vozlatam/` (web: `backend/`, `web/`, `colab/`), `scripts/`, `manifests/`.

**Datos (grandes, gitignored):** `DTset/`, `DTset_organizado/`.

**Documentación:** ~12 `.md` en la raíz (`PLAN_MAESTRO_VOZLATAM.md`, `EVAL_PROTOCOL.md`, `DATA_QC_REPORT.md`, `LICENSE_ANALYSIS.md`, `PLANTILLA_PATRIAE.md`, `BASELINE_ZEROSHOT.md`, `ARQUITECTURA_WEB_MVP.md`, `ANALISIS_DATASET.md`, `DATASETS_AUDIO_VOZLATAM.md`, `PROYECTO_VOZLATAM_DETALLADO.md`, `README.md`, `TTS_DATASET_SUMMARY.txt`) + sueltos en `docs/` (`ingenieria-web-*.md`, `prompt-maestro.md`, `vibe-coding-*.md`, `docs/referencias/`).

**Artefactos de auditoría / temporales (sin versionar):** `analyze.ps1`, `check_speakers.ps1`, `find_aiff.ps1`, `find_dups.ps1`, `compute_stats.py`, `kit/eval_protocol_HEAD.py`, `1`, `AUDITORIA_KIT.md`, `FINDINGS_REPORT.md`, `audit_findings.md`, `INVESTIGACION_VOZLATAM.md`, `ARQUITECTURA_WEB_VOZLATAM.md`, `RESUMEN_COMPLETO_PROYECTO_A_LLM_MOE.md`.

**Entregables generados:** `INFORME_DTset.docx`, `DATASETS_AUDIO_VOZLATAM.docx`, `BUILD def .docx`, `PITCH_VOZLATAM 1.2.docx`, `vozlatam_pitch_final.pptx`, `Identificac-gral-grabaciones.pdf` (fuente).

**Problemas concretos detectados:**
1. Documentación de 6 naturalezas distintas mezclada en la raíz.
2. Scripts one-shot de auditoría confundidos con código del proyecto (`scripts/` vs sueltos de raíz).
3. Entregables (.docx/.pptx) versionados mezclados con docs técnicas.
4. `.gitignore` con `*.json` global demasiado amplio (ya golpeó una vez: dejó fuera `package.json`/`tsconfig.json` del web — **corregido hoy**).

## 1. Estructura propuesta

```
Vozlatam/
├─ README.md                     # NUEVO: orientación (no el README del dataset, que baja a docs/datos/)
├─ docs/
│  ├─ plan/          PLAN_MAESTRO_VOZLATAM.md · EVAL_PROTOCOL.md · ARQUITECTURA_WEB_MVP.md · ARQUITECTURA_WEB_VOZLATAM.md
│  ├─ datos/         DATA_QC_REPORT.md · ANALISIS_DATASET.md · DATASETS_AUDIO_VOZLATAM.md · TTS_DATASET_SUMMARY.txt · README_dataset.md
│  ├─ legal/         LICENSE_ANALYSIS.md · PLANTILLA_PATRIAE.md · Identificac-gral-grabaciones.pdf
│  ├─ evaluacion/    BASELINE_ZEROSHOT.md
│  ├─ producto/      PROYECTO_VOZLATAM_DETALLADO.md · RESUMEN_COMPLETO_PROYECTO_A_LLM_MOE.md
│  ├─ auditoria/     AUDITORIA_KIT.md · FINDINGS_REPORT.md · audit_findings.md · INVESTIGACION_VOZLATAM.md · kit_eval_protocol_HEAD.py
│  └─ referencias/   (ya existe) + los sueltos de docs/ (ingenieria-web-*, prompt-maestro, vibe-coding-*)
├─ data/                         # Fase 2 (ver §3); hoy en raíz
│  ├─ raw/           DTset/ · DTset_organizado/
│  └─ manifests/     manifests/
├─ kit/                          # sin cambios
├─ vozlatam/                     # sin cambios (web/backend/colab)
├─ scripts/                      # + organizar_dataset.py, agregar_sexo_docs.py, preparar_f5tts.py, md_docx_converter.py
├─ scratch/                      # analyze.ps1, check_speakers.ps1, find_aiff.ps1, find_dups.ps1, compute_stats.py, "1"
└─ deliverables/                 # INFORME_DTset.docx, DATASETS_AUDIO_VOZLATAM.docx, BUILD def.docx, PITCH_*.docx, vozlatam_pitch_final.pptx
```

## 2. Fase 1 — solo documentación y artefactos (segura, sin tocar código)

No cambia ninguna ruta que use código. Solo `.md`/`.docx`/`.pptx`/`.ps1`.

```powershell
# docs por categoría
New-Item -ItemType Directory -Force docs\plan,docs\datos,docs\legal,docs\evaluacion,docs\producto,docs\auditoria | Out-Null
git mv PLAN_MAESTRO_VOZLATAM.md docs\plan\; git mv EVAL_PROTOCOL.md docs\plan\; git mv ARQUITECTURA_WEB_MVP.md docs\plan\
git mv DATA_QC_REPORT.md docs\datos\; git mv ANALISIS_DATASET.md docs\datos\; git mv DATASETS_AUDIO_VOZLATAM.md docs\datos\
git mv LICENSE_ANALYSIS.md docs\legal\; git mv PLANTILLA_PATRIAE.md docs\legal\; git mv Identificac-gral-grabaciones.pdf docs\legal\
git mv BASELINE_ZEROSHOT.md docs\evaluacion\
git mv PROYECTO_VOZLATAM_DETALLADO.md docs\producto\
git mv README.md docs\datos\README_dataset.md          # el README actual es del pipeline del dataset
# scratch y entregables (mayoría sin versionar: usar Move-Item; los versionados con git mv)
New-Item -ItemType Directory -Force scratch,deliverables | Out-Null
Move-Item analyze.ps1,check_speakers.ps1,find_aiff.ps1,find_dups.ps1,compute_stats.py,"1" scratch\
git mv INFORME_DTset.docx,DATASETS_AUDIO_VOZLATAM.docx deliverables\   # solo si están versionados
```

**Aviso:** varios `.md` se citan entre sí por nombre; tras mover, revisar enlaces relativos. `kit/README.md` cita `EVAL_PROTOCOL.md`/`LICENSE_ANALYSIS.md` por nombre (no por ruta) → no se rompe.

## 3. Fase 2 — datos bajo `data/` (requiere actualizar rutas en código)

`manifests/` y `DTset_organizado/` están en la raíz y el código los busca por ruta. Moverlos toca:
- `kit/build_dataset.py` → defaults `--manifests manifests`, `--data-root DTset_organizado`.
- `kit/eval_protocol.py` → `--data-root`/`--manifests` por defecto.
- `vozlatam/backend/scripts/build_voice_catalog.py` → `MANIFESTS_DIR`, `DATASET_DIR`.
- `.gitignore` → `!manifests/*.json`, `DTset_organizado*/`.

**Recomendación:** hacerlo como un commit atómico que actualiza defaults + las 4 referencias + docs, y re-correr los tests del kit y del backend. **No ejecutar sin tu OK.**

## 4. Fase 3 — higiene continua

- `.gitignore`: acotar `*.json` (hoy ya tiene excepción para `manifests/` y `vozlatam/web/`). Alternativa más limpia: quitar `*.json` global e ignorar por carpeta (`vozlatam/backend/data/`, `**/work/`).
- `docs/referencias/` es la única casa de los manuales (hoy hay copias en `docs/` y en `D:\Marcos\Prog\Source\referencias`). Decidir cuál es la fuente.
- Un `README.md` raíz nuevo que oriente (proyecto, fases, dónde está cada cosa) y enlace a `docs/plan/`.

## 5. Qué propongo ejecutar ahora

**Fase 1 completa** (docs + scratch + deliverables) es de bajo riesgo y no toca código. **Fase 2** queda pendiente de tu aprobación por el cambio de rutas.
