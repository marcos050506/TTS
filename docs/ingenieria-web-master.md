# INGENIERÍA Y DESARROLLO WEB — EL MANUAL COMPLETO (2026)

> Investigación profunda compilada: negocio → diseño → frontend → backend → datos → seguridad → DevOps → deploy → operación.
> Fuentes: State of JS/CSS 2025, OWASP Top 10:2025, CISA, web.dev, docs oficiales (React, Next.js, WCAG 2.2), a16z/YC 2026, reportes 2025-2026.

---

## PARTE I — NEGOCIO Y PRODUCTO

### I.1 Descubrimiento y validación de ideas

**The Mom Test** (3 reglas): ① habla de su vida, no de tu idea; ② pregunta por comportamientos específicos del pasado, no opiniones sobre el futuro; ③ habla menos y escucha más.
- Preguntas efectivas: "¿Qué hiciste la última vez que pasó esto?", "¿Qué probaste?", "¿Cuánto te cuesta tu solución actual?"
- Preguntas trampa (validación falsa): "¿Usarías esta app?", "¿Te parece útil?"
- **Monedas de evidencia**: tiempo (reunión de seguimiento), reputación (te presentan a alguien), dinero (pre-order/depósito).

**Frameworks comparados (scores 2026)**: The Mom Test 92/100 (primeras 20 entrevistas) · Lean Startup 86 (loops build-measure-learn) · JTBD 81 (posicionamiento y copy) · Business Model Canvas 78 (mapeo estratégico) · Design Thinking 72 (problemas ambiguos). Stack recomendado: BMC como marco + Mom Test para entrevistas + Lean Startup para MVP + JTBD para posicionamiento.

**Tipos de MVP según la hipótesis a testear:**

| Hipótesis | MVP recomendado |
| --- | --- |
| ¿Hay demanda? | Landing page + fake door / waitlist |
| ¿Funciona el servicio? | Concierge MVP (servicio manual) / Wizard of Oz (backend humano) |
| ¿Usarán/pagarán? | MVP funcional + pre-sales (dinero real es la única validación fuerte) |

Benchmarks de conversión: pre-orders 10-20% de visitantes; waitlist→comprador ~5% de suscriptores. Email signups miden interés; fake checkouts miden intención de compra.

### I.2 Modelos de negocio y pricing

| Modelo | Conversión free→paid típica | Ejemplos |
| --- | --- | --- |
| Tiered (Good/Better/Best) | pago desde inicio (modelo más popular, 57%) | mayoría B2B SaaS |
| Per-seat | pago desde inicio | Asana, Microsoft 365 |
| Usage-based | n/a (61% adopción) | AWS, Stripe, Twilio |
| Freemium | 3-5% bueno, 8-12% excelente (28% de SaaS lo usa) | Notion, Figma, Linear |
| Free trial | opt-in 18-25% (con tarjeta opt-out 48-50%) | HubSpot, Salesforce |
| Reverse trial | trial 14-30 días → free tier; menor conversión inicial, mayor LTV | Linear, Loom |

- **Value-based pricing**: precio por valor percibido, no por costo. 3 tiers capturan segmentos distintos.
- **Patrón híbrido "ganador" 2026**: separar acceso (suscripción) de consumo (usage/credits).

### I.3 Unit economics (benchmarks 2026)

| Métrica | Saludable | En rojo |
| --- | --- | --- |
| LTV:CAC | ≥ 3:1 (3:1-5:1 zona sana; >5:1 quizá sub-inviertes en crecimiento) | < 2:1 |
| CAC payback | <12 meses SMB · <18 mid-market · <24 enterprise | >18 en SMB |
| Churn mensual | B2B 2.5-5% · Enterprise 0.5-1.5% · B2C 5-10% | >7% crisis |
| Gross margin | 75-85% (mediana 77-81%) | <60% |
| NRR | >100% (mediana ~105%, top quartile >115%) | <85% |
| MRR growth early | 10-20% MoM | plano/ decreciente |

Fórmulas: `LTV = (ARPU × gross margin) ÷ churn` · `CAC payback = CAC ÷ (ARPU × gross margin)`. Ejemplo: CAC $500, ARPU $120/mo, margen 75% → payback = 5.6 meses. Regla **Rule of 40** (crecimiento + margen > 40 = sano). Costo mediano actual: $2.00 para adquirir $1 de ARR nuevo (+14% YoY, Benchmarkit 2025).

Benchmarks por segmento: bootstrapped micro-SaaS (payback 5-7 meses, LTV:CAC 3.6x, churn 3.8%, margen 90%) · PLG self-serve (8-11 meses, 3.8x) · mid-market (9-11, 4.4x) · enterprise (14-18, 4.8x, churn 0.9%).

### I.4 Gestión de producto

