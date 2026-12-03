# VIBE CODING Y PROMPT ENGINEERING — GUÍA PROFUNDA (2026)

> Compañero de `ingenieria-web-master.md`. Cubre: vibe coding (técnicas, herramientas, riesgos), prompt engineering (taxonomía completa de técnicas), y context engineering / flujos agénticos.

**Estado de compilación:** [x] Vibe coding · [x] Prompt engineering · [x] Context engineering y agentes

---

## PARTE I — VIBE CODING

### I.1 Origen y evolución

**Karpathy, 2 feb 2025** (definición original): "un nuevo tipo de coding donde te entregas por completo a las vibes, abrazas los exponentials y olvidas que el código existe… hago 'Accept All' siempre, ya no leo los diffs, pego los errores sin comentario y normalmente se arregla… El código crece más allá de mi comprensión… No es malo para proyectos desechables de fin de semana."

**Evolución**: el significado se diluyó hasta usarse para cualquier asistencia de IA. La distinción clave (Simon Willison, Addy Osmani):
- **Vibe coding puro**: construir sin revisar el código, aceptar ciegamente → válido para prototipos, MVPs, aprendizaje, proyectos desechables.
- **AI-assisted engineering**: el humano revisa, entiende, testea y mantiene cada línea → la ingeniería de siempre con IA como multiplicador. Karpathy mismo se distanció en oct 2025 proponiendo "**vibe engineering**" para el uso responsable por ingenieros experimentados.

### I.2 Herramientas 2026

| Grupo | Herramientas | Fortaleza | Cuándo |
| --- | --- | --- | --- |
| IDEs con IA | **Cursor** (Composer/Agent), Windsurf (Cascade), Copilot (agent mode: issue→plan→PR) | Leen el codebase completo; mejores para depurar código vibe-coded | Developers que viven en el editor |
| Builders no-code | **Lovable**, Bolt.new, v0, Replit Agent | Generan frontend+backend+auth; integran Supabase/Stripe/GitHub | MVPs, indie hackers, herramientas internas |
| CLI agénticos | **Claude Code** (razonamiento, plan mode, subagents, hooks), **Codex CLI** (open source, Rust, sandbox), Gemini CLI/Antigravity, Aider | Multi-archivo headless, automatización completa | Codebases reales, worktrees paralelos, CI |

### I.3 Técnicas que funcionan (workflow comprobado)

1. **Spec antes de codear**: escribir un "Vibe Brief"/PRD (qué problema, qué usuarios, flujos críticos, criterios de aceptación). El spec dice **qué y por qué**, no **cómo**.
2. **Generar la spec con IA y revisarla tú** (Spec Kit, Kiro) antes de implementar.
3. **Pasos pequeños y verificables**: una feature a la vez, ejecutar después de cada cambio, no acumular.
4. **Checklists del agente**: pedirle que verifique tests, secrets, estilo antes de aceptar.
5. **Tests como filtro automático**: escribirlos antes o inmediatamente después del código generado; nada se comitea sin green.
6. **Commits atómicos** cada 30-60 min como puntos de rollback.
7. **Screenshots para UI**: los LLMs fallan en diseño visual; comparar con el diseño esperado.
8. **Feedback del runtime**: pegar logs/errores **completos** al agente, sin comentario.
9. **Plan mode vs execution mode**: separar definir arquitectura/rutas de datos de implementar.
10. **Git worktrees** para parallelizar features aisladas sin conflictos.
11. **Rollback frecuente** al último punto conocido bueno.

### I.4 Riesgos documentados (casos reales 2025)

