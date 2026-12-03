================================================================================

PROYECTO VOZLATAM: PLATAFORMA DE INTELIGENCIA ARTIFICIAL DE VOZ

PARA EL ESPAÑOL DE CUBA Y AMÉRICA LATINA

================================================================================

VERSIÓN: 1.0

FECHA: Octubre 2026

ESTADO: Documento técnico y estratégico base

ENFOQUE: Acceso gratuito inicial / Código abierto parcial / Investigación aplicada

RESUMEN EJECUTIVO

VozLatam es una plataforma de inteligencia artificial de voz diseñada específicamente

para representar con fidelidad las variedades del español hablado en Cuba y,

progresivamente, en el resto de América Latina.

No es un "text-to-speech genérico" más. Es una infraestructura que combina:

Modelos de última generación ajustados con datos conversacionales reales

Capacidad de diseñar voces desde descripciones en lenguaje natural

Clonación y mezcla de voces con control fino

Conocimiento cultural y lingüístico integrado (prosodia, léxico, fonética)

Despliegue flexible: nube, borde (edge) o completamente local (on-premise)

El objetivo inicial es poner esta tecnología a disposición de comunidades,

investigadores, desarrolladores, educadores, creadores y organizaciones

que necesitan voces que suenen como SU gente — no como un locutor neutro

entrenado mayoritariamente en español peninsular o mexicano estandarizado.

La plataforma se construye sobre software abierto, datos curados éticamente,

y una arquitectura que prioriza la soberanía de datos y la privacidad.

PROBLEMA QUE RESUELVE

2.1 El vacío actual

Los principales proveedores de TTS (Google, Amazon, Microsoft, ElevenLabs, OpenAI)

ofrecen "español latinoamericano" como una sola voz o, en el mejor de los casos,

unas pocas variantes (mexicano, colombiano, argentino). Estas voces:

Se entrenan con locutores profesionales leyendo guiones en estudios

Carecen de la prosodia conversacional real: hesiciones, solapamientos,

backchannels ("mmh", "ajá"), cambios de ritmo, risas, suspiros

No reflejan la diversidad interna de cada país: en Cuba no se habla igual

en Santiago de Cuba, La Habana, el campo o entre generaciones distintas

No entienden marcadores culturales: "asere", "qué volá", "jinetero",

"yuma", "tumbar la caña", "estar en la lucha", "resolver"

Requieren enviar audio y texto a servidores externos (privacidad, latencia, costo)

2.2 Consecuencias prácticas

Sistemas de atención telefónica (IVR) que la gente cuelga porque "suenan a robot"

Aplicaciones de accesibilidad que la abuela no entiende o no confía

Terapias y apps de salud mental que fallan por falta de conexión cultural

Materiales educativos para la diáspora que no conectan con la identidad

Audiolibros y podcasts doblados con acentos que rompen la inmersión

Investigadores sin datos ni modelos para español cubano conversacional real

SOLUCIÓN TÉCNICA: ARQUITECTURA HÍBRIDA DE DOS MOTORES

La plataforma combina dos modelos complementarios, cada uno optimizado para

lo que hace mejor, bajo una API unificada.

3.1 Motor A: F5-TTS Patriae (Fine-tuned) — Producción y Long-form

Origen: Modelo base F5-TTS (SWivid, MIT License) → Fine-tune "Patriae"

equipo SomosNLP Hackathon 2026 (CC-BY-NC-SA 4.0 / MIT pesos)

Características:

Arquitectura: Diffusion Transformer + Flow Matching (DiT, ~335M parámetros)

Entrenamiento base: ~5 horas de grabaciones de estudio, textos literarios cubanos

Nuestro aporte: Fine-tune LoRA/QLoRA con dataset conversacional santiaguero real

(ver sección 5) para cubrir registro informal, prosodia natural, léxico cotidiano

Fortalezas:

Estabilidad en generación larga (audiolibros, podcasts, streaming continuo)

Calidad acústica superior para narración continua

Streaming de baja latencia para tiempo real

Inferencia eficiente en GPU modesta (T4, 16GB VRAM)

3.2 Motor B: IndexTTS (Fine-tuned) — Diseño, Clonación, Multi-speaker

Origen: IndexTTS (IndexTeam, Apache 2.0) — Arquitectura codec-LM estilo VALL-E

Características:

Tokens de audio discretos (codec EnCodec/DAC) + Language Model