- **RICE** (Reach × Impact × Confidence ÷ Effort): para producto lanzado con datos. **MoSCoW**: para fase MVP con stakeholders no técnicos. **Kano**: separa must-haves de delighters. **WSJF**: valor/tiempo en Lean. Value-vs-Effort: decisiones rápidas.
- **OKRs por etapa**: <$1M ARR → activación, retención por cohortes; $1-10M → NRR, payback, burn multiple; $10M+ → NRR, Rule of 40, magic number. Cada iniciativa del roadmap debe conectar a un Key Result.
- User stories: "Como [usuario] quiero [objetivo] para [beneficio]" + criterios de aceptación Given/When/Then.
- Feedback loop: recopilar → analizar → actuar → **cerrar el ciclo comunicando al usuario qué cambiaste**.

### I.5 Legal mínimo para lanzar

1. **Terms of Service** + **Privacy Policy** (GDPR/CCPA: qué recolectas, cómo, por qué, con quién lo compartes, derechos del usuario, retención).
2. **Cookie consent**: cookies esenciales (auth, seguridad) exentas (legitimate interest); analytics/marketing requieren consentimiento explícito (ePrivacy; casillas pre-marcadas no cuentan). CMP: Cookiebot, OneTrust.
3. Registro de negocio/EIN para el procesador de pagos.
4. **PCI: nunca almacenar números de tarjeta crudos**.
5. Divulgación de renovación/cancelación de suscripciones (reglas FTC).

**Merchant of Record (el MoR es el vendedor y asume impuestos globales):**

| Opción | Comisión | $1,000 en ventas → te queda | Impuestos los declara |
| --- | --- | --- | --- |
| Stripe solo | 2.9% + $0.30 | $965 | Tú |
| Stripe + Billing + Tax | ~4.7% | $953 | Tú (Stripe calcula) |
| Stripe Managed Payments | ~7% | $930 | Stripe (MoR) |
| Paddle | 5% + $0.50 | $940 | Paddle |
| Lemon Squeezy | 5% + $0.50 (+1.5% intl) | $935 | Lemon Squeezy |

Elección: Paddle → SaaS B2B/B2C global con facturación enterprise; Lemon Squeezy → indie/digital/licencias; Stripe → máxima flexibilidad, clientes concentrados en un país.

### I.6 Errores más comunes (datos 2025-2026)