- **CVE-2025-48757 (Lovable)**: apps generadas sin Row Level Security bien configurado — un investigador halló 303 endpoints en 170 proyectos (~10.3% de 1,645 analizados) con acceso no autorizado a datos de usuarios, API keys y la posibilidad de insertar registros fraudulentos (marcar pagos como "paid" sin pasar por Stripe).
- **"State of Security of Vibe Coded Apps 2025"**: 34,232 vulnerabilidades en 14.6K assets; **60% de apps vibe-coded vulnerables**; 400+ secrets expuestos (6 tokens GitHub, 7 claves OpenAI, 175 instancias de PII); causa raíz: **permisos mal configurados**, más que injection.
- **Wiz Research (sep 2025)**: ~20% de apps vibe-coded con API keys hardcodeadas en el JS del cliente (`sk-proj-…` visible). Solución: proxyar por backend (Edge Functions), nunca llamar APIs de pago desde el cliente.
- **Semafor**: en 47 minutos un ingeniero extrajo deudas personales, direcciones y API keys de múltiples apps de Lovable Launched.
- **Slopsquatting**: los LLMs **inventan paquetes** que no existen; atacantes registran esos nombres con código malicioso. Verificar que cada dependencia existe antes de instalar.

**Deuda técnica**: código que "crece más allá de la comprensión" → duplicación, refactoring que nadie hace, PRs con 1.7x más issues que los humanos (ver métricas en Parte III).

### I.5 Estado del arte 2026

- **Spec-driven development (SDD)**: **GitHub Spec Kit** (`/speckit-constitution`, `/specify`, `/plan`, `/tasks`, `/implement`), **Kiro de AWS** (specs en `.kiro/specs/` con notación EARS: requirements.md, design.md, tasks.md + hooks de checks automáticos), OpenSpec.
- **AGENTS.md** como estándar (OpenAI/Google/Cursor, 60K+ repos, Linux Foundation): ver Parte III.
- **Adopción (Stack Overflow 2025)**: 84% usa o planea usar IA; 51% a diario; **solo ~12-15% hace vibe coding real** (72% lo rechaza); frustración #1: "soluciones casi correctas pero no del todo" (66%).
- **Y Combinator W25**: ~25% de las startups del batch tienen codebases **95% generadas por IA**.
- **Rol del developer**: de autor de código a revisor/arquitecto de sistemas.

### I.6 Workflow recomendado para un proyecto serio

**Fase 1 — Idea (humano)**: PRD + criterios de aceptación (3-5 checks por feature) + identificar áreas críticas (auth, pagos, secrets, compliance).
**Fase 2 — Planificación (IA + humano)**: generar spec técnica con IA → **revisarla tú** (¿cubre todos los casos? ¿seguridad?) → ejecutar en plan mode y aprobar las tasks antes de implementar.
**Fase 3 — Implementación iterativa**: pasos pequeños, worktrees, tests automáticos, feedback del runtime (nunca aceptar "funciona" sin evidencia).
**Fase 4 — Revisión manual OBLIGATORIA**:

| Área | Qué verificar siempre |
| --- | --- |
| Auth/autorización | RLS policies, roles, tokens, flujos de login |
| Pagos | Integración real con el proveedor, webhooks validados, nunca confiar en validación solo-frontend |
| Secrets | Nunca hardcodeados; env vars + secret management; llamadas a APIs de pago proxyadas por backend |
| Migraciones | Versionadas, probadas en staging, con rollback probado |
| Dependencias | Verificar que existen (anti-slopsquatting), `npm audit`, dependencias transitivas |

**Fase 5 — Deploy y monitoreo**: entorno preview → vigilar logs las primeras horas → rollback listo.

---

## PARTE II — PROMPT ENGINEERING

### II.1 Fundamentos

**Anatomía de un prompt**: rol (quién es el modelo) → instrucción (la tarea) → contexto (datos, restricciones, repo) → ejemplos → **formato de salida** → tono.

**Jerarquía de instrucciones**: `system > developer > user` — las instrucciones de system definen comportamiento de alto nivel; las de developer tienen prioridad sobre el usuario.

**In-context learning**: los modelos aprenden patrones del propio contexto de la sesión, sin fine-tuning. La efectividad depende de la relevancia, diversidad y calidad de los ejemplos.

**Parámetros cuándo importan**: temperature 0-0.3 para hechos/extracción/QA, 0.7+ para creatividad (ajustar **uno** de temperature o top-p, no ambos); penalties para reducir repetición.