Soporte nativo para: Voice Design (prompt → voz), Zero-shot cloning (5-10s),

Multi-speaker, Blending (interpolación de embeddings), Control emocional

Fortalezas:

Creación de voces desde descripción textual: "mujer 70s, santiaguera, cálida, cuentacuentos"

Clonación rápida con muestra corta (5-10 segundos + consentimiento verbal)

Mezcla de voces: "50% voz A + 30% voz B + 20% voz C" → nueva identidad

Control por tags: <risa>, <suspiro>, <pausa_larga>, <tono_bajo>, <velocidad_lenta>

Multi-speaker nativo en una sola inferencia (diálogos, audiolibros teatralizados)

3.3 Gateway Unificado

Una sola API (FastAPI + WebSocket) que enruta automáticamente:

Narración continua, IVR, streaming → F5-TTS Patriae

Voice design, cloning, blending, personajes, diálogos → IndexTTS

El usuario no elige motor; el sistema selecciona según la tarea

CAPACIDADES TRANSVERSALES (HORIZONTALES)

Estas capacidades están disponibles en TODAS las verticales y casos de uso:

4.1 Voice Design (Diseño por Prompt)

Crear voces nuevas desde cero usando lenguaje natural.

Ejemplos:

"Hombre 50s, voz grave, acento oriental cubano, amenazante, pausa larga"

"Joven santiaguera, informal, aspiración /s/, voseo, expresiva, rápida"

"Locutor neutro profesional, confianza, 'mi socio', 40s, claro"

El modelo entiende conceptos culturales, no solo descriptores acústicos.

4.2 Clonación Zero-Shot (Clonación Rápida)

Dado 5-10 segundos de audio de referencia + grabación de consentimiento verbal

("Autorizo el uso de mi voz para crear un modelo sintético"), genera una voz

utilizable inmediatamente. Sin entrenamiento adicional.

4.3 Blending (Mezcla de Identidades)

Interpolación ponderada de embeddings de voz:

voice_nueva = 0.6 * voz_terapeuta_base + 0.4 * voz_calma_profunda

voice_sucursal = 0.8 * voz_marca_banco + 0.2 * voz_gerente_regional

Permite crear variantes contextuales manteniendo identidad reconocible.

4.4 Control Prosódico y Emocional por Tags

Tags inline en el texto:

"¡Qué volá! <risa> Todo bien, <suspiro> ya veremos."

"<tono_bajo> <velocidad_lenta> Esto es importante, escúcheme bien.</tono_bajo>"

Control fino sin necesidad de SSML complejo.

4.5 Diccionario Fonético y Reglas Lingüísticas Cubanas

Integrado en el pipeline de preprocesamiento:

Aspiración / desbuzalización de /s/ final y previa a consonante

Voseo pronominal y verbal (vos decís, vos tenés)

Yeísmo / no yeísmo según región y registro

Neutralización de /r/ /l/ en posición final (comé / comél)

Vocabulario y modismos: asere, qué bola, jinetero, yuma, guagua, machine, ...

Patrones de entonación interrogativa, exclamativa, dubitativa cubanas

4.6 Multi-Speaker Nativo (Diálogos)

Una sola llamada genera conversaciones con múltiples voces, turn-taking natural,

backchannels, solapamientos controlados. Ideal para audiolibros teatralizados,

simulaciones, agentes conversacionales.

DATOS: ORIGEN, NATURALEZA Y ÉTICA

5.1 Dataset Base: "Voces Cubanas" (Patriae / SomosNLP Hackathon 2026)

~5 horas, 2,820 muestras, 24 kHz / 24-bit mono, estudio

Textos: 8 obras literarias cubanas (Martí, Padura, Villaverde, Loynaz, etc.)

Hablantes: Múltiples (H/M, varias provincias)

Licencia: CC-BY-NC-SA 4.0 (derivada de Emilia dataset)

Uso: Punto de partida del fine-tune F5-TTS Patriae

Acceso: Gated en Hugging Face (requiere aceptación de condiciones)

5.2 Dataset Conversacional Santiaguero (Propio, No Público)

Grabaciones propias, consentimiento informado firmado por cada hablante

Registros: charla familiar, compraventa callejera, consulta médica simulada,

narración de anécdotas, discusión de béisbol/domino, entrevista de trabajo

Anotaciones: diarización (quién habla cuándo), transcripción verificada,

metadata demográfica (edad, sexo, barrio, nivel educativo, ocupación)

