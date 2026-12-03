# PROCESOS EN PROFUNDIDAD — FRONTEND Y BACKEND (2026)

> Compañero de `ingenieria-web-master.md`: aquí cada proceso se documenta paso a paso (secuencias numeradas), no conceptos generales.

**Estado de compilación:** [x] Pipeline de build y renderizado (frontend) · [x] Ciclo de vida backend (auth, DB, colas, pagos) · [x] Flujos fullstack end-to-end

---

## PARTE A — PROCESOS INTERNOS DEL FRONTEND

> Anexo extendido con diagramas completos: `docs/referencias/frontend-internal-processes-report.md`

### A.1 Pipeline de build: source → bundle

**Secuencia (Vite)**: ① el navegador pide los módulos como **ESM nativo en dev** (sin bundle) → ② **pre-bundling de dependencias**: esbuild (Go) escanea bare imports de node_modules, convierte CJS/UMD→ESM, cachea en `.vite/deps` (20-30x más rápido que tsc) → ③ cada módulo fuente pasa por SWC → AST → transform (JSX, TS) → ④ en **producción**: Rollup/Rolldown recorre el module graph.

- **Tree-shaking**: análisis estático de imports/exports ESM. `"sideEffects": false` en package.json → agregado agresivo; `"sideEffects": ["*.css"]` → selectivo.
- **Code splitting**: `import()` genera chunks con hash; `React.lazy` + Suspense pone boundaries.
- **Minificación**: esbuild (rápida) o Terser (agresiva) + dead code elimination.
- **Hashing/cache busting**: `app.[contenthash].js` — el hash cambia solo si el contenido cambia; el CDN cachea para siempre los hashes viejos.
- **Source maps**: mapean línea/columna compilada → source original (subirlos a Sentry, no al bundle público).

| Característica | Vite | Turbopack | Webpack |
| --- | --- | --- | --- |
| Motor | esbuild (Go) + JS | Rust (incremental a nivel de función) | JS (module graph completo) |
| HMR | 50-200ms | <50ms constante | 300-900ms |
| Cold start | 1-3s | 2-8s | 10-78s |
| Caché persistente | No | Sí | vía plugins |

### A.2 Pipeline de renderizado del navegador

**Secuencia (Critical Rendering Path)**: ① HTML → tokens → **DOM** · ② CSS → **CSSOM** (CSS bloquea el parser: `@import` y `<link rel=stylesheet>` sin media son render-blocking) · ③ **Render tree** = DOM + CSSOM, excluye `display:none` · ④ **Style calculation** (herencia, specificity, cascade) · ⑤ **Layout/Reflow**: geometría exacta de cada nodo (CPU, costoso, recursivo) · ⑥ **Paint/Raster**: píxeles y bitmaps (posible off-main-thread) · ⑦ **Composite en GPU**.

| Tipo | Causa | Costo |
| --- | --- | --- |
| Reflow | geometría (width, height, display, margin) | Alto (CPU) |
| Repaint | visual sin geometría (color, visibility) | Medio (CPU) |
| Composite | `transform`/`opacity` en capas GPU | Muy bajo |

**Event loop**: timers/I/O = macrotasks; `Promise.then`/`queueMicrotask` = microtasks que se vacían después de cada macrotask (1000 `.then` seguidos bloquean el render). `requestAnimationFrame` corre antes del paint del próximo frame (16ms @60fps — un callback más largo = jank). **`scheduler.yield()`** cede el control al scheduler para partir trabajo largo; **`isInputPending()`** dice si hay entrada de usuario pendiente para decidir si ceder.

### A.3 Hidratación en profundidad (React)

**Proceso**: ① SSR (`renderToPipeableStream`) envía HTML → ② el navegador lo pinta ya · ③ descarga/parsea JS → ④ `hydrateRoot` toma el DOM existente y adjunta listeners comparando server HTML vs primer render del cliente → ⑤ match = interactivo; **mismatch** = React descarta el HTML del server y re-renderiza todo en cliente.

**Mismatches típicos y solución**:

