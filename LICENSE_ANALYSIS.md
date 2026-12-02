# LICENSE ANALYSIS — VozLatam

> **Fecha de consulta:** 01-dic-2026. Registro vivo: cada fila indica fecha y evidencia. Cambios de licencia aguas arriba invalidan este análisis.

## 1. Modelo base — Fun-CosyVoice3-0.5B-2512

| Campo | Valor |
|---|---|
| Estado anterior | "Licencia no visible en model card" → tratado como BLOQUEANTE (plan v2.2, commit `41525b2`) |
| **Estado actual (01-dic-2026)** | **RESUELTO — `license: apache-2.0`** |
| Evidencia | API de HF: `https://huggingface.co/api/models/FunAudioLLM/Fun-CosyVoice3-0.5B-2512` → `tags: [... "license:apache-2.0"]`, `cardData.license: "apache-2.0"`; README crudo (`/raw/main/README.md`) sin ninguna sección adicional de licencia, términos de uso ni restricciones sobre `llm.pt`/`flow.pt`/`hift.pt` |
| Consecuencia | La redistribución de pesos/fusionados/LoRA está **permitida bajo Apache-2.0** (con aviso de licencia y atribución/NOTICE). El servicio comercial también. `llm.pt`, `llm.rl.pt`, `flow.pt`, `hift.pt`, ONNX viven en el mismo repo cubierto por la declaración |
| Residual | (a) Cumplir NOTICE/atribución de Apache-2.0 en cualquier distribución. (b) Si FunAudioLLM publicara términos adicionales en otra superficie (releases, paper con restricciones), revisar. (c) La declaración es del publicador; no se conocen claims de terceros sobre componentes de los pesos |

## 2. Código — FunAudioLLM/CosyVoice

Apache-2.0 (verificado en repositorio y en `gh_grep`). Sin cambios.

## 3. Componentes de evaluación

| Componente | Licencia | Uso previsto |
|---|---|---|
| faster-whisper | MIT | WER + WER floor (interno y reportable) |
| ECAPA (speaker embed) | Verificar al instalar (SpeechBrain = Apache-2.0) | SIM externo |
| CAMPPlus (`campplus.onnx`) | Incluido en repo CV3 (misma distribución Apache-2.0) | SIM interno |
| DNSMOS | MIT (Microsoft) | Naturalidad primaria |
| UTMOS | MIT (sarulab) | Comparativa entre sistemas |
| AudioSeal | **MIT completo incluidos pesos** (cambio anunciado 12-abr-2024) | Watermarking |

## 4. Datasets (detalle completo en `DATASETS_AUDIO_VOZLATAM.md`)

| Dataset | Licencia | Estado |
|---|---|---|
| OpenSLR SLR61/71/72/73/74/75 | CC-BY-SA 4.0 | ✅ utilizable con atribución + share-alike |
| FLEURS es_419 | CC-BY 4.0 | ✅ |
| TEDx Spanish SLR67 | CC-BY-NC-ND | ⚠️ solo investigación/no comercial |
| Common Voice → Mozilla Datasets | Términos MDC | ❓ pendiente: la página renderiza con JS; verificar términos actuales |
| CALLHOME LDC96S35 / LDC96T17 | Licencia LDC (pago) | ❓ fees pendientes; 8 kHz limita uso TTS |
| **Patriae (Voces Cubanas)** | Código declarado MIT; **licencia del dataset no aclarada** | ⚠️ **plazo: 5 días hábiles desde la solicitud** (plantilla en `PLANTILLA_PATRIAE.md`); sin respuesta → fuera del MVP |
| Corpus propio (Santiago) | Privado, propiedad del proyecto | ✅ interno; política de publicación pendiente de consentimiento de hablantes |

## 5. Dataset sintético (Fase 3)

- Con licencia Apache-2.0 confirmada en los pesos, el sintético generado con el base CV3 **hereda la cadena Apache-2.0** (sin la restricción conservadora que previmos cuando la licencia era desconocida). Se mantienen atribución y NOTICE.
- El teacher para sintético **sigue excluyendo dev y eval speakers** (anti-fuga §2.3 del plan, independiente de la licencia).
- Patriae sigue **condicional**: si su dataset no aclara licencia en 5 días hábiles, no entra al MVP ni como teacher ni como corpus.

## 6. Acciones abiertas

| # | Acción | Dueño | Plazo |
|---|---|---|---|
| 1 | Enviar solicitud de licencia a Patriae (plantilla lista) | Usuario | Hoy + 5 días hábiles |
| 2 | Verificar términos actuales de Common Voice en MDC (JS) | Usuario/asistente con browser | Fase 1 |
| 3 | Fees de LDC para CALLHOME | Usuario | Antes de considerar CALLHOME |
| 4 | Guardar snapshot PDF/JSON de la model card con licencia (evidencia) | Asistente | Hecho 01-dic-2026 (este archivo) |