NO se comparte en crudo (respeto a acuerdos con participantes y proveedores)

SÍ se usa para: entrenar nuestros modelos, generar outputs sintéticos,

crear benchmarks, derivar reglas fonéticas/léxicas

5.3 Datos Sintéticos Generados (Outputs del Modelo)

Audio generado por nuestros modelos a partir de prompts diseñados

Transcripciones automáticas verificadas (Whisper large-v3 + revisión humana)

Paquetes: 100h conversacional sintético, benchmarks ASR/TTS, diccionarios

Estos SÍ pueden compartirse/licenciarse (son outputs de modelo propio,

no datos originales de terceros)

5.4 Principios Éticos y Legales

Consentimiento explícito, informado, revocable, por escrito (firma digital)

No uso de datos sin permiso (ni scraping, ni datasets dudosos)

Derecho al olvido: eliminación de datos de hablante a petición

Watermarking imperceptible (SynthID) en todo audio generado

C2PA credentials para trazabilidad

No deepfakes sin consentimiento; no suplantación; no uso engañoso

Cumplimiento: GDPR, CCPA, Ley de Protección de Datos Cuba, HIPAA (salud)

VERTICALES DE APLICACIÓN (CASOS DE USO REALES)

Cada vertical usa la misma base técnica pero configurada para su contexto.

6.1 Agentes de Voz para Atención Telefónica (IVR / Call Center)

Problema: IVR genéricos → baja contención, frustración, costo humano alto.

Solución: Agentes con acento nativo, vocabulario local, prosodia conversacional.

Casos: Bancos, telcos, seguros, delivery, gobierno, salud.

Métricas objetivo: +30% contención, -40% tiempo medio gestión (AHT), +CSAT.

6.2 Accesibilidad Digital Real (WCAG 2.2 / Sección 508 / Ley Cuba)

Problema: Lectores de pantalla con voces "extranjeras" → baja usabilidad en mayores.

Solución: Widget "Escuchar" con voces cubanas naturales para web, PDF, documentos.

Casos: Portales gubernamentales, bancos, universidades, e-commerce, salud pública.

6.3 Salud Mental y Bienestar para la Diáspora

Problema: Apps de terapia/meditación con voces neutras → baja adherencia cultural.

Solución: Terapeuta/coach/guía con voz que dice "mi niño", "tranquilo", "asere",

entiende "estar en la lucha", "resolver", "tumbar la caña".

Casos: Apps meditación, terapia guiada, sleep stories, affirmations, apoyo crisis.

6.4 Educación y EdTech para Diáspora y Contextos Locales

Problema: Materiales en "español neutro" → desconexión identidad, menor retención.

Solución: Profe virtual con ejemplos culturales (caña, tabaco, mar, agro, historia),

personajes (abuelo, compañero, profe), progresión de voz según nivel.

Casos: Plataformas cursos, ministerios educación, ONGs, escuelas rurales, K-12.

6.5 Audiolibros y Contenido Narrativo Teatralizado

Problema: Estudios caros ($2-5K/libro), voces genéricas, producción lenta.

Solución: Pipeline automatizado PDF/EPUB → Audiolibro m4b en 24h con:

Narrador: F5-TTS Patriae (estabilidad long-form)

Personajes: IndexTTS (voice design/cloning/blending por personaje)

Teatralización automática: detección narrador vs diálogos, asignación voces

Casos: Autores indie (KDP, Wattpad), editoriales pequeñas, ONGs educación, bibliotecas.

6.6 Marca de Voz (Brand Voice) Exclusiva

Problema: Marcas usan voces genéricas o locutores puntuales → inconsistencia.

Solución: Voz diseñada/clonada/mezclada para la marca, propiedad exclusiva,

desplegada en TODOS los canales: IVR, app, web, radio, robot, WhatsApp, holograma.

Casos: Bancos, fintechs, delivery, retail, turismo, telecom, gobierno.

6.7 Datos Sintéticos y Benchmarks para Investigación e Industria

Problema: No existen datasets conversacionales cubanos reales ni benchmarks.

Solución: Paquetes derivados de nuestros modelos (no datos crudos originales):

Pack A: 100h audio sintético + transcripciones + diarización + metadata

Pack B: Benchmark ASR/TTS cubano (500 frases test + MOS humano + baselines)

Pack C: Diccionario fonético IPA + 10K entradas (nombres, jerga, lugares)