| Causa | Solución |
| --- | --- |
| `window`/`document`/`localStorage` en render | mover a `useEffect` o chequear `typeof window` |
| `Math.random()` / `Date.now()` en render | inicializar en `useState` con flag `isClient` |
| Render condicional por `window.innerWidth` | condición en `useEffect` o CSS media queries |
| `suppressHydrationWarning` en el padre | ponerlo **en el elemento exacto** que señala el warning |

**Streaming SSR + selective hydration (React 18+)**: el server envía el shell inmediatamente con fallbacks de `<Suspense>`; a medida que los componentes resuelven, inyecta `<script>` que reemplaza los skeletons in-place; los componentes listos hidratan primero; **si el usuario interactúa con un subtree aún no hidratado, React prioriza hidratarlo y repite la interacción**.

**RSC Flight protocol**: payload en streaming que serializa el árbol de componentes de servidor (estructura del árbol con offsets, valores serializados, markers de boundaries de Suspense, checksum final). Los Server Components no envían listeners ni callbacks. **Partial Pre-rendering (Next.js)**: shell estático servido desde CDN edge + "dynamic holes" streameados por request.

### A.4 Data fetching en cliente: ciclo de vida de una query (TanStack Query)

1. `useQuery({ queryKey, queryFn, staleTime, gcTime })` crea la query en el QueryCache.
2. El componente se suscribe (observer); si hay caché, muestra datos ya.
3. **Fresh** (dentro de `staleTime`, default 0) → sin request. **Stale** → refetch en background mostrando los datos viejos (patrón stale-while-revalidate).
4. **Deduplicación**: mismo queryKey → una sola request de red aunque 5 componentes lo usen.
5. **Triggers de refetch**: remount, window focus, reconexión de red, `invalidateQueries` explícita.
6. **Retries**: 3 intentos con backoff 1s→2s→4s; tras fallar → estado `error` (los datos stale siguen visibles).
7. **Optimistic update**: `onMutate` toma snapshot → `setQueryData` escribe el estado optimista → si la mutación falla, **rollback con el snapshot**.
8. **GC**: sin observers durante `gcTime` (default 5 min) → la caché elimina la entrada.
9. Prefetch (`prefetchQuery` en hover de link) llena la caché antes de navegar.
10. React 19 `use(promise)`: dentro de `<Suspense>`, suspende mientras resuelve.

### A.5 Cargas críticas: resource hints y Service Workers