### II.2 Técnicas core (taxonomía completa)

| Técnica | Qué es | Cuándo usar / evitar |
| --- | --- | --- |
| **Zero-shot** | Tarea sin ejemplos | Tareas comunes que el modelo ya domina |
| **Few-shot** | 3-5 ejemplos diversos, ordenados de simple a complejo, el más representativo primero | Estilo/formato específico; ejemplos al azar no ayudan |
| **Chain-of-Thought** | "Piénsalo paso a paso" / razonamiento intermedio | Razonamiento lógico, matemáticas. **NO** en tareas memorísticas (puede inventar pasos erróneos) |
| **Step-back** | "¿Qué principio general subyace?" antes de responder | Acceder a conocimiento estructurado vs patrones superficiales |
| **Self-consistency** | N cadenas de razonamiento + votación mayoritaria | Precisión crítica donde el costo extra cabe |
| **ReAct** | think → act (herramienta) → observe → repetir | Preguntas que requieren datos actuales, cálculos, búsquedas |
| **Tree-of-Thoughts** | Ramificar pensamientos, evaluar, backtrack | Planificación deliberada (puzzles, diseño arquitectónico); overhead alto |
| **Least-to-most** | Descomponer por dependencias y resolver secuencialmente | Evitar el "todo en un paso"; validación intermedia |
| **Plan-and-Solve** | Fase 1: plan de alto nivel; fase 2: ejecutar paso a paso | Reduce pasos omitidos (CoT entrelaza plan y ejecución; esto los separa) |
| **Reflexion** | Generar → auto-critique → corregir | Calidad de código; se diferencia de self-consistency en que evalúa su propia generación |
| **LLM-as-judge** | Un modelo evalúa otro contra una rubric | Evals; usar juez distinto del generador y descomponer la rubric |
| **Prompt chaining** | Salida de un prompt = entrada del siguiente (lineal) | Workflows multi-paso; errores más fáciles de aislar (ToT es ramificado, esto es secuencial) |
| **Meta-prompting** | Pedirle al modelo que mejore tu prompt | Bootstrapping rápido; ojo con sobre-optimización |
| **Positivo vs negativo** | "Haz A" mejor que "No hagas X" | Las instrucciones positivas son ~30% más efectivas: "usa prosa continua" en vez de "no uses viñetas" |

### II.3 Prompts para código específicamente

- **Feature**: dar estructura del repo + convenciones + pedir **diff** ("genera el diff que implementaría esta feature, no el archivo completo") + few-shot con 2-3 archivos existentes como muestra de estilo.
- **Debugging**: estructura fija — contexto (lenguaje/framework/versión) · **stack trace completo sin truncar** · pasos de reproducción · comportamiento esperado vs actual.
- **Refactor**: tests primero, constraints explícitos ("mantén la firma de X", "no uses librería Y", "cobertura mínima Z%") y plan antes de implementar.
- **Plan antes de código**: "primero genera el plan de implementación; luego implementa cada paso" — reduce retrabajos.
- **Validar entendimiento**: "antes de dar la solución, explica qué entendiste del problema" — detecta requisitos mal capturados antes de que genere 500 líneas equivocadas.

### II.4 Formato y estructura

- **Delimitadores**: XML tags (`<context>`, `<instructions>`, `<examples>`) o headers markdown — reducen ambigüedad marcando boundaries.
- **Structured output**: JSON mode (garantiza JSON válido, no la estructura) < function calling (schema explícito) < JSON Schema (estructura exacta, validación). Elegir según cuánta validación necesites.
- **Orden y posición (primacy/recency)**: las instrucciones al inicio y al final pesan más. Orden recomendado: ① rol + contexto general → ② ejemplos y restricciones detalladas → ③ formato de salida y requisitos finales.

### II.5 Diferencias reales por modelo (2025-2026)