Destinatarios: Laboratorios TTS/ASR (ElevenLabs, Google, Meta, Coqui, MyShell,

universidades, papers, leaderboards).

INFRAESTRUCTURA Y DESPLIEGUE

7.1 Opciones de Despliegue

Cloud SaaS: API gestionada, escalado automático, facturación por uso

Kubernetes / Docker: Imágenes listas para EKS, GKE, AKS, OpenShift, on-prem

Edge / Embebido: Modelos cuantizados (INT4/INT8) para Raspberry Pi, Jetson, móvil

Air-gapped / On-premise completo: Sin conexión externa, datos nunca salen

7.2 Requisitos de Hardware (Inferencia)

F5-TTS Patriae: GPU 16GB VRAM (T4, A10G, 3090/4090) / CPU (ONNX, más lento)

IndexTTS: GPU 8-12GB VRAM / CPU (ONNX)

Ambos simultáneos: 24GB VRAM recomendado (A10G, A100, 4090)

Cuantización INT8/INT4 disponible para reducir VRAM ~50%

7.3 Observabilidad y Operación

Logging estructurado, métricas Prometheus/Grafana

Trazas distribuidas (OpenTelemetry)

A/B testing integrado (comparar voces, motores, parámetros)

Rate limiting, autenticación (API keys, JWT, OAuth2), auditoría

Respaldos automáticos de modelos, configuraciones, logs

HOJA DE RUTA TÉCNICA (ROADMAP)

FASE 0 - Fundamentación (Actual)

Fine-tune F5-TTS Patriae LoRA con dataset conversacional santiaguero

Fine-tune IndexTTS LoRA con mismo dataset + prompts de voice design

Pipeline audiolibro automatizado (parser + segmentador LLM + orquestador TTS)

API unificada funcional (FastAPI + WebSocket) en Colab/Kaggle/HF Spaces

Benchmarks internos: MOS cubano, WER ASR, latencia, drift long-form

FASE 1 - Validación Comunitaria (Mes 1-2)

Beta gratuita: 10 autores cubanos → audiolibros gratuitos a cambio de feedback

Piloto IVR: 1 call center real → A/B test contención vs IVR actual

Publicación benchmarks: Cuban TTS/ASR Benchmark v1 (abierto)

Documentación técnica completa, ejemplos, SDKs (Python, JS, Go)

Landing: vozlatam.dev con playground gratuito (límites generosos)

FASE 2 - Expansión Variedades Cubanas (Mes 3-4)

Reclutamiento speakers: Habanero, Oriental, Guajiro, Neutro profesional

Fine-tunes por variedad (LoRA, 2-4h GPU c/u)

Catálogo: 20+ voces pre-entrenadas etiquetadas por región, registro, edad, sexo

Voice design prompts curados por variedad ("cómo suena un habanero formal")

FASE 3 - Expansión Latinoamérica (Mes 5-12)

Pipeline replicable por país:

Recluta 3-5 speakers nativos (remoto, guiado, 2-3h c/u)

Fine-tune LoRA variedad (4-8h GPU)

Deploy en API + catálogo + voice design prompts

Verticales locales: call centers, gov, edtech, salud, medios

Orden prioritario: México, Colombia, Venezuela, Argentina, Chile, Perú,

República Dominicana, Puerto Rico, Cono Sur, Centroamérica, Caribe.

FASE 4 - Plataforma Madura (Año 2+)

Marketplace de voces comunitarias (creadas por usuarios, curadas)

Entrenamiento federado opcional (mejora modelos sin compartir datos)

Integración nativa: Asterisk, FreeSWITCH, Twilio, Genesys, Dialogflow, Rasa

Herramientas no-código: Voice Designer visual, Audiolibro Maker web, IVR Builder

Modelo base propio entrenado desde cero (si recursos lo permiten)

MODELO DE SOSTENIBILIDAD (SIN VENTA DIRECTA INICIAL)

La fase inicial es GRATUITA y ABIERTA. La sostenibilidad futura se basa en:

9.1 Servicios Especializados (Bajo Demanda)

Despliegue on-premise / configuración enterprise / SLA garantizados

Entrenamiento de voces exclusivas para organizaciones (Brand Voice)

Auditoría de calidad cultural de sistemas TTS existentes

Consultoría lingüística: diccionarios, reglas, adaptación de contenido

9.2 Paquetes de Datos Sintéticos (Outputs, No Datos Crudos)

Licencias de paquetes A/B/C (ver 6.7) a laboratorios e industria