| Hint | Uso | Ahorro típico |
| --- | --- | --- |
| `preconnect` | 2-3 orígenes críticos (CDN, fonts, API) | 100-300ms mobile |
| `dns-prefetch` | terceros menos críticos (fallback) | 20-120ms |
| `preload` | 1-3 recursos de la página actual (fuente LCP, hero) | descubre 200-500ms antes |
| `prefetch` | navegación probable siguiente | prioridad baja |
| `fetchpriority` | ajuste fino: `high` en imagen LCP, `low` en analytics/below-fold | optimiza el orden de fetch |

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preload" href="/hero.webp" as="image" fetchpriority="high">
<link rel="preload" href="/fonts/inter.woff2" as="font" type="font/woff2">
```

**Service Workers — 3 estrategias**: **Cache-first** (assets versionados, fonts, app shell: hit → devuelve, miss → red + guarda) · **Network-first** (HTML personalizado/APIs con auth: red primero, caché como fallback offline) · **Stale-while-revalidate** (páginas de producto/blog: responde de caché y actualiza en background — "una visita por detrás" de frescura).

### A.6 Ciclo de vida de componentes React y React Compiler 1.0

**Montaje**: render phase (ejecuta la función → VDOM) → commit phase: DOM mutations → `useLayoutEffect` (síncrono, **antes del paint**; para medir DOM/posicionar tooltips) → paint → `useEffect` (asíncrono, **después del paint**; fetching, subscriptions, analytics). Orden de ejecución: child → sibling → parent en ambos.

**Re-render triggers**: cambio de estado, re-render del padre, cambio de Context, cambio de `key`. **Bailouts**: `React.memo` con props idénticas por referencia; `useMemo`/`useCallback` con deps idénticas.

**React Compiler 1.0 (estable oct 2025)**: analiza el control-flow graph de cada componente e inserta **memoización granular a nivel de expresión** — reemplaza la mayoría de `useMemo`/`useCallback` manuales. No memoiza: deps de `useEffect`, side-effects en render, mutaciones de props/state. Si el código viola las Rules of React, hace **bailout** (funciona sin optimizar). Migración 2026: confiar en el compiler por defecto, no borrar los hooks manuales apresuradamente; conservarlos donde haya bailouts irreparables o igualdad de referencia exacta.

**Reconciliation**: diff del VDOM en O(n) (top-down, `keys` estables identifican elementos; sin keys, peor caso O(n³)); cada nodo VDOM es un **Fiber** con linked list de hooks (`memoizedState`) — el orden de hooks debe ser constante entre renders.

---

## PARTE B — PROCESOS INTERNOS DEL BACKEND

> Anexo extendido con diagramas completos: `docs/referencias/backend-internal-processes-report.md`

### B.1 Ciclo de vida de una petición HTTP (13 pasos)

① **DNS** (1ms cache hit / 50-200ms primera vez) → ② **TCP + TLS 1.3 handshake** (50-200ms; HTTP/3 QUIC sobre UDP permite 0-RTT) → ③ **CDN edge** (0-50ms si está cacheado; +30-100ms si va a origin) → ④ **load balancer** (1-10ms; round-robin/least-connections) → ⑤ **reverse proxy** (TLS termination, routing, 1-3ms) → ⑥ **app server**: parse + routing → ⑦ **middleware pipeline** en orden: request-id → CORS → rate limit → auth → body parsing → logging → handler (el orden importa para cortocircuitos: auth antes que body parsing) → ⑧ **handler** (lógica de negocio) → ⑨ **ORM** (checkout del pool, prepared statement) → ⑩ **DB** (5-20ms query simple; 50-500ms con joins) → ⑪ **serialización** a JSON (sin filtrar campos sensibles) → ⑫ **headers de respuesta** (`Cache-Control`, `ETag`, `Server-Timing`) → ⑬ **conexión**: keep-alive (HTTP/1.1), multiplexing (HTTP/2), QUIC (HTTP/3).

**Cómo medir cada tramo**: DNS `dig` · TCP/TLS `openssl s_client` · servidor `curl -w` + header `Server-Timing` + APM · DB `EXPLAIN ANALYZE` + `pg_stat_statements` · total `curl -w '%{time_total}'` + Web Vitals.

### B.2 Autenticación paso a paso

**OAuth2 Authorization Code + PKCE (8 pasos)**: ① cliente genera `code_verifier` (43-128 chars random) y `code_challenge = base64url(sha256(verifier))` → ② redirect a `/authorize` con `response_type=code, client_id, redirect_uri, scope, state, code_challenge, code_challenge_method=S256` → ③ usuario se autentica y aprueba scopes → ④ redirect de vuelta con `?code=…&state=…` (código de un solo uso, vida corta) → ⑤ **server-to-server**: `POST /token` con `grant_type=authorization_code` + `code_verifier` (el server recomputa el hash y lo compara con el challenge — si difiere, rechaza) → ⑥ respuesta: `access_token` (vida ~15 min) + `refresh_token` → ⑦ llamadas al resource server con header `Authorization: Bearer` (nunca en query string) → ⑧ sesión local con cookie `HttpOnly`. Errores estándar (RFC 6749 §5.2): `invalid_grant`, `invalid_client`, `unauthorized_client`, `unsupported_grant_type`, `invalid_scope`. **RFC 9700 (2025)**: refresh token **rotation** obligatoria — cada uso emite uno nuevo e invalida el viejo; si dos parties usan el mismo token revocado, se revoca la cadena completa.

**Sesión**: login → `Set-Cookie: session=UUID; HttpOnly; Secure; SameSite=Lax` (session ID guardado en Redis/DB, el frontend nunca ve el access token — patrón BFF) → middleware verifica y **rota el session ID en cada request** (anti-fixation) → refresh con `grant_type=refresh_token` → logout: `POST /revoke` + cookie con `Max-Age=0`.

**Verificación JWT** (Header.Payload.Signature): ① verificar firma con la clave pública (RS256/ES256) · ② `exp` no expirado · ③ `aud` = tu client_id · ④ `iss` = URL esperada del authorization server · ⑤ `nbf`/`iat` consistentes. Usar librerías mantenidas, nunca verificar a mano.

**Passkeys/WebAuthn — ceremonia de registro**: ① RP genera `challenge` única + `pubKeyCredParams` (ES256, RSA-PSS) + `authenticatorSelection` → ② `navigator.credentials.create()` → ③ el browser verifica que `rp.id` coincide con el origen exacto, el authenticator verifica presencia/usuario (UP/UV), genera el par de claves (**la privada jamás sale del authenticator**) y devuelve `attestationObject` → ④ el RP verifica `type=webauthn.create`, challenge byte-a-byte y `origin`, extrae `credentialPublicKey` + `signCount` y persiste `(user_id, credential_id, public_key, sign_count)`.

**Ceremonia de autenticación**: ① RP envía challenge nuevo + `allowCredentials` → ② `navigator.credentials.get()` → ③ el authenticator firma `authenticatorData ‖ SHA-256(clientDataJSON)` con la privada → ④ el RP verifica origen, challenge no reutilizado, `rpIdHash`, flags UP/UV, `signCount` creciente, y la **firma con la pública guardada**. **Anti-phishing estructural**: es el *browser* quien comprueba el origen — un dominio parecido es rechazado por el navegador, no por el usuario. Recuperación: registrar ≥2 authenticators + códigos de respaldo/magic link; no hay migración limpia entre vendors (solo puente QR CTAP2 hybrid).

**Reset de password seguro** (patrón OWASP): mensaje idéntico si el email existe o no → token firmado de un solo uso (`jti` + `exp` 1h, revocar tras uso) → enlace por email sin datos sensibles → verificar firma/exp/jti → política de password + chequeo de brechas (HaveIBeenPwned) → hash Argon2id/bcrypt (cost ≥12) → rate limit en el endpoint.

### B.3 PostgreSQL en profundidad

**Ejecución de una query**: **Parser** (sintaxis → parse tree) → **Planner** (genera planes candidatos, estima costos con estadísticas de `pg_statistic`, elige el más barato) → **Executor**. Diagnosticar con `EXPLAIN ANALYZE`. Tipos de scan: **Index Scan** (selectividad ≤10-20%), **Bitmap Index Scan** (10-20%+ de la tabla: bitmap de tuplas + fetch en lote), **Sequential Scan** (tablas chicas o baja selectividad). Índices usados solo si el patrón es *sargable* (`=`, rangos, `LIKE 'abc%'`).

**MVCC**: cada fila lleva `xmin` (transacción que la creó) y `xmax` (que la eliminó); las lecturas usan snapshots y no bloquean escrituras.

| Nivel | Dirty read | Non-repeatable | Phantom | Serialización |
| --- | --- | --- | --- | --- |
| READ COMMITTED (default) | previene | permite | permite | — |
| REPEATABLE READ | previene | previene | previene | anomaly posible* |
| SERIALIZABLE | previene | previene | previene | detecta y aborta |

*En REPEATABLE READ la anomaly de serialización (dos transacciones leen "2 médicos de guardia", cada una apaga uno distinto → 0) solo la atrapa SERIALIZABLE — y **el cliente debe reintentar la transacción completa** (no solo el UPDATE) tras un serialization failure.

**Locks y deadlocks**: row locks automáticos en UPDATE/DELETE/`FOR UPDATE`; advisory locks (`pg_advisory_xact_lock(12345)`) para locks a nivel de app. Deadlock: T1 tiene A espera B, T2 tiene B espera A → PG aborta una. Prevención: orden consistente de adquisición + `lock_timeout` (default 0 = esperar forever).

**VACUUM** (consecuencia del MVCC): UPDATE crea versión nueva y DELETE marca dead tuples → la tabla crece y los XID pueden hacer wraparound (~2 mil millones de transacciones). `VACUUM` recupera espacio sin bloquear; `VACUUM FULL` reescribe la tabla (lock exclusivo). autovacuum: `autovacuum_vacuum_scale_factor` (default 0.2 = 20% de filas cambiadas dispara), monitorear con `pg_stat_user_tables`. PostgreSQL 19: autovacuum paralelo.

**Transacción y WAL**: BEGIN asigna XID + snapshot → cada operación escribe en el **WAL** (write-ahead log, segmentos de 16MB) y adquiere locks → **COMMIT = fsync del WAL** (la durabilidad real pasa por ahí) → ROLLBACK marca las entradas como abortadas.

**Replicación**: streaming (replica aplica el WAL en orden de commit, latencia ~100ms-1s) vs lógica (publica/suscribe tablas específicas; permite replicación cross-version → migraciones y upgrades).

**PITR (Point-in-Time Recovery)**: `pg_basebackup` (copia física) + `restore_command` que recupera archivos WAL → el server arranca en recovery y aplica WAL hasta `recovery_target_time/xid/name` → `recovery_target_action=promote`. `max_slot_wal_keep_size` evita que el WAL retenido llene el disco.

### B.4 Colas, jobs y outbox

**Ciclo de vida de un job**: enqueue (`RPUSH` con job_id único) → pickup (`BLPOP` bloqueante) → **ACK/NACK**: fallo → re-enqueue con **backoff exponencial + jitter** (1s, 2s, 4s, 8s…) → tras 3-5 fallos → **DLQ** (inspección manual, nunca re-proceso automático).

**Idempotencia en workers** (los brokers garantizan *at-least-once*): ① operaciones idempotentes por diseño (`INSERT … ON CONFLICT DO NOTHING/DO UPDATE`) · ② `job_id` único verificado contra store · ③ `UNIQUE(job_id)` en la tabla de resultados — si el insert conflictúa, ya se procesó.

**Patrón Outbox paso a paso** (por qué falla lo ingenuo: publicar a la cola antes del commit pierde eventos si hay rollback; después del commit duplica):
1. Tabla `outbox (id, event_type, aggregate_id, payload JSONB, status)` **en la misma DB** que los datos de negocio.
2. En la **misma transacción ACID**: `INSERT INTO orders …` + `INSERT INTO outbox …` → un solo COMMIT garantiza consistencia.
3. **Relay** (worker): cada ~1s hace `SELECT … WHERE status='pending' LIMIT 10`, publica a Kafka/RabbitMQ y marca `sent` (con retry/backoff; tras el máximo → `failed`).
4. El consumer procesa de forma idempotente. Variante moderna: leer el **WAL con replicación lógica** (Debezium) en vez de polling. Trade-off: latencia del polling vs simplicidad de una sola BD.

**Webhooks entrantes (Stripe)**: POST → verificar `Stripe-Signature`: HMAC-SHA256 de `timestamp + raw_body` con el signing secret, **comparación en tiempo constante**, y rechazar si `|now − timestamp| > 5 min` (replay protection) + guardar IDs/timestamps procesados → responder **200 en ≤10s** (si no, Stripe re-intenta) → procesar la lógica (colas, no inline).

**Webhooks salientes**: tu endpoint falla → el emisor reintenta con backoff (Stripe: 1min, 5min, 15min, 1h, 4h, 8h, 24h; tras 3 días desiste). **Dedup del receptor con `event.id`**: `INSERT INTO processed_events (event_id) ON CONFLICT DO NOTHING` antes de ejecutar lógica crítica.

### B.5 Flujo de pagos (Stripe)

**Checkout con PaymentIntent**: ① `POST /v1/payment_intents` (amount, currency) → devuelve `client_secret` → ② el cliente confirma con Stripe.js (`confirmCardPayment`) — la tarjeta se tokeniza **en el cliente y nunca toca tu servidor** (PCI) → ③ server confirma el PaymentIntent (`status=succeeded` o `requires_action` para 3DS) → ④ **webhook `payment_intent.succeeded`** (verificar firma) → ⑤ fulfillment: marcar orden `paid` y entregar — **el fulfillment se dispara por webhook, no por la respuesta del confirm** (el usuario puede cerrar la pestaña) → ⑥ `Idempotency-Key` en todas las llamadas (Stripe guarda la respuesta; reintentos devuelven lo mismo; nunca reutilizar keys entre operaciones distintas).

**Suscripciones — estados**: `trialing` → `active` · `incomplete` (pago inicial pendiente, 23h) → `incomplete_expired` · `past_due` (última factura fallida) → `unpaid` (Stripe dejó de reintentar) → `canceled` (terminal).

- **Dunning**: Smart Retries de Stripe ordenan los reintentos por probabilidad de éxito; configuras el final: cancel / marcar unpaid / mantener past_due.
- **Proration**: cambiar de $10/mes a $20 el día 15 → Stripe credita el no usado ($3.33) y factura $16.67; `proration_behavior`: `create_proration_immediately | create_proration_at_period_end | none`.

### B.6 Rate limiting y caché de backend

**Token bucket vs sliding window (scripts Lua atómicos en Redis)**:

| Característica | Token bucket | Sliding window |
| --- | --- | --- |
| Burst | ✅ alto (acumula tokens) | ⚠️ medio |
| Precisión de borde | ❌ | ✅ sin boundary bursts |
| Estado | O(1) | O(N) (un entry por request) |
| Caso | API general | precisión de ventana |

Token bucket: capacidad N, relleno a tasa constante, cada request consume 1; el Lua actualiza `tokens = min(limit, tokens + elapsed × rate)` y decrementa de forma atómica. Sliding window: `ZSET` de timestamps → `ZREMRANGEBYSCORE -inf now-window` → `ZCARD` < limit → `ZADD` + `EXPIRE`.

**Cache-aside con protección de stampede**: ① `GET cache:key` → HIT: devolver (~0.1ms vs ~10ms de DB) · ② MISS: **single-flight lock** (`SET NX PX` con TTL ~500ms) — solo el ganador consulta la DB; el resto espera y re-checkea (sin lock, N lectores concurrentes golpean la DB = thundering herd) · ③ poblar caché + `EXPIRE` + liberar lock · ④ **write path**: `DEL cache:key` tras escribir (invalidar, no reescribir). Invalidación por eventos con outbox: commit escribe evento → relay lo publica → cada servicio borra su caché local (consistencia sin transacciones distribuidas).

| Enfoque anti-stampede | Ventaja | Desventaja |
| --- | --- | --- |
| Mutex en proceso | simple | no distribuido |
| **Single-flight Redis Lua** (recomendado) | atómico y distribuido | gestión del script |
| Semáforo contado | permite paralelismo | complejo |
| Cache warming | elimina el stampede | requiere predicción |

### B.7 Tabla rápida de latencias (p95 típicos)

| Componente | Latencia | Herramienta |
| --- | --- | --- |
| DNS | 10-100ms | `dig`, browser timing |
| TCP handshake | 20-100ms | `tcpdump` |
| TLS handshake | 50-200ms | `openssl s_client` |
| Load balancer | 1-10ms | APM |
| Reverse proxy | 1-3ms | logs de nginx |
| App + middleware | 10-100ms | APM, `Server-Timing` |
| Query DB | 5-500ms | `EXPLAIN ANALYZE` |
| Read Redis | 0.5-2ms | `redis-cli` |
| Round-trip total WAN | 100-2000ms | `curl -w`, Web Vitals |

---

## PARTE C — FLUJOS FULLSTACK END-TO-END

### C.1 Registro/Login fullstack (paso a paso)

1. **Validación cliente (Zod)**: schema `RegisterSchema` valida email, longitud de password, coincidencia de campos antes de enviar.
2. **Server Action / POST**: el servidor **re-valida** con `schema.safeParse()` — nunca confiar en el cliente.
3. **Rate limiting**: ventana deslizante (ej. 5 intentos/min por IP+email) con Redis distribuido; el error devuelve countdown para el UX.
4. **Anti-bot**: Cloudflare Turnstile — widget en el form, verificación server-side vía API `siteverify` (condicional a `TURNSTILE_SECRET_KEY`).
5. **Chequeo de usuario existente**: error **genérico** ("credenciales incorrectas") para prevenir enumeración de usuarios.
6. **Hash de password**: bcrypt (cost 10) o **Argon2id**, siempre server-side. Nunca texto plano.
7. **Creación de usuario**: `emailVerified: null`, email lowercase, token de verificación UUID con expiración de 1 hora.
8. **Email transaccional**: Resend/SendGrid con enlace `?token=` que marca `emailVerified = true`.
9. **Sesión**: JWT en cookies `httpOnly, Secure, SameSite=Lax`, auto-refresh (NextAuth/Auth.js).
10. **Errores campo por campo**: los fallos de Zod se mapean a campos específicos en el UI; el server nunca filtra info sensible.
11. **Protecciones transversales**: enumeración de usuarios (errores idénticos), **timing attacks** (tiempo de respuesta constante en login fallido, cost fijo de hash), CSRF (built-in en Server Actions), pepper opcional.

### C.2 Subida de archivos end-to-end

1. Cliente pide **pre-signed URL** a `/upload/request` (auth + validación Zod de tipo/tamaño) — URL expira en ~5 min.
2. Validación previa en cliente de `file.type` y `file.size` (falla rápido sin gastar la URL).
3. **PUT directo a S3/R2** desde el navegador — los bytes nunca pasan por tu servidor. `Content-Type` fijado en la firma.
4. **Confirmación**: POST `/upload/complete` con `fileId` → el server verifica que el objeto existe, **sniffea el MIME real de los primeros 4KB** (detecta mentiras del cliente), re-valida tamaño, marca `ready`.
5. **Cola asíncrona**: mensaje a BullMQ → worker con **Sharp** genera variantes (150/400/800/1200/1920px) en WebP/AVIF.
6. **Metadata en DB**: URLs de variantes, tamaño final, formatos.
7. **CDN delivery**: variantes cacheadas por separado; `getAvatarUrl(file, size?)` construye URLs públicas.
8. **Lifecycle**: reglas de S3/R2 borran objetos viejos (30/90 días); se elimina el avatar anterior al subir uno nuevo.
9. **Fallos**: retry del PUT (403/404/size); **objetos huérfanos** (pending sin confirmar) se limpian con cron.

### C.3 Tiempo real end-to-end

**WebSockets**: ① handshake HTTP con `Upgrade: websocket` → `101 Switching Protocols`; ② auth del token en el handshake (fallo = cierre inmediato; éxito = conexión a room por userId); ③ **heartbeats** cada 20-30s (sin respuesta en 1-2s → cierre + reconexión); ④ reconexión exponencial **con jitter** `T = random(0, min(Tmax, base × 2^attempt))` (evita thundering herd); ⑤ orden de mensajes con secuencias o Redis Streams; ⑥ **scaling**: backplane Redis pub/sub (`live:roomId`) — cada instancia recibe y reenvía a sus conexiones locales; sticky sessions solo si no hay backplane.

**SSE**: GET con `Accept: text/event-stream`, reconexión automática del navegador (`retry: 1000` del server), unidireccional. En Next.js requiere `dynamic = 'force-dynamic'` + `runtime = 'nodejs'`; en serverless lo limita el timeout máximo. Text-only, sin headers custom, sin binarios.

| Aspecto | Polling | SSE | WebSockets |
| --- | --- | --- | --- |
| Dirección | cliente jala | server empuja | bidireccional |
| Reconexión | n/a | built-in | la construyes tú |
| Proxy/firewall | excelente | muy bueno | bueno (a veces bloqueado) |
| Binarios | sí | no | sí |
| Complejidad | mínima | baja | alta |

Elección: **SSE** → notificaciones, dashboards, feeds, LLM streaming · **WebSockets** → chat, colaboración, juegos · **Polling** → actualizaciones raras, máxima compatibilidad.

### C.4 Manejo de errores end-to-end

- **Formato RFC 9457 (`application/problem+json`)**: `type` (URI de documentación), `title`, `status`, `detail`, `instance` (correlation ID) + extensiones: `invalid-params[]` para 422 multi-campo, `retryable` + `retry_after`.
- **Error boundaries React**: fallback recibe `{ error, componentStack, resetError }`; no capturan errores en event handlers, código async, ni SSR. React 19+: `onUncaughtError/onCaughtError/onRecoverableError` globales integrables con Sentry.
- **Optimistic UI**: actualizar al instante, rollback si falla (`useOptimistic` o TanStack Query). Retry del cliente con backoff exponencial + full jitter; respeta `retry_after` si viene.
- **Qué mostrar vs loggear**: al usuario mensajes genéricos (nunca stack traces); en logs JSON estructurado con request UUID, userId, contexto.
- **Sentry + source maps**: build con `sourcemap: true` → plugin sube `.map` a Sentry → se eliminan del bundle público (~4x menos peso) → stack traces legibles en producción. Breadcrumbs (clicks, API calls previas) aceleran el debugging. Alertas por umbral (ej. >5% errores/hora → Slack/PagerDuty).

### C.5 Listados: paginación, filtros y búsqueda

**Keyset/cursor paso a paso**: ① cada página retorna `nextCursor` = base64url de `{ id, createdAt }` del último item (+ versión `v`, fingerprint de la query `q`, expiración `exp`); ② el cliente lo envía "tal cual" en `after`; ③ el server lo decodifica y rechaza si el fingerprint no coincide con la request actual; ④ query:

```sql
SELECT * FROM articles
WHERE (created_at, id) < ('2025-01-15T10:30:00Z', 'art_109')
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