| Aspecto | Claude (Anthropic) | GPT (OpenAI) | Gemini (Google) |
| --- | --- | --- | --- |
| Estructura | **XML tags fuertemente recomendados** | Aceptados, no estándar | Soportados |
| System prompt | Largos, con ejemplos dentro | developer messages primero | Instrucciones generales primero |
| Temperature | Ajustable por tarea | Estándar | Default 1.0, no tocar en reasoning |
| Output | XML + structured outputs | Function calling + JSON Schema | JSON Schema + task decomposition |
| Razonamiento | Parámetro de effort / adaptive thinking | Guía high-level, confiar en el modelo para detalles | Thinking guide: general → específico |

### II.6 Evaluación e iteración

1. **Eval set**: 20-50 casos representativos con respuestas esperadas validadas por humanos.
2. **A/B de prompts** sobre el mismo eval set; iterar hacia el ganador con diferencia estadísticamente significativa.
3. **LLM-as-judge** con rubric explícita (precisión, completitud, formato), juez distinto del generador, promedio de múltiples jueces.
4. **Versionado de prompts** (Git): fecha, cambios, métricas; rollback si una versión degrada.
5. **Overfitting a ejemplos**: síntoma = perfecto en eval, mal en producción. Prevención: eval diverso, rotar ejemplos, probar con datos no vistos.

### II.7 Errores comunes y mitos

- **Cortesía ("por favor", "gracias")**: efecto neutro o mínimo — no daña, no es necesario.
- **Amenazar/frustrar al modelo**: efecto negativo medible; lenguaje profesional rinde mejor.
- **El "prompt mágico" no existe**: el rendimiento viene del diseño iterativo + evals, no de un prompt único.
- **Sobre-instruir**: demasiadas reglas se contradicen y confunden; menos es más, confiar en la capacidad residual del modelo.
- **Prompts muertos en producción**: los updates del modelo degradan prompts sin versionado ni monitoreo silenciosamente — automatizar evals y vigilar métricas.

---

## PARTE III — CONTEXT ENGINEERING Y FLUJOS AGÉNTICOS

### III.1 Context engineering: definición y por qué superó al prompt engineering

- **Tobi Lütke (Shopify, jun 2025)**: "el arte de proporcionar todo el contexto para que la tarea sea plausible de resolver por el LLM" — lo considera una *skill core*.
- **Karpathy**: "el delicado arte y ciencia de llenar la ventana de contexto con la información justa para el siguiente paso".
- Prompt engineering = encontrar las palabras correctas. Context engineering = gestionar **todo el conjunto de tokens** que entran al muestreo (iterativo, con curación continua).

**Las 4 fuentes de contexto**: ① instrucciones (system prompts) · ② conocimiento (docs, código, datos externos) · ③ herramientas (APIs/MCP) · ④ memoria (historial, decisiones previas).

**Context rot**: los estudios needle-in-a-haystack muestran que a más tokens en contexto, **menor precisión de recuerdo** — los transformers tienen relaciones pairwise n² y cada token consume "budget de atención". Consecuencia práctica: el contexto es un **recurso finito con rendimientos marginales decrecientes**; las sesiones largas pierden foco. Técnicas: **compression/summarization** y **compaction** (el mínimo conjunto de tokens de alta señal que maximiza el resultado deseado).

### III.2 Archivos de instrucciones de proyecto

| Archivo | Estado |
| --- | --- |
| **AGENTS.md** | Estándar emergente (OpenAI Codex, Jules/Google, Cursor, Amp, Factory; 60K+ repos; Linux Foundation) — "un README para agentes" |
| CLAUDE.md | Instrucciones para Claude Code (mismo espíritu) |
| .cursorrules / .windsurfrules | **Legacy, en desuso** |

**Qué contienen los buenos**: comandos exactos de build/test (con flags, no nombres vagos), convenciones del repo, qué no tocar y por qué. Ejemplo real:
```markdown
## Testing instructions
- Find CI plan in .github/workflows
- Run `pnpm turbo run test --filter <project_name>`
## PR instructions
- Title format: [<project_name>] <Title>
- Always run `pnpm lint` and `pnpm test` before committing
```
**Anti-patterns**: instrucciones genéricas aplicables a cualquier repo, reglas contradictorias, demasiadas reglas que llenan contexto sin valor, archivos desactualizados. Tratarlo como documentación viva.