Ingreso pasivo, margen ~100%, sin comprometer datos originales

9.3 Planes Cloud "Fair Use"

Tier gratuito generoso (ej. 500k chars/mes, 10 voces, voice design básico)

Tier sostenibilidad: cubre costes infra + margen razonable

Sin vendor lock-in: exportar modelos, datos, configuraciones siempre posible

9.4 Subvenciones y Fondos Públicos

Fondos I+D+i (CDTI, FONDET, Horizon Europe, NSF, IDB, UNESCO)

Convocatorias: preservación lingüística, accesibilidad, salud digital,

educación inclusiva, soberanía tecnológica, IA ética

9.5 Patrocinios y Alianzas

Empresas que se benefician: call centers, telcos, bancos, editoriales,

plataformas edtech, healthtech, medios

Modelo: "Patrocina una variedad" → branding en voz + acceso prioritario

GOBERNANZA Y COMUNIDAD

10.1 Licencia de Código

Código base (API, pipeline, tooling): Apache 2.0 / MIT

Modelos fine-tuned: Pesos liberados bajo licencia permisiva (Apache 2.0 / CC-BY 4.0)

salvo restricciones heredadas (Patriae base: CC-BY-NC-SA para pesos base)

Datos sintéticos generados: CC-BY 4.0 / CC0 (maximizar utilidad pública)

10.2 Modelo de Gobernanza

Núcleo técnico: Mantenedores elegidos por mérito (commits, reviews, issues)

Consejo asesor: Lingüistas, sociólogos, éticos, representantes comunitarios,

hablantes nativos, organizaciones de derechos digitales

Decisiones técnicas: RFC público, consenso, transparencia

Decisiones éticas: Veto del consejo asesor en usos sensibles

10.3 Comunidad de Hablantes

Programa "Voz Propia": hablantes aportan grabaciones → reciben:

Acceso vitalicio gratuito a tier premium

Participación en gobernanza de su variedad

Regalías si su voz se usa en paquetes de datos sintéticos licenciados

Control total: revocación, modificación, eliminación en cualquier momento

10.4 Transparencia y Auditoría

Model cards completas para cada checkpoint (arquitectura, datos, métricas, límites)

Evaluaciones independientes periódicas (sesgo, calidad, seguridad)

Registro público de incidentes y resoluciones

Auditoría de watermarking y C2PA verificable por terceros

RIESGOS Y MITIGACIONES

| Riesgo | Probabilidad | Impacto | Mitigación |
| --- | --- | --- | --- |
| Restricciones legales sobre dataset Patriae (CC-BY-NC-SA) | Media | Alto | Usar solo como base; fine-tune propio con datos propios permisivos; separar pesos base (NC) de pesos LoRA propios (permisivos); no distribuir modelo fusionado comercialmente |
| Uso malicioso (deepfakes, suplantación, estafas) | Alta | Muy Alto | Watermarking obligatorio (SynthID); C2PA; verificación consentimiento en clonación; rate limiting; auditoría uso; términos de uso estrictos; reporte abusos |
| Sesgos en modelos (género, edad, región, clase) | Alta | Alto | Evaluación continua por subgrupos; datos balanceados; comité ético; feedback comunidad; re-entrenamiento iterativo |
| Dependencia de proveedores cloud (GPU, API LLM segmentador) | Media | Medio | Soporte multi-cloud; cuantización CPU/edge; LLM segmentador local opcional (Llama 3, Qwen) |
| Competencia de big tech (Google, Meta, ElevenLabs lanzan variedades) | Alta | Medio | Moat: datos conversacionales reales + conocimiento cultural integrado + comunidad + on-premise + precio + ética; moverse rápido a variedades no cubiertas |
| Fatiga de mantenibilidad (muchas variedades, modelos) | Media | Medio | Automatización total pipeline (data → fine-tune → eval → deploy); plantillas; CI/CD; documentación viva; comunidad contribuye |
| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