Con índice compuesto `(created_at, id)` **cada página cuesta lo mismo que la primera**. `OFFSET 100000` lee y descarta 100k filas (O(n)) y los inserts desplazan los límites (duplicados u omitidos).

**Filtros seguros**: whitelist de columnas para `orderBy`/`where` (nunca input del usuario directo a la BD), operadores parametrizados (`ilike`, `eq`, `gt`, `lt`), dirección de orden validada.

**Búsqueda full-text**: empieza con Postgres `tsvector` (`to_tsvector('spanish', title) @@ to_tsquery(...)`) — gratis y decente en español. Migra a **Typesense/Meilisearch** cuando necesites ranking complejo, tolerancia a typos, faceting en tiempo real o >10K filas; a **Algolia** si quieres hosted + UI prebuilt y el presupuesto alcanza.

### C.6 i18n y feature flags en runtime

**Resolución de locale** (orden de prioridad): **cookie → Accept-Language (con q-values) → geo-IP (header X-Country) → default**. Routing `/es/`, `/en/` con segmento `[[lang]]`. Traducciones con **lazy loading por namespace** (`common` en root loader, namespaces por ruta).

**Feature flags**: evaluación **server** (Server Components/API, no exponen secretos) vs **client** (inyectadas en HTML o fetch al montar). Targeting por condiciones (plan, país). **Kill switch** global para apagar features en emergencia. Limpieza: flags sin uso tras 2-3 releases se marcan `deprecated` y se remueven (tabla con `last_used_at`/`expires_at`). Herramientas: LaunchDarkly (SaaS), Unleash/Flagsmith (open source), o tabla en DB + endpoint para equipos chicos.

### C.7 Analytics y tracking fullstack

- **Pipeline**: evento en cliente (SDK) → POST a `/api/analytics/events` (valida headers de dominio) → warehouse (Postgres/BigQuery) con esquema: `event_name, timestamp, url, referrer, country, device, consent_status`.
- **Cookieless**: Plausible (sin cookies; hash diario de salt+domain+IP+UA que caduca en 24h; EU-friendly), Fathom (sin cookies ni perfiles), Umami (self-hosted).
- **GA4 + Consent Mode**: Basic bloquea tags hasta el consentimiento (pierde datos); Advanced envía pings cookieless anónimos siempre y modela el comportamiento de no-consentidos (requiere ≥1K eventos/día para que el modeling funcione). Reality check: el modeling no es mágico — sitios chicos siguen con reportes incompletos.
- **Server-side**: GA4 Measurement Protocol (`/mp/collect?measurement_id=…&api_secret=…`) con `client_id`, `events[]` y campos de consent.

**Hilos transversales de todos los flujos**: validación dual (cliente + servidor) · rate limiting distribuido · errores RFC 9457 · escalabilidad desde el diseño (keyset, backplane Redis) · privacy by design.

---