### III.3 Flujos agénticos de código

- **Plan mode primero**: explorar codebase → planear → **aprobación humana** → ejecutar. "Lo peor que puedes hacer es empezar a editar sin plan."
- **Descomposición**: dividir en subtasks con contexto distinto y output claro (ej. revisar seguridad, cobertura, estilo, arquitectura por separado).
- **Subagentes**: preservan el contexto del orquestador (la exploración no contamina la conversación principal); cada uno con ventana propia, prompt de sistema propio y herramientas limitadas.
- **Hooks**: verificación automática post-herramienta (lint al guardar, tests al editar).
- **Verification loop**: agente ejecuta → tests fallan → corrige → repite hasta green.
- **Git**: commits atómicos descriptivos, **worktrees para sesiones paralelas** (cada agente edita su copia), PRs pequeños y focados.
- **Mantener en riel**: task lists con checkboxes; "retry with constraints" cuando se desvía.

### III.4 Multi-agente: patrones y cuándo vale la pena

| Patrón | Cuándo usar |
| --- | --- |
| **Orchestrator-worker** | Tareas descomponibles en subtasks acotadas; el lead planifica, delega, sintetiza |
| **Agent teams** (task list compartida) | Subtasks independientes que se benefician de contexto sostenido |
| **Generator-verifier** | Output crítico con criterios evaluables |
| **Shared-state** | Trabajo colaborativo donde los agentes construyen sobre hallazgos previos |

Vale la pena solo cuando **la exploración paralela agrega valor real**. Costos: overhead de coordinación, muchos más tokens, y **conflictos de merge** cuando dos agentes editan lo mismo.

### III.5 MCP (Model Context Protocol)

Estándar abierto (Linux Foundation desde 2025) para conectar modelos con herramientas: expone tools/resources/prompts; transportes stdio y HTTP streamable; SDKs TS/Python/C#/Go. **MCP v2**: requests stateless (retira sesiones). Servidores útiles para desarrollo: **filesystem, git, postgres, playwright (browser), context7 (docs de librerías actualizadas)**. Seguridad: no loguear a stdout en servidores locales, validar schemas de herramientas con Zod.

### III.6 RAG para código y memoria

- **Code RAG** = indexar el codebase en unidades buscables y recuperar las relevantes antes de responder/editar. **Indexar** solo cuando: repo enorme, queries repetitivas, codebase estable. Dejar que el agente **busque con grep/AST** cuando el repo es pequeño/medio (frescura garantizada). Un retriever débil produce las fallas clásicas: APIs alucinadas y ediciones en el archivo equivocado.
- **Context7** para la firma actual de una función de framework mientras codeas; **DeepWiki** para entender un repositorio público que no escribiste.
- **Memoria a largo plazo**: archivos persistentes entre sesiones (`learnings.md`, `decisions.log`), **handoff docs** para re-arrancar sesiones largas sin perder contexto crítico.

### III.7 Métricas y límites (datos 2025-2026)

- **GitHub Octoverse**: +40% de los PRs de GitHub (sep 2026) empezaron como borrador de un agente (vs 17% en marzo); 110M PRs iniciados por agentes solo en septiembre 2026.
- **GitClear "The Maintainability Gap"** (623M líneas analizadas): refactoring −70% y mantenimiento legacy −74% vs 2022; **duplicación de bloques de código +81%**; copy/paste intra-commit +41%; llamadas cross-file −35% (código menos conectado).
- **CodeRabbit**: PRs con IA promedian **10.83 issues vs 6.45 de los humanos (~1.7x)**.
- **DORA 2025**: la adopción de IA es universal y acelera entrega individual, pero **correlaciona con mayor inestabilidad** → la verificación (tests, review) es más importante que nunca.
- **Límites conocidos**: tareas largas pierden foco (context rot), codebases legacy gigantes y no documentadas son el peor caso.

---