| -------- | -------------- | --------- | ------------ |
| --- | --- | --- | --- |
| Restricciones legales sobre dataset Patriae (CC-BY-NC-SA) | Media | Alto | Usar solo como base; fine-tune propio con datos propios permisivos; separar pesos base (NC) de pesos LoRA propios (permisivos); no distribuir modelo fusionado comercialmente |
| Uso malicioso (deepfakes, suplantación, estafas) | Alta | Muy Alto | Watermarking obligatorio (SynthID); C2PA; verificación consentimiento en clonación; rate limiting; auditoría uso; términos de uso estrictos; reporte abusos |
| Sesgos en modelos (género, edad, región, clase) | Alta | Alto | Evaluación continua por subgrupos; datos balanceados; comité ético; feedback comunidad; re-entrenamiento iterativo |
| Dependencia de proveedores cloud (GPU, API LLM segmentador) | Media | Medio | Soporte multi-cloud; cuantización CPU/edge; LLM segmentador local opcional (Llama 3, Qwen) |
| Competencia de big tech (Google, Meta, ElevenLabs lanzan variedades) | Alta | Medio | Moat: datos conversacionales reales + conocimiento cultural integrado + comunidad + on-premise + precio + ética; moverse rápido a variedades no cubiertas |
| Fatiga de mantenibilidad (muchas variedades, modelos) | Media | Medio | Automatización total pipeline (data → fine-tune → eval → deploy); plantillas; CI/CD; documentación viva; comunidad contribuye |
| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

| Restricciones legales sobre dataset Patriae (CC-BY-NC-SA) | Media | Alto | Usar solo como base; fine-tune propio con datos propios permisivos; separar pesos base (NC) de pesos LoRA propios (permisivos); no distribuir modelo fusionado comercialmente |
| --- | --- | --- | --- |
| Uso malicioso (deepfakes, suplantación, estafas) | Alta | Muy Alto | Watermarking obligatorio (SynthID); C2PA; verificación consentimiento en clonación; rate limiting; auditoría uso; términos de uso estrictos; reporte abusos |
| Sesgos en modelos (género, edad, región, clase) | Alta | Alto | Evaluación continua por subgrupos; datos balanceados; comité ético; feedback comunidad; re-entrenamiento iterativo |
| Dependencia de proveedores cloud (GPU, API LLM segmentador) | Media | Medio | Soporte multi-cloud; cuantización CPU/edge; LLM segmentador local opcional (Llama 3, Qwen) |
| Competencia de big tech (Google, Meta, ElevenLabs lanzan variedades) | Alta | Medio | Moat: datos conversacionales reales + conocimiento cultural integrado + comunidad + on-premise + precio + ética; moverse rápido a variedades no cubiertas |
| Fatiga de mantenibilidad (muchas variedades, modelos) | Media | Medio | Automatización total pipeline (data → fine-tune → eval → deploy); plantillas; CI/CD; documentación viva; comunidad contribuye |
| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

| Uso malicioso (deepfakes, suplantación, estafas) | Alta | Muy Alto | Watermarking obligatorio (SynthID); C2PA; verificación consentimiento en clonación; rate limiting; auditoría uso; términos de uso estrictos; reporte abusos |
| --- | --- | --- | --- |
| Sesgos en modelos (género, edad, región, clase) | Alta | Alto | Evaluación continua por subgrupos; datos balanceados; comité ético; feedback comunidad; re-entrenamiento iterativo |
| Dependencia de proveedores cloud (GPU, API LLM segmentador) | Media | Medio | Soporte multi-cloud; cuantización CPU/edge; LLM segmentador local opcional (Llama 3, Qwen) |
| Competencia de big tech (Google, Meta, ElevenLabs lanzan variedades) | Alta | Medio | Moat: datos conversacionales reales + conocimiento cultural integrado + comunidad + on-premise + precio + ética; moverse rápido a variedades no cubiertas |
| Fatiga de mantenibilidad (muchas variedades, modelos) | Media | Medio | Automatización total pipeline (data → fine-tune → eval → deploy); plantillas; CI/CD; documentación viva; comunidad contribuye |
| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

| Sesgos en modelos (género, edad, región, clase) | Alta | Alto | Evaluación continua por subgrupos; datos balanceados; comité ético; feedback comunidad; re-entrenamiento iterativo |
| --- | --- | --- | --- |
| Dependencia de proveedores cloud (GPU, API LLM segmentador) | Media | Medio | Soporte multi-cloud; cuantización CPU/edge; LLM segmentador local opcional (Llama 3, Qwen) |
| Competencia de big tech (Google, Meta, ElevenLabs lanzan variedades) | Alta | Medio | Moat: datos conversacionales reales + conocimiento cultural integrado + comunidad + on-premise + precio + ética; moverse rápido a variedades no cubiertas |
| Fatiga de mantenibilidad (muchas variedades, modelos) | Media | Medio | Automatización total pipeline (data → fine-tune → eval → deploy); plantillas; CI/CD; documentación viva; comunidad contribuye |
| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