1. **Construir sin validar** (#1 error estratégico) — y confundir interés con demanda.
2. Priorizar producto sobre distribución ("build it and they will come" es mito).
3. Pricing mal (sub/ sobre-precio); falta de diferenciación.
4. Escalar prematuramente antes de product-market fit.
5. Subestimar compliance legal/tax internacional.

Contexto 2026: solo 34% de startups sobreviven >10 años; el umbral de PMF de Sean Ellis (40% "muy decepcionados si el producto desapareciera") sigue siendo el indicador fuerte; con IA el costo de codear cayó (~$20/mes), así que **la ideación/validación importa más que la ejecución** (Indie Hackers); a16z apuesta por "fat startups" full-stack; YC exige AI-native desde el día uno.

---

## PARTE II — PROCESO DE INGENIERÍA

### II.1 SDLC: fases y artefactos

| Fase | Artefactos clave |
| --- | --- |
| Planificación/requisitos | Historias de usuario, backlog, requisitos no funcionales |
| Diseño | Diagramas C4, ADRs, esquemas de BD, contratos de API |
| Implementación | Código, PRs, specs |
| Pruebas | Plan de pruebas, casos, matriz de trazabilidad |
| Despliegue | Release notes, checklist, config de infra |
| Mantenimiento | Post-mortems, backlog de incidencias, changelog |

### II.2 Metodologías (y cuándo Agile no sirve)

- **Scrum**: sprints 2-3 semanas, para features nuevos. **Kanban**: flujo continuo + WIP limits, para mantenimiento/soporte. Scrumban: transición.
- Agile no sirve cuando: requisitos fijos y bien definidos, regulación que exige trazabilidad exhaustiva, equipos sin superposición horaria, hardware/embedded certificado.
- **Ingeniería solista + IA (2025-2026)**: el cuello de botella se movió del código a requisitos, diseño y testing; equipos con IA migran de sprints a flujo continuo pull-based con WIP limits.

### II.3 Requisitos y diseño técnico

- **ADRs** (Architecture Decision Records): `Contexto | Decisión | Consecuencias`, en Markdown junto al código. Obligatorios para toda decisión arquitectónica significativa. Ej.: "Con alta carga, elegimos Redis para cachear (<50ms), aceptando costo de memoria".
- **C4 model**: 4 niveles — Contexto (sistema + actores) → Contenedores (apps, data stores) → Componentes → Código. Herramientas: Mermaid, PlantUML, c4model.com.
- API-first con OpenAPI; criterios de aceptación en un solo lugar, vinculados a specs.

### II.4 Calidad de código

- Clean code: nombres descriptivos, funciones <20-30 líneas, archivos pequeños con una sola razón de cambio, KISS + DRY.
- **SOLID**: responsabilidad única, abierto/cerrado, sustitución de Liskov, segregación de interfaces, inversión de dependencias.
- Patrones más útiles en web: Strategy (algoritmos intercambiables: auth, exporters), Repository (acceso a datos), Observer (eventos/UI), Factory, Middleware (pipeline HTTP).
- Code smells: god objects, métodos largos, duplicación, primitive obsession. Refactoring: extract method/class, renombrar, reordenar.
- **Deuda técnica**: catalogarla, priorizar por impacto, asignar sprints de deuda cada 3-4 sprints.

### II.5 Testing estratégico

Pirámide: ~70-80% unit (rápido, aislado) · ~15-25% integración · ~5-10% E2E solo rutas críticas (auth, pagos).
- **TDD** (red-green-refactor): los tests definen la API antes de implementar.
- Cobertura razonable: 80-90% unit, 70-80% integración; E2E solo lo crítico — no perseguir % global.
- **Contract testing** (Pact, OpenAPI bidireccional) para servicios independientes. **k6** para pruebas de carga (spike, soak). Smoke tests post-deploy.

### II.6 Documentación

- README: badges → descripción → quick start → instalación → uso → API → contribuir → licencia.
- Docs de API desde OpenAPI como source of truth; generación automática; hosting (ReadMe, Stoplight).
- **Docs-as-code**: Markdown en repo, validación en CI, diffs en PRs (MkDocs, Docusaurus, Sphinx). Estructura por servicio/dominio, no por tipo de documento.

### II.7 Code review

- Qué revisar: funcionalidad, calidad (SOLID/smells), seguridad (validación, auth, exposición de datos), performance (N+1), tests añadidos.
- **PRs < 400 LOC** — la calidad del review cae drásticamente después; un PR = un fix o una slice. Reviews 2x más rápidos y más defectos detectados.
- Pair programming (driver/navigator, rotar 25-30 min) para onboarding, debugging complejo y diseño de features críticas.

### II.8 IA en el desarrollo (2025-2026)

| Herramienta | Fortaleza |
| --- | --- |
| GitHub Copilot | Completion general, integración VS Code |
| Claude Code | Razonamiento complejo, refactors, arquitectura |
| Cursor | IDE integrado, features completas |

- Productividad medida: 55.8% más rápido en tareas bien definidas (Peng et al.); el beneficio decae con codebases grandes y requisitos difusos.
- Buenas prácticas: **Spec-Driven Development** (specs estructuradas como fuente de verdad, versionadas con el código), **context engineering** (convenciones y estructura del proyecto antes del prompt), **human-in-the-loop** (nunca auto-merge sin revisión), medir impacto (throughput, defect rate).

### II.9 Mantenimiento y evolución

- Observabilidad post-release con SLOs definidos antes del deploy.
- **Post-mortems sin culpa** (sistemas, no personas): detectar → responder → resolver → post-mortem en <1 semana.
- **SemVer** (MAJOR.MINOR.PATCH) + política de deprecación (ej. aviso 12 meses + guía de migración + feature flags).
- **Strangler Fig** para migrar sistemas heredados: proxy → reimplementar módulo a módulo → cortar tráfico viejo → remover. Los 7 caminos de modernización: retire, rehost, replatform, refactor, rebuild, replace.

### II.10 Cómo aprenden los mejores ingenieros

- Aprendizaje por proyectos reales (no tutorial hell); leer código OSS de calidad; dar y recibir reviews; mentoring.
- Habilidades en T: profundo en un área, amplio en el resto.
- Recursos gratuitos de primer nivel: **roadmap.sh**, **OSSU**, leer el source de React/Django/Kubernetes.
- Libros clave: *Designing Data-Intensive Applications* (Kleppmann) · *Clean Architecture* y *Clean Code* (Martin) · *The Pragmatic Programmer* (Hunt & Thomas) · *Domain-Driven Design* (Evans) · *Refactoring* (Fowler).

---

## PARTE III — FRONTEND

### III.1 Estado del ecosistema 2026

- **React domina con ~83.6% de uso** (State of JS 2025), arraigado en el mercado laboral y tooling.
- **Next.js usado por 59%** pero con sentimiento polarizado (21% positivo, 17% negativo).
- **Svelte 5 lidera satisfacción** (sistema de reactividad "Runes"); **Solid.js** mantiene la mayor satisfacción 5 años consecutivos (~10% uso, 86% satisfacción).
- **Vue.js ~52% de uso**, alternativa estable secundaria.
- **TypeScript: 40% escribe exclusivamente en TS**, solo 6% JS puro → TS es obligatorio en proyectos serios.
- **Vite: 98% de satisfacción**; Webpack cayó a 26%; Turbopack (estable en Next 15) apenas 28% de uso.
- El ecosistema llegó a "Peak Framework": era de creación frenética de frameworks terminó, hay estabilización.
- Meta-frameworks: Next.js dominante; **Astro crece (27% uso) y lidera satisfacción**; TanStack Start como alternativa fuerte.

**Qué aprender y cuándo:**
| Objetivo | Elección |
| --- | --- |
| Enterprise / e-commerce / empleo | React + Next.js 15 |
| DX y rendimiento, equipos pequeños | Svelte 5 + SvelteKit |
| Equilibrio flexibilidad/convenciones | Vue 3 + Nuxt |
| Rendimiento extremo, señales finas | Solid.js |
| Sitios de contenido, JS mínimo en cliente | Astro |

### III.2 Estrategias de renderizado

| Estrategia | Qué es | Cuándo usar |
| --- | --- | --- |
| CSR | Todo en el navegador | Apps internas tras login, dashboards |
| SSR | HTML por petición | Contenido personalizado, SEO dinámico |
| SSG | HTML en build time | Docs, marketing, blogs |
| ISR | Estático regenerado bajo demanda | E-commerce, contenido que cambia poco |
| Streaming SSR | HTML en chunks | Apps completas con datos lentos |
| RSC (React Server Components) | Componentes solo-servidor, cero JS cliente | Default en Next 15; reducir JS ~40% |
| Islas / partial hydration | Solo widgets interactivos envían JS | Contenido estático + interactividad puntual |

React 19: estable desde dic 2024; **Partial Pre-rendering** (19.2) pre-renderiza lo estático y reanuda después; caching en Next 15 es **opt-in** (fetch no cachea por defecto).

### III.3 Gestión de estado

- **Server state → TanStack Query** (o SWR): fetching, caché, stale-while-revalidate, optimistic updates.
- **Client state → Zustand** (ligero) · Redux Toolkit (estándar oficial) · Jotai (átomos, fine-grained).
- **Formularios → React Hook Form** + **Zod** para validación (schema-first, tipos inferidos; alternativa ligera: Valibot; ambas soportan Standard Schema).
- Svelte 5: reactividad nativa, sin librerías; Vue: Pinia.

### III.4 Estilos y design systems

- **Tailwind CSS v4**: motor Rust + Lightning CSS, config en CSS, ~5x más rápido que v3 → **default para proyectos nuevos**.
- **CSS Modules**: cero runtime, para librerías compartidas.
- **vanilla-extract / Panda CSS**: zero-runtime + type-safety, para design systems TS-heavy.
- ⚠️ **styled-components/Emotion en modo mantenimiento (2025)**: no usar en proyectos nuevos, especialmente con RSC.
- Componentes headless accesibles: **shadcn/ui** (de facto con Tailwind), **Radix UI**, Headless UI.
- Design tokens: Open Props (CSS nativo), vanilla-extract (tokens tipados).
- **Storybook 10** (ESM-only): catálogo de componentes; pesado para proyectos chicos, esencial con múltiples equipos.

### III.5 Rendimiento (Core Web Vitals)

Umbrales: **LCP ≤ 2.5s · INP ≤ 200ms · CLS ≤ 0.1**.

**LCP**: optimizar TTFB; `fetchpriority="high"` en la imagen LCP (nunca `loading="lazy"` en ella); AVIF/WebP + `srcset`/`sizes`; eliminar CSS/JS bloqueante.

**INP**: eliminar long tasks (>50ms), `scheduler.yield()`, deferir terceros, mover cálculos a Web Workers, `content-visibility: auto`, evitar lecturas de layout tras escrituras de estilo.

**CLS**: width/height explícitos en imágenes/video; `font-display: optional` + `size-adjust`; reservar espacio para contenido async.

Herramientas: Lighthouse CI con budgets por deploy; code splitting por ruta y dynamic imports. Next 15 con RSC reduce el JS cliente ~40% vs Next 14.

### III.6 Accesibilidad (WCAG 2.2) e i18n

- Principios POUR: Perceptible, Operable, Comprensible, Robusto. **WCAG 2.2 nivel AA es el baseline no opcional.**
- Criterios clave: contraste ≥ 4.5:1; focus visible (`:focus-visible`); 2.4.11 focus no oculto (nuevo, AA); 4.1.2 name/role/value.
- **HTML nativo primero, ARIA solo si hace falta** (`<button>` vs `<div role="button">`).
- Herramientas: `eslint-plugin-jsx-a11y`, axe-core en CI, Testing Library (getByRole = test de a11y). La detección automática cubre ~30-50%; el resto es testing manual (orden de focus, lectores de pantalla).
- i18n: **i18next** (líder), FormatJS/react-intl, LinguiJS. Pseudo-localización antes de traducir. RTL con propiedades lógicas CSS. Fechas/números con `Intl`. Validación de claves de traducción en CI.

### III.7 Testing frontend

Pirámide: ~30% unit (Vitest) · ~50% componentes (Testing Library) · ~10% visual · ~10% E2E (Playwright).

- **Vitest** (API compatible con Jest, integración Vite) + **Testing Library** (queries por rol/label, no por CSS ni internals).
- **MSW** para interceptar red en unit y browser tests.
- **Playwright** dominante en E2E (multi-browser, auto-wait, traces, paralelo, codegen); Cypress pierde terreno aunque gana en DX de debugging.
- Visual regression: comparación de screenshots de Playwright, o Chromatic/Percy con Storybook.
- Filosofía: "cuanto más se parecen tus tests a la forma en que se usa el software, más confianza dan".

### III.8 Seguridad frontend

- **XSS**: React/Vue/Svelte escapan por defecto; los escapes son `dangerouslySetInnerHTML` / `v-html` / `{@html}` — sanitizar siempre (Sanitizer API nativa; DOMPurify como fallback).
- **CSP estricta 2026**: `script-src 'self' 'nonce-…' 'strict-dynamic'` + Trusted Types (`require-trusted-types-for 'script'`).
- **CSRF**: cookies `SameSite=Lax`/`Strict` (ya default en browsers), double-submit tokens, validar Origin.
- **Auth en cliente**: OAuth 2.0 + PKCE obligatorio (implicit deprecated); **passkeys (WebAuthn)** como default moderno con fallback a password; access tokens 5-15 min en memoria; refresh en cookies `httpOnly, Secure, SameSite=Strict`. **Nunca tokens en localStorage/sessionStorage.**
- **Supply chain (crítico 2025-2026)**: worm "Shai-Hulud" (500+ paquetes npm), compromiso de Keyv (1,300+ versiones, 2B descargas/mes), Axios (mar 2026). Mitigaciones: lockfiles congelados en CI (`--frozen-lockfile`), SRI para scripts CDN, menos dependencias, `npm audit`, Dependabot/Renovate, npm provenance, SBOM + SLSA, MFA resistente a phishing en GitHub/npm.
- **CORS** no es seguridad: es política del navegador. Nunca `*` con credenciales.

### III.9 Tooling

- TypeScript + `tsc --noEmit` en CI.
- Build: **Vite** (default), Turbopack en Next (dev hasta 53% más rápido en arranque, 96.3% más rápido Fast Refresh), Rolldown emergente.
- Lint/format: ESLint 9 (flat config) + Prettier, o **Biome/Oxlint** (Rust, mucho más rápidos).
- Monorepos: Turborepo, Nx, pnpm workspaces.
- Git hooks (husky/lefthook): pre-commit con lint+format; pipeline CI: lint → type-check → test → build → deploy.

**Stacks recomendados por tipo de proyecto:**

| Proyecto | Framework | CSS | Estado | Testing |
| --- | --- | --- | --- | --- |
| E-commerce / app | React + Next 15 | Tailwind v4 | TanStack Query + RHF + Zod | Vitest + RTL + Playwright |
| Contenido / marketing | Astro | Tailwind / CSS Modules | Nativo o Zustand | Vitest + RTL + Playwright |
| Startup / MVP | Svelte 5 + SvelteKit | Tailwind v4 | Reactividad nativa | Vitest + RTL |
| Design system | React + vanilla-extract/Panda | vanilla-extract/Panda | Zustand/Jotai | Vitest + RTL + MSW |

---

## PARTE IV — BACKEND Y DATOS

### IV.1 Lenguajes y frameworks 2026

| Lenguaje | Frameworks | Fortalezas | Cuándo elegirlo |
| --- | --- | --- | --- |
| Node.js | Express, **Fastify** (~79k req/s), NestJS, Hono, Bun | Ecosistema npm más grande; Hono corre en Workers/Deno/Bun/Cloudflare | Unificar TS front/back, edge/serverless, startups |
| Python | **FastAPI** (validación + OpenAPI automático), Django (batteries included, admin) | Productividad, ML/AI | APIs modernas, servicios de IA, apps completas |
| Go | Gin (~53k req/s), Echo | Concurrencia, binario estático, simplicidad | Microservicios de alto rendimiento |
| Rust | Axum (Tower), Actix | Memory safety + velocidad extrema | Servicios críticos de performance |
| Java/Kotlin | Spring Boot | Enterprise, tooling maduro | Sistemas enterprise, equipos Java |

Recomendación: startup/greenfield → TS + Fastify/Hono o Python + FastAPI; alta performance → Go/Rust; edge → Hono.

### IV.2 APIs

- **REST**: versionado por URL (`/v1/…`); paginación con Link headers o page/limit; para sistemas tradicionales y caché HTTP nativa.
- **GraphQL**: sí → múltiples clientes con necesidades variadas, evitar over/under-fetching; no → sistemas simples o cuando necesitas caché HTTP fuerte (Apollo Server, Code Generator).
- **gRPC/Protobuf**: comunicación interna entre microservicios, alto throughput (~1M msgs/s), streaming bidireccional; no para exponer directo a browsers.
- **tRPC/Hono RPC**: tipos TS end-to-end sin schemas separados.
- **OpenAPI contract-first**: definir el contrato primero y generar clients/servers (FastAPI lo hace automático).
- **Idempotencia**: header `idempotency-key` (UUID del cliente, el servidor deduplica) — obligatorio en pagos y escrituras críticas.

### IV.3 Bases de datos

| Motor | Cuándo |
| --- | --- |
| **PostgreSQL** (default) | Datos relacionales; JSONB, full-text search, PostGIS, índices GIN |
| MySQL | Web tradicional, compatibilidad LAMP |
| MongoDB | Schema variable, catálogos, datos anidados sin joins |
| Redis | Caché, sesiones, rate limiting, TTL |
| DynamoDB | Escala masiva serverless, AWS-native |

- **ORMs**: Prisma (type-safe, migraciones declarativas) · Drizzle (TS-first, overhead mínimo, casi SQL crudo) · SQLAlchemy (Python) · GORM (Go).
- **Pooling**: PgBouncer para PG; regla práctica de pool `3 × conexiones + 1` o `cpu_count × 2`; prepared statements (performance + anti-inyección).

### IV.4 Caché y rendimiento

- Estrategias: **read-through** (la más simple y segura) · write-behind (mayor throughput, riesgo de pérdida) · write-through · TTL + invalidación por eventos.
- Redis: caché semántico, sincronización DB→cache en tiempo real (RDI), sesiones.
- **N+1 queries**: eager loading / joins / batch. **Paginación keyset (seek)** en vez de `OFFSET` en tablas grandes. CDN para estáticos y respuestas cacheables.

### IV.5 Arquitectura

- **Modular monolith** = tendencia 2025-2026: un deploy, módulos internos bien separados. Microservicios solo con equipos grandes y necesidad de escalar dominios de forma independiente.
- Event-driven: Kafka/RabbitMQ; colas y jobs (BullMQ en Node).
- Patrones: **CQRS** (separar modelo de escritura y lectura), **Outbox** (consistencia en transacciones distribuidas), **Saga** (transacciones entre servicios con compensación).
- **Clean/Hexagonal**: puertos y adaptadores; capas dominio → aplicación → infraestructura; testability y cambio de proveedores sin tocar el negocio.

### IV.6 Autenticación y autorización

| Enfoque | Cuándo |
| --- | --- |
| Sesiones server-side (Redis) | Apps monolíticas; revocación inmediata |
| JWT stateless | Sistemas distribuidos, mobile |
| OAuth2/OIDC | "Login con Google/GitHub", estándar de industria |
| Passkeys/WebAuthn | Passwordless resistente a phishing (default moderno) |
| 2FA/TOTP | Segundo factor (Authenticator, Authy) |

- RBAC (roles) vs ABAC (atributos) para autorización.
- Librerías: **Auth.js** (agnóstico: Next, SvelteKit, Express, Workers), Clerk (hosted, MFA), Auth0 (enterprise), Supabase Auth.
- Reglas duras de 2026: OAuth2 + PKCE obligatorio (implicit deprecated); refresh tokens en cookies `httpOnly, Secure, SameSite=Strict`; access tokens de 5-15 min.

### IV.7 Seguridad backend (OWASP Top 10:2025)

A01 broken access control · A02 fallos criptográficos · A03 inyección · A04 insecure design · A05 misconfiguración · A06 componentes vulnerables · A07 fallos de autenticación · A08 integridad de datos · A09 logging/monitoreo insuficiente · A10 SSRF.

Prácticas obligatorias: prepared statements siempre (nunca concatenar SQL); rate limiting distribuido (sliding window / token bucket con Redis+Lua); validación de entrada Y salida con schemas (Zod, Pydantic, Joi); secretos en secret manager (no en el repo); TLS 1.3 + AES-256; security headers (Helmet: CSP, HSTS, X-Content-Type-Options).

### IV.8 Fiabilidad

- Transacciones ACID; concurrencia con optimistic locking (columna version) o pessimistic (`SELECT FOR UPDATE`).
- Timeouts por operación + retries con backoff exponencial (evitar cascadas).
- **Circuit breakers** (opossum, Hystrix), bulkheads (aislamiento de recursos), fallbacks degradados.
- **Idempotencia en pagos**: clave de idempotencia + operaciones retry-safe (Stripe lo exige).

### IV.9 Archivos y multimedia

- **S3** (99.999999999% durabilidad) o **R2 de Cloudflare** (sin costos de egress).
- **Pre-signed URLs**: upload directo del cliente (PUT) y descargas seguras (GET) sin pasar por tu servidor ni exponer credenciales.
- Procesamiento asíncrono: Sharp (Node) / Pillow (Python) para imágenes; FFmpeg, Cloudinary o Mux para video; entrega por CDN.

### IV.10 Stack backend recomendado 2026

- **Default**: TypeScript + Fastify/Hono + PostgreSQL + Drizzle/Prisma + Redis.
- **Alternativa Python**: FastAPI + SQLAlchemy + PostgreSQL.
- **Microservicios de performance**: Go + Gin o Rust + Axum.
- Obligatorio en cualquier stack: OpenAPI contract-first, rate limiting, validación de schemas, pooling monitoreado, caché estratégico, security headers, logging estructurado + OTel.

---

## PARTE V — DEVOPS, DEPLOY Y OPERACIÓN

### V.1 Ciclo de vida del deploy

- Entornos dev/staging/prod separados; **feature flags** (LaunchDarkly, Unleash, Flagsmith) desacoplan deploy de release.

| Estrategia | Cuándo usar | Trade-off |
| --- | --- | --- |
| Rolling | Default stateless (K8s) | Sin costo extra; rollback en minutos |
| Canary | APIs de alto tráfico; promover por métricas | 1-5% inicial de tráfico |
| Blue-Green | Stateful, alto stakes, rollback instantáneo | 2x infra durante cutover |
| Recreate | Downtime aceptable, single-instance | Interrupción |

- **Migraciones seguras — expand-migrate-contract**: ① añadir columnas/tablas nuevas sin quitar nada (deploy schema antes que código) → ② backfill de datos → ③ remover lo viejo días después, en deploy separado. Plan de rollback ANTES del deploy: los primeros 10 minutos post-deploy son los más peligrosos.

### V.2 Git y colaboración

| Situación | Workflow |
| --- | --- |
| API/web service, deploy diario | Trunk-Based (branches de horas + feature flags; lo asocian los DORA metrics a equipos de élite) |
| Equipo empezando con CI | GitHub Flow (main deployable, PRs ≤ 2 días) |
| Múltiples versiones soportadas (on-prem/SDK) | Trunk + release branches; GitFlow solo si hay que mantener versiones en paralelo |

- **Conventional Commits** (`feat:`, `fix:`, `refactor:`, `chore:`…; `feat!:` = breaking) + SemVer + changelog automático.
- **Merge queues**: cuando dos PRs pasan CI individualmente pero rompen main juntos, la cola prueba cada PR contra main + lo anterior.

### V.3 CI/CD

Pipeline típica GitHub Actions: `quality (lint+typecheck) → test (matrix) → build (Docker) → deploy (aprobación de environment)`.
- Caché de dependencias con hash del lockfile (`actions/cache@v4`); matrix builds (Node 18/20/22 × OS); reusable workflows (`workflow_call`) y composite actions; `concurrency` para evitar carreras; timeouts por job.
- GitLab CI: stages secuenciales, jobs paralelos dentro del stage, `parallel:matrix` (hasta 200), artifacts 30 días.
- Secretos: GitHub Actions secrets + **OIDC federation** para credenciales cloud de corta vida; nunca `toJson(secrets)`; least privilege en `GITHUB_TOKEN`.

### V.4 Contenedores

- **Multistage builds**: imágenes 70-80% más pequeñas (Node+TS: 1.1GB→95MB; Next.js: 1.4GB→180MB; Go: 750MB→18MB). Bases minimal (alpine/distroless/slim); copiar el manifest de dependencias ANTES que el source (cache de layers); `.dockerignore` (node_modules, .git, .env); BuildKit.
- Compose para desarrollo con `develop.watch` (hot-reload) y archivos separados dev/prod.
- **¿K8s en 2026?** NO si eres 1-dev/equipo chico sin ops, un solo servicio + DB + cola, o quieres velocidad (usa Cloud Run/Fargate, Railway/Render/Fly, o VPS). SÍ si hay múltiples servicios, equipo dedicado de plataforma, traffic management avanzado, o estandarización entre muchos equipos.

### V.5 Plataformas de deploy 2026

| Plataforma | Free tier | Mejor para | Ojo con |
| --- | --- | --- | --- |
| Vercel | 1M invoc, 100GB | Next.js, frontend, edge | Bandwidth caro a escala |
| Netlify | 300 créditos/mes | Jamstack, forms, previews | Pausa el sitio si excedes |
| Railway | trial $5 | API siempre-encendida + DB, WebSockets, DX rapidísimo | Usage-based |
| Render | 512MB web + 256MB PG | Servicios persistentes + Postgres gestionado | Free duerme tras 15 min |
| Fly.io | — | Apps globales low-latency, Docker | Requiere Docker |
| Cloudflare Workers/Pages | 100K req/día, bandwidth $0 | Edge barato, APIs, static | CPU capped por request |
| Cloud Run / App Runner / Container Apps | pay-per-use | Contenedores con URL, scale-to-zero | Cold starts |

**Serverless vs contenedores vs VPS**: tráfico bajo/espicoso → functions (mejor costo); throughput alto y estable → contenedores o K8s bin-packed; batch >15 min → jobs/VMs; equipo 1-3 → VPS; 5-50 → serverless containers; 30+/equipo dedicado → K8s.

### V.6 Infraestructura como código

- **Terraform/OpenTofu** (HCL, ecosistema de providers, state en S3 remoto con versioning; OpenTofu añade cifrado de state). **Pulumi**: infra en TS/Python/Go con secrets first-class. **Ansible**: config management agente-less por SSH.
- DNS/TLS como código con el provider de Cloudflare (TLS 1.3, Let's Encrypt automático); cuentas Cloudflare separadas para staging/prod para evitar drift.

### V.7 Observabilidad

- **3 pilares**: metrics (Prometheus + Grafana; largo plazo Mimir/Thanos), logs (Loki/ELK), traces (OpenTelemetry → Tempo/Jaeger; Honeycomb). Correlacionar todo con `trace_id`.
- **Golden signals**: latencia, tráfico, errores, saturación. Métodos USE (recursos) y RED (servicios).
- **SLOs y error budgets**: SLI = % de eventos buenos; SLO = objetivo en ventana (ej. 99.9% en 30 días); budget = 100% − SLO. Burn rate: 14.4x en 1h → página crítica; 3x en 1 día → ticket. El 80% de los equipos subestima el costo de observabilidad a escala — puede superar el costo de la app.
- Stack recomendado: Prometheus/Grafana + Loki + Tempo + Alertmanager; Sentry para error tracking de app.

### V.8 Bases de datos en producción

- Backups automáticos + PITR: Neon (restore point-in-time hasta 30 días en Scale), Supabase (7/14/30 días según plan; PITR add-on).
- **Read replicas**: Neon las comparte storage (sin lag, ~8s a primera query); Supabase usa réplicas WAL separadas. Offload de cargas read-heavy.
- **Connection pooling**: PgBouncer / Supavisor / RDS Proxy — obligatorio con serverless (cada función abre conexiones).
- Postgres serverless: Neon (scale-to-zero, driver HTTP), Supabase ($25/mo base + PostgREST), PlanetScale (migraciones non-blocking vía deploy requests), Aurora Serverless v2.

### V.9 Seguridad de infraestructura

- Secretos: eliminar credenciales estáticas (OIDC); Doppler/Vault para dinámicos con audit trail; nunca secretos como JSON estructurado; máscara en logs.
- SSH: restringir por IP/puerto, claves Ed25519, root/password login off; o zero-trust (Cloudflare Access + Tunnel, Tailscale).
- OWASP Top 10:2025 aplica a infra: broken access control (RBAC), fallos criptográficos (TLS 1.3), inyección, insecure design, misconfiguración, componentes vulnerables (SBOM + updates), fallos de auth (MFA), integridad (releases firmadas), logging/monitoreo, SSRF.

### V.10 Costos (0 → millones de usuarios)

Fórmulas de capacidad: `requests ≈ DAU × 50 × 30` · `egress GB ≈ requests × 100KB` · ~58 req/s promedio con 100K DAU.

| Plataforma (~100K usuarios/mes) | Costo aprox. |
| --- | --- |
| Cloudflare Workers | ~$90 (egress gratis) |
| Railway | ~$100+ |
| Cloud Run | ~$10 (100K req) → $578 (100M req) |
| Vercel comercial | ~$2,100 (bandwidth $40/100GB extra) |
| AWS multi-tenant completo | ~$6,540/mo (DB $1,214 + CDN $1,184 + observabilidad $1,060 + storage $531 + resto) |

- CDN: Cloudflare Pages $0 bandwidth; Vercel 100GB gratis luego $40/100GB; Bunny CDN $0.005/GB vs CloudFront $0.085/GB (17x).
- Tres palancas: right-sizing, caché/CDN eficiente, y **controlar el costo de logs/métricas** (la sorpresa #1 a escala). Trackear cost/customer desde el día uno.

### V.11 Hoja de ruta por etapa

- **MVP (0-100 usuarios)**: Vercel/Netlify/Cloudflare free tiers + Supabase/Neon free; GitHub Flow; CI básico (lint→test→build→deploy); Sentry.
- **Crecimiento (100-10K)**: Railway/Fly.io/Render o Vercel Pro; trunk-based + feature flags + merge queues; multistage Docker obligatorio; SLOs + burn-rate alerts; réplicas de lectura + pooling.
- **Escala (10K+)**: K8s gestionado (blue-green/canary con análisis de métricas), multi-región, service mesh, OTel completo, sharding/replicas multi-región, compromisos de capacidad y auditorías de costo.

---