| Dependencia de proveedores cloud (GPU, API LLM segmentador) | Media | Medio | Soporte multi-cloud; cuantización CPU/edge; LLM segmentador local opcional (Llama 3, Qwen) |
| --- | --- | --- | --- |
| Competencia de big tech (Google, Meta, ElevenLabs lanzan variedades) | Alta | Medio | Moat: datos conversacionales reales + conocimiento cultural integrado + comunidad + on-premise + precio + ética; moverse rápido a variedades no cubiertas |
| Fatiga de mantenibilidad (muchas variedades, modelos) | Media | Medio | Automatización total pipeline (data → fine-tune → eval → deploy); plantillas; CI/CD; documentación viva; comunidad contribuye |
| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

| Competencia de big tech (Google, Meta, ElevenLabs lanzan variedades) | Alta | Medio | Moat: datos conversacionales reales + conocimiento cultural integrado + comunidad + on-premise + precio + ética; moverse rápido a variedades no cubiertas |
| --- | --- | --- | --- |
| Fatiga de mantenibilidad (muchas variedades, modelos) | Media | Medio | Automatización total pipeline (data → fine-tune → eval → deploy); plantillas; CI/CD; documentación viva; comunidad contribuye |
| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

| Fatiga de mantenibilidad (muchas variedades, modelos) | Media | Medio | Automatización total pipeline (data → fine-tune → eval → deploy); plantillas; CI/CD; documentación viva; comunidad contribuye |
| --- | --- | --- | --- |
| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

| Falta de adopción (desarrolladores prefieren APIs grandes) | Media | Alto | DX excelente: SDKs, docs, playground, ejemplos, soporte activo; casos de uso verticales "listos para usar"; precio 10x menor; funcionalidades únicas (voice design cultural, blending) |

PRÓXIMOS PASOS INMEDIATOS (SEMANA 1)

Técnico (3 días)

[ ] Fine-tune F5-TTS Patriae LoRA en Colab/Kaggle (dataset conversacional)

[ ] Fine-tune IndexTTS LoRA en Colab/Kaggle (mismo dataset + prompts design)

[ ] Parser PDF/DOCX/EPUB + Segmentador LLM (Gemini Flash free tier)

[ ] Orquestador TTS (F5-TTS narrador + IndexTTS personajes)

[ ] Mastering audio (-16 LUFS, m4b con capítulos, crossfade)

[ ] API FastAPI unificada + WebSocket streaming + Auth básica

Validación (2 días)

[ ] Identificar 20 autores cubanos indie (KDP, Instagram, LinkedIn, Wattpad)

[ ] Enviar propuesta beta gratuita (DM/email personalizado)

[ ] Identificar 1 call center / BPO en Cuba/Miami para piloto IVR

[ ] Preparar demo A/B: IVR actual vs voz cubana (grabación real)

[ ] Publicar benchmark v1 en Hugging Face / GitHub

Documentación y Comunidad (2 días)

[ ] Landing vozlatam.dev (Carrd/Notion + playground gratuito)

[ ] README completo: instalación, uso, arquitectura, ejemplos

[ ] Model cards F5-TTS Patriae LoRA + IndexTTS LoRA

[ ] Guía de contribución: cómo aportar grabaciones, prompts, evaluaciones

[ ] Anunciar en: SomosNLP Discord, Hugging Face, Twitter/X, LinkedIn,

grupos FB/WhatsApp escritores cubanos, devs Latam

Legal y Ética (Continuo)

[ ] Revisar contratos consentimiento hablantes (actualizar si necesario)

[ ] Definir licencias finales pesos LoRA propios (Apache 2.0 recomendado)

[ ] Implementar watermarking SynthID + C2PA en pipeline generación

[ ] Documentar proceso ético: consentimiento, revocación, privacidad

MÉTRICAS DE ÉXITO (KPIs FASE 0-1)

Técnicas:

MOS cubano ≥ 4.0 / 5.0 (evaluadores nativos, ciego vs ElevenLabs/Google)

WER ASR cubano (Whisper large-v3) ≤ 8% en test conversacional

Latencia streaming ≤ 200ms (primer byte audio) en T4

Drift long-form (30 min) ≤ 5% degradación calidad subjetiva

Voice design success rate ≥ 80% (prompt → voz reconocible como cubana)

Comunitarias:

≥ 10 autores beta completados + testimonios públicos

≥ 1 piloto IVR con métricas compartidas (LoI firmado)

≥ 500 usuarios registrados en playground gratuito mes 1

≥ 20 issues/PRs comunitarios en GitHub mes 1

≥ 3 variedades cubanas con fine-tune funcional mes 2

Impacto:

≥ 5 organizaciones usando en producción real mes 3

≥ 1 paquete datos sintéticos licenciado mes 3

Cobertura media: blog técnico, podcast Latam, newsletter IA, universidad

CONTACTO Y RECURSOS

Repositorio principal:     github.com/tu-usuario/vozlatam

API / Playground:          vozlatam.dev

Documentación:             docs.vozlatam.dev

Benchmark público:         huggingface.co/datasets/tu-usuario/cuban-tts-benchmark

Comunidad / Soporte:       discord.gg/vozlatam (por crear)

Email contacto:            hola@vozlatam.dev

Model cards:               huggingface.co/tu-usuario/f5tts-patriae-cuban-lora

huggingface.co/tu-usuario/indextts-cuban-lora

ANEXOS TÉCNICOS (REFERENCIA RÁPIDA)

A1. Configuración LoRA Recomendada (F5-TTS)

lora_rank: 32

lora_alpha: 64

lora_dropout: 0.1

target_modules: ["q_proj", "k_proj", "v_proj", "o_proj", "ff_net.0", "ff_net.2"]

batch_size: 2 (T4 16GB) + grad_accum: 4

learning_rate: 5e-5

max_steps: 5000

precision: fp16

A2. Configuración LoRA Recomendada (IndexTTS)

lora_rank: 32

lora_alpha: 64

target_modules: ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]

batch_size: 4

learning_rate: 1e-4

max_steps: 3000

precision: bf16

A3. Prompts Voice Design Curados (Ejemplos)

Santiaguero informal

"Joven santiaguero, 25 años, informal, aspiración fuerte /s/, voseo,

expresivo, ritmo caribeño rápido, 'asere', 'qué volá', nasal ligero"

Habanero profesional

"Hombre 40s, La Habana, profesional, neutro culto, 'mi socio', 'buenos días',

claro, pausado, confianza, voz de radio/institucional"

Abuela cuentacuentos oriental

"Mujer 70s, Holguín/Guantánamo, cálida, lenta, 'mi niño', 'ven acá',

ritmo pausado, entonación envolvente, suspiros naturales, sabiduría"

Taxista viejo Habana

"Hombre 60s, La Habana vieja, rasgado, jerga taxista, 'sube mi socio',

'la guagua no espera', rápido, directo, humor seco, confianza callejera"

Profe de matemáticas diaspóra

"Mujer 35s, cubana en Miami, paciente, 'mira cómo se multiplica',

ejemplos caña/tabaco/café, 'dale que tú puedes', entusiasta, clara"

A4. Endpoints API Principales

POST /v1/synthesize           # TTS producción (F5-TTS)

POST /v1/voices/design        # Voice Design desde prompt (IndexTTS)

POST /v1/voices/clone         # Clonación zero-shot + consentimiento (IndexTTS)

POST /v1/voices/blend         # Mezcla ponderada de voces (IndexTTS)

POST /v1/conversation         # Diálogo multi-speaker teatralizado (IndexTTS)

POST /v1/ssml                 # SSML completo + tags culturales

POST /v1/prosody/transfer     # Transferir prosodia de audio ref a texto nuevo

GET  /v1/voices               # Catálogo voces (filtros: región, edad, sexo, tags)

GET  /v1/voices/{id}/sample   # Muestra de voz pre-generada

A5. Formato Dataset Sintético (Pack A)

Estructura HuggingFace Dataset:

{

"audio": {"path": "...", "array": [...], "sampling_rate": 24000},

"text": "Transcripción verificada",

"speaker_id": "sint_cu_001",

"region": "santiago",

"register": "informal",

"gender": "M",

"age_group": "25-35",

"topic": "compraventa_callejera",

"duration_sec": 6.4,

"metadata": {"prompt_design": "...", "engine": "indextts", "tags": ["...']}

}

================================================================================

FIN DEL DOCUMENTO

================================================================================

Este documento es vivo. Se actualizará conforme avance el proyecto.

Todas las decisiones técnicas y éticas se discuten abiertamente en:

github.com/tu-usuario/vozlatam/discussions

discord.gg/vozlatam
