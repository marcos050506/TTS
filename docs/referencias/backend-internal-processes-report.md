# Informe Técnico: Procesos Internos del Backend (2025-2026)

*Documentación densa y paso a paso de los procesos críticos en sistemas backend modernos, con fuentes y URLs verificadas.*

---

## 1. Ciclo de vida completo de una petición HTTP

Secuencia completa desde que el usuario escribe la URL hasta la respuesta, incluyendo cada tramo de latencia y dónde medir.

### Secuencia numerada paso a paso:

1. **DNS Resolution** (10-100ms)
   - Browser checks local DNS cache
   - OS resolver queries configured DNS servers
   - DNS hierarchy recursive lookup
   - Final IP returned and cached with TTL
   - *Cache hit: ~1ms | Public DNS (8.8.8.8): 20-100ms | First-time: 50-200ms*
   - **Fuente**: https://howhttpworks.com/guides/request-lifecycle.md

2. **TCP/TLS Handshake** (50-200ms)
   - **TCP 3-way handshake**: SYN → SYN-ACK → ACK
   - **TLS 1.3 handshake** (HTTPS):
     - Client Hello: cipher suites, random value, SNI
     - Server Hello: selected cipher, certificate, key exchange
     - Key exchange: both derive shared encryption keys
     - Finished: handshake completion
   - *Typical RTT costs: one round-trip minimum; geographic distance dominates*
   - **Fuente**: https://howhttpworks.com/guides/request-lifecycle.md

3. **CDN Edge** (0-50ms if cached)
   - If content is at edge cache, request served locally
   - Otherwise, forward to origin; adds hop latency
   - **Latencia**: ~5-50ms para edge hit, +30-100ms para origin forward

4. **Load Balancer** (1-10ms)
   - Health check of backend instances
   - Route request to available instance (round-robin, least-connections, IP hash)
   - **Latencia**: ~1-5ms para LB en mismo datacenter

5. **Reverse Proxy** (nginx/traefik) (1-10ms)
   - TLS termination (if not already terminated at LB)
   - Header manipulation, routing, middleware
   - **Latencia**: ~1-3ms para procesamiento simple

6. **App Server** (10-100ms)
   - Request parsing and routing
   - Middleware pipeline execution (ordered)
   - Authentication/authorization checks
   - **Latencia**: depende de la complejidad de middlewares

7. **Middleware Pipeline** (orden definido)
   - Typical order: request ID → CORS → rate limiting → auth → body parsing → logging → handler
   - Cada middleware puede añadir 1-10ms; el orden importa para cortocircuitos (ej. auth antes que body parsing)
   - **Fuente**: https://doc.traefik.io/traefik/reference/routing-configuration/tcp/middlewares/overview/

8. **Handler** (10-100ms)
   - Business logic execution
   - ORM call (ver siguiente sección)
   - **Latencia**: depende de la complejidad de la lógica

9. **ORM → DB** (1-50ms)
   - Prepared statement generation
   - Connection pool checkout
   - Query transmission

10. **Database** (1-500ms, típicamente 10-50ms para queries simples)
    - Parser → Planner → Executor (PostgreSQL)
    - Index scan, sequential scan, index join
    - **Latencia**: query simple ~5-20ms; query complejo con joins ~50-500ms

11. **Serialization** (1-10ms)
    - Convertir resultado a JSON/binary
    - Evitar fugas de datos; aplicar campos sensibles

12. **Response Headers** (incluye caching headers)
    - `Cache-Control: max-age=300, public`
    - `ETag: "33a64df551425fcc55e4d42a148795d9f25f89d4"`
    - `Last-Modified: Fri, 18 Jan 2026 10:30:00 GMT`
    - `Content-Type: application/json`

13. **Connection Management**
    - HTTP/1.1 Keep-Alive: reutiliza conexión TCP
    - HTTP/2 Multiplexing: múltiples requests sobre una conexión
    - HTTP/3 (QUIC): conexión sobre UDP, handshake 0-RTT

### Dónde se añade latencia y cómo medir cada tramo:

| Tramo | Herramienta de medición | Rangos típicos |
|-------|------------------------|----------------|
| DNS | `dig`, `nslookup`, browser `performance.now()` DNS timing | 1-200ms |
| TCP | `tcpdump`, browser `connect` timing | 10-100ms |
| TLS | `openssl s_client`, browser TLS timing | 50-200ms |
| Server processing | `curl -w`, browser `Server-Timing` header, APM (Datadog, New Relic) | 10-1000ms |
| DB query | `EXPLAIN ANALYZE`, `pg_stat_statements` | 5-500ms |
| **Total round-trip** | `curl -w '%{time_total}'`, Web Vitals, `performance.timing` | 100-2000ms |

**Fuentes completas**:
- https://howhttpworks.com/guides/request-lifecycle.md
- https://enterno.io/en/articles/http-request-lifecycle
- https://backendroadmap.com/backend/01-request-response-fundamentals/00-system-overview-and-request-flow

---

## 2. Proceso de autenticación paso a paso

### 2A. OAuth2 Authorization Code + PKCE completo

Secuencia numerada de requests:

1. **Client generates PKCE values**:
   - `code_verifier`: random string 43-128 chars from unreserved URL characters
   - `code_challenge = base64url(sha256(code_verifier))`
   - `code_challenge_method = "S256"` (required by RFC 9700)
   - *Ejemplo*: code_verifier = `dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk`, code_challenge = `E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM`
   - **Fuente**: https://lleg.dev/guides/oauth2-authorization-code-pkce

2. **Client redirects browser to authorization endpoint**:
   - `GET /authorize?response_type=code&client_id=abc123&redirect_uri=https://app.example.com/callback&scope=calendar.read&state=xyz789&code_challenge=E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM&code_challenge_method=S256`

3. **User authenticates and grants consent**:
   - Authorization server login screen
   - User approves requested scopes
   - **Fuente**: https://flaviocopes.com/how-oauth-works/

4. **Authorization server redirects back to client**:
   - `GET /callback?code=AUTHORIZATION_CODE&state=xyz789`
   - Si el usuario deniega: `?error=access_denied&state=xyz789`
   - El `code` es un valor corto-lived, single-use

5. **Client exchanges code for token** (server-to-server, browser never sees):
   - `POST /token`
   - Body: `grant_type=authorization_code`, `code=AUTHORIZATION_CODE`, `redirect_uri=https://app.example.com/callback`, `client_id=abc123`, `code_verifier=dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk`
   - **RFC 7636**: el servidor recomputa hash del verifier y lo compara contra el challenge del step 2; mismatch → reject

6. **Successful token response**:
   - JSON: `access_token`, `token_type=Bearer`, `expires_in` (typical 15m), `refresh_token`
   - *RFC 9700 (2025)*: refresh token rotation es el patrón más común; cada uso emite un refresh token nuevo y invalida el viejo

7. **Client calls resource server with access token**:
   - `GET /resource` con `Authorization: Bearer <access_token>`
   - El token va en header HTTP, nunca en query string

8. **Client creates local session**:
   - Server sets session cookie (HttpOnly, Secure, SameSite=Strict/Lax)
   - No tokens en el frontend a menos que arquitectura BFF

**Errores OAuth** (RFC 6749 Section 5.2):
- `invalid_request`: parámetro requerido faltante/malformado
- `invalid_client`: autenticación del cliente falló
- `invalid_grant`: código o refresh token inválido/exp revocado
- `unauthorized_client`: este cliente no puede usar este grant type
- `unsupported_grant_type`: servidor no soporta el grant_type enviado
- `invalid_scope`: scope inválido o exceeds lo otorgado

**Fuentes**: https://lleg.dev/guides/oauth2-authorization-code-pkce, https://flaviocopes.com/how-oauth-works/, https://www.rfc-editor.org/rfc/rfc9700.html

### 2B. Flujo de sesión (login → cookie → middleware → refresh token → logout)

1. **Login**: OAuth flow completo (steps 1-7 arriba)
2. **Cookie set by server**:
   - `Set-Cookie: session=BASE64_ENCODED_SESSION_ID; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=86400`
   - El session ID es un UUID v4 aleatorio, almacenado en servidor (Redis, DB)
   - El frontend nunca ve el access token en arquitectura BFF

3. **Middleware de verificación en cada request**:
   - Leer cookie `session`
   - Validar session ID contra store servidor
   - Adjuntar user context a `req.user`
   - Rotar session ID en cada request exitoso (prevenir session fixation)

4. **Refresh token flow**:
   - Cuándo: access token expirado (typical 15-30min)
   - `POST /token` con `grant_type=refresh_token` y `refresh_token`
   - **RFC 9700 refresh token rotation**: servidor emite nuevo refresh_token y invalida el viejo
   - Si ambos (legítimo + atacante) intentan usar el mismo refresh token invaligado, el servidor revoca la cadena completa
   - *Patrón recomendado*: almacenar refresh_token en servidor seguro (no en frontend)

5. **Logout / revocación**:
   - `POST /revoke` con el refresh_token
   - Token invalidado inmediatamente en authorization server
   - Cookie session destruido con `Set-Cookie: session=; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT`

**Fuentes**: https://flaviocopes.com/how-oauth-works/, https://lleg.dev/guides/oauth2-authorization-code-pkce, https://www.rfc-editor.org/rfc/rfc9700.html

### 2C. Verificación JWT (firma, exp, audience)

- **Structure**: Header.Payload.Signature (JWS)
- **Verification steps**:
  1. **Signature verification**: using the signing key (RS256, ES256 typical); `signature = HMAC_or_signature(header_b64 + "." + payload_b64, key)`
  2. **exp (expiration time)**: must be `current_time <= exp`; typical 15min-24h
  3. **aud (audience)**: must match the client ID; `aud in token must equal expected client_id`
  4. **iss (issuer)**: must match authorization server URL
  5. **nbf (not before)**: current time must be `>= nbf`
  6. **iat (issued at)**: token creation timestamp
- **Biblioteca recomendada**: usar libs maintainadas (jwt-go, python-jose, node-jwt-verifier) en lugar de hand-roll
- **No confíes en el payload para autorización crítica sin verification**

**Fuente**: https://flaviocopes.com/how-oauth-works/, https://www.rfc-editor.org/rfc/rfc7519.html

### 2D. Passkeys / WebAuthn flujo completo

#### Registration ceremony (navigator.credentials.create()):

1. **RP generates PublicKeyCredentialCreationOptions**:
   - `challenge`: one-time binary, must be transmitted as Base64URL
   - `rp`: `{id: "example.com", name: "Example Corp"}`
   - `user`: `{id: BASE64URL, name: "[email protected]", displayName: "Alice"}`
   - `pubKeyCredParams`: acceptable algorithms (e.g., `-7` ES256, `-257` RSA-PSS`)
   - `timeout`: typical 60000ms
   - `authenticatorSelection`: `{residentKey: "required", userVerification: "preferred"}`
   - `attestation`: `"none"` (typical) o `"direct"` para regulated contexts

2. **Front end decodes Base64URL → ArrayBuffer** and calls `navigator.credentials.create({publicKey: options})`

3. **Browser + Authenticator**:
   - Browser verifies `rp.id` matches current origin (exact string)
   - Assembles `clientDataJSON` (challenge, origin, type)
   - Authenticator via CTAP2 verifies user presence/verification (UP/UV)
   - Authenticator generates new key pair (private key never leaves authenticator)
   - Produces `attestationObject` (authenticator data + attestation signature)

4. **Front end POSTs result to RP**:
   - `id`: credential ID (Base64URL)
   - `rawId`: credential ID raw
   - `type`: `"public-key"`
   - `response`: `{clientDataJSON, attestationObject, transports}`

5. **RP verifies and persists**:
   - Parse `clientDataJSON`; verify `type` = `"webauthn.create"`
   - Verify `challenge` matches issued challenge byte-for-byte
   - Verify `origin` matches RP's allowed origins (exact string)
   - Parse `attestationObject`; extract `credentialPublicKey`, `credentialId`, `signCount`
   - Store: `(user_id, credential_id, public_key_cose, sign_count, transports, created_at)`
   - **Never store**: private key (never transmitted)

**Fuentes**: https://authn.tech/en/webauthn/flows.html, https://www.alekseialeinikov.com/en/blog/topics/security/passkeys-vs-passwords-webauthn-how-it-works-2026

#### Authentication ceremony (navigator.credentials.get()):

1. **RP generates PublicKeyCredentialRequestOptions**:
   - `challenge`: new one-time binary
   - `rpId`: relying party ID (domain, no scheme/port); e.g., `"example.com"`
   - `allowCredentials`: optional list of credential IDs already registered by user
   - `userVerification`: `"preferred"` or `"required"`

2. **Front end calls `navigator.credentials.get({publicKey: options})`**:
   - Browser verifies origin again
   - Prompts user to select/verify authenticator (fingerprint, face, PIN, etc.)
   - For username-less login: `allowCredentials` empty, RP provides only `challenge` and `rpId`

3. **Authenticator**:
   - Locates private key (via `allowCredentials` or discoverable/resident credential)
   - Verifies UP (presence) and/or UV (verification) as configured
   - Signs `authenticatorData ‖ SHA-256(clientDataJSON)` with private key
   - Returns `signature`, `userHandle` (optional)

4. **Front end POSTs assertion to RP**:
   - `id`: credential ID
   - `rawId`: raw credential ID
   - `type`: `"public-key"`
   - `response`: `{clientDataJSON, authenticatorData, signature, userHandle}`

5. **RP verifies**:
   - Parse `clientDataJSON`; verify `type` = `"webauthn.get"`
   - Verify `challenge` matches issued challenge (byte-for-byte, not reused)
   - Verify `origin` matches RP's allowed origins (exact string)
   - Verify `rpIdHash`: first 32 bytes of `authenticatorData` = `SHA-256(rpId)`
   - Verify flags: `UP` flag = 1; if MFA required, `UV` flag = 1
   - Compare `signCount` with stored value; new value should be larger (except synced passkeys report 0)
   - **Signature verification**: using stored public key, verify `signature` against `authenticatorData ‖ SHA-256(clientDataJSON)`
   - On success: log user in; update `signCount` in storage

**Anti-phishing property**: the client (browser), not the user, checks that the origin requesting the assertion matches the origin the credential was registered to. A look-alike phishing domain will be refused by the browser.

**Fuentes**: https://authn.tech/en/webauthn/flows.html, https://www.alekseialeinikov.com/en/blog/topics/security/passkeys-vs-passwords-webauthn-how-it-works-2026

#### Account recovery design (critical, often skipped):

- Register **more than one** authenticator per user (phone + backup security key, or two synced devices)
- Keep fallback path: email magic link, backup codes generated at enrollment, human-verified support flow
- Decide whether downgrade to password/OTP fallback is allowed; gate behind extra friction (reCAPTCHA score trigger)
- **No cross-vendor migration cleanly works yet**: a passkey created in iCloud Keychain doesn't appear in Google Password Manager; bridge is FIDO2 CTAP2 hybrid transport via QR code

**Fuente**: https://www.alekseialeinikov.com/en/blog/topics/security/passkeys-vs-passwords-webauthn-how-it-works-2026

### 2E. Flujo de reset de password seguro

1. **User requests password reset** → provides email/username
2. **Server checks if account exists** (but doesn't reveal if email is registered - same error message for "email not found" vs "wrong password")
3. **Server generates reset token**:
   - JWT or opaque token signed with server secret
   - `exp` short-lived (typical 1h)
   - `jti` (JWT ID) for single-use
4. **Server sends reset link** via email:
   - `https://app.example.com/reset-password?token=RESET_TOKEN`
   - Email contains no sensitive info in URL params (or uses signed URL)
5. **User clicks link** → frontend sends reset token to server
6. **Server verifies token**:
   - Signature verification
   - `exp` check (not expired)
   - `jti` check (not used before - revoke after use)
7. **User sets new password**:
   - Password policy validation (strength, no breached passwords via HaveIBeenPwned)
   - Hash with Argon2id or bcrypt (cost factor ≥ 12)
8. **Server invalidates old token** and optionally sends confirmation email

**Security considerations**:
- Rate limiting en el endpoint de reset
- One-time use only tokens
- HTTPS only
- No token in URL logs (use POST body or signed redirect)
- Password breach check against known compromised passwords

**Fuente**: implementación estándar; patrón OWASP recomendado

---

## 3. Procesos de base de datos en profundidad

### 3A. Cómo PostgreSQL ejecuta una query (parser → planner → executor)

Secuencia paso a paso:

1. **Parser**: valida sintaxis, convierte query en árbol de análisis (parse tree)
   - Reconoce keywords, estructura, tipos
   - Detecta errores de sintaxis temprano

2. **Planner/Optimizer**: genera planes de ejecución posibles
   - **Transforma** árbol de análisis en plan tree
   - **Estima costos**: uso de estadísticas (pg_statistic), cardinalidad, tamaño de resultado
   - **Selecciona plan ganador** basado en costo estimado

3. **Executor**: ejecuta el plan seleccionado
   - Abre relaciones, lee tuplas, aplica proyecciones/filtros
   - Retorna resultados al cliente

### EXPLAIN ANALYZE ejemplo:

```sql
EXPLAIN ANALYZE SELECT * FROM orders WHERE customer_id = 123 AND status = 'shipped';
```

Output típico:
```
Seq Scan on orders  (cost=0.00..1234.56 rows=56 width=72) (actual time=0.05..0.45 rows=56 loops=1)
  Filter: (customer_id = 123 AND status = 'shipped')
  Rows hit: 1000
  Actual time: 0.05..0.45 rows=56 loops=1
```

### Tipos de scans:

| Tipo | Cuándo usarse | Descripción |
|------|---------------|-------------|
| **Index Scan** | Selectividad alta (≤ 10-20%) | Usa índice B-tree para encontrar tuplas directamente |
| **Index Scan with Filter** | Index narrows down, then filter | Índice reduce candidates, luego filter en heap |
| **Bitmap Index Scan** | Many rows match (≥ 10-20% of table) | Crea bitmap de IDs de tupla, luego fetch en lote |
| **Sequential Scan** | Low selectivity or small tables | Lee todas las tuplas; costoso en tablas grandes |

### Cómo elige índices:

- **PostgreSQL cost model**: compara costo de index scan vs sequential scan
- **Factores**: número de filas esperadas, tamaño de página, profundidad del índice (height), pages_per_range
- **`pg_indexes`**, `pg_stat_user_indexes` para monitorear uso
- **`WHERE column = constant`** → Index Scan preferred
- **`WHERE column > constant AND column < constant2`** → Range Scan en índice
- **`WHERE column LIKE 'pattern%'`** → Index Scan si patrón es sargable

**Fuentes**: https://learn.database.tech/lessons/mvcc-and-isolation, https://devcenter.heroku.com/articles/postgresql-concurrency, https://vincentschmalbach.com/how-postgresql-transaction-isolation-levels-affect-your-code

### 3B. MVCC y niveles de aislamiento

**MVCC (Multi-Version Concurrency Control)**:
- Cada transacción tiene un XID (transaction ID) único
- Cada fila tiene `xmin` (transacción que la creó) y `xmax` (transacción que la eliminó/actualizó)
- Lecturas ven una **snapshot** consistente; no bloquean escrituras y viceversa

**Anomalies previstas/permitidas por nivel**:

| Nivel | Dirty Read | Non-repeatable Read | Phantom Read |
|-------|------------|---------------------|--------------|
| **READ COMMITTED** (default) | ✅ Previene | ❌ Permite | ❌ Permite |
| **REPEATABLE READ** | ✅ Previene | ✅ Previene | ✅ Previene |
| **SERIALIZABLE** | ✅ Previene | ✅ Previene | ✅ Previene + serialization anomalies detectadas |

**READ COMMITTED** (default de PostgreSQL):
- Cada `SELECT` ve una snapshot de rows committed antes de que esa query empezó
- Two transactions modifying same row: second ve value committed por la primera
- **Non-repeatable read**: mismo query en misma transaction puede retornar resultados diferentes
- **Phantom read**: repeating query retorna diferente set de rows por inserts/deletes de otra transaction
- **Dirty read**: previene (solo ve committed)

**REPEATABLE READ**:
- Transaction gets one stable snapshot al inicio
- Repeated queries ven los mismos datos; phantom reads previstos
- **Serialization anomaly**: ejemplo: dos transactions leen 2 doctors on call, cada una apaga un doctor diferente; ambas commiten, dejando 0 doctors on call
- Si transaction intenta actualizar fila que cambió después de su snapshot → abort con serialization failure

**SERIALIZABLE**:
- Snapshot consistente + detección de conflictos que producirían anomalías de serialización
- PostgreSQL asegura que transactions commitadas tengan mismo efecto que si corrieran una a una
- Si concurrent transactions no pueden commitar bajo esa regla, PostgreSQL aborta uno y reporta error
- **Cliente debe retry la whole transaction** (no solo el UPDATE final) para obtener nueva snapshot

**Cómo setear niveles**:

```sql
-- Por sesión:
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;

-- Por transacción:
BEGIN;
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
-- read/write
COMMIT;

-- Ver nivel activo:
SHOW transaction_isolation;
```

**Fuentes**: https://devcenter.heroku.com/articles/postgresql-concurrency, https://www.vincentschmalbach.com/how-postgresql-transaction-isolation-levels-affect-your-code, https://learn.database.tech/lessons/mvcc-and-isolation

### 3C. Deadlocks y locks

**Row-level locks**:
- Adquiridos automáticamente en `UPDATE`, `DELETE`, `SELECT ... FOR UPDATE`
- Modo: `RowShare` → `RowExclusive` → `RowShareUpdateExclusive` etc.
- Conflito: dos transactions intentando UPDATE misma fila → una espera a la otra

**Advisory locks** (application-level):
- `SELECT pg_advisory_xact_lock(12345)` - lock que vive hasta COMMIT/ROLLBACK
- `SELECT pg_advisory_lock(12345)` - lock persistente (requiere release explícito)
- Útil para lock a nivel de aplicación (no row-level)

**Deadlocks**:
- Cenario: T1 hold lock A, waiting lock B; T2 hold lock B, waiting lock A
- PostgreSQL detecta deadlock y aborta una transaction (elige la de menor costo)
- **Prevención**: 
  - Adquirir locks en orden consistente
  - Usar `SELECT ... FOR UPDATE` con cuidado
  - Setear `lock_timeout` (ej., 1000ms) en lugar de esperar indefinidamente
  - `SHOW lock_timeout;` → default 0 (wait forever)

**Fuente**: https://devcenter.heroku.com/articles/postgresql-concurrency, https://blog.rajpoot.dev/posts/postgresql/postgresql-locks-2026/

### 3D. VACUUM y autovacuum

**Por qué VACUUM es necesario** (consecuencia de MVCC):
- `UPDATE` no sobrescribe fila; crea nueva versión (nueva fila con nuevo `xmin`)
- `DELETE` marca fila como dead, no la remueve físicamente
- Con el tiempo, acumulan "dead tuples" (filas obsoletas)
- **Consecuencias**: tabla crece sin control, queries lentas por escanear dead tuples, wraparound de transaction IDs (después de ~2 mil millones de transacciones, los XID envuelven y todas las filas parecen del "futuro")

**VACUUM**:
- Escanea tabla, marca dead tuples, recupera espacio
- Two types:
  - `VACUUM`: recurre espacio, actualiza estadísticas, pero no bloquea escritura
  - `VACUUM FULL`: reescribe tabla completa, requiere lock exclusivo, más costoso

**autovacuum** (activado por defecto):
- Daemon que ejecuta VACUUM automáticamente basándose en thresholds
- Parámetros clave:
  - `autovacuum_vacuum_scale_factor` (default 0.2 = 20% de filas modificadas)
  - `autovacuum_vacuum_threshold` (default 50 filas + scale_factor*paginas)
  - `autovacuum_analyze_scale_factor` (default 0.025)
  - `autovacuum_max_workers` (default 3)
- **Cómo monitorear**: `pg_stat_user_tables` (tuples_hot_updated, tuples_dead, vacuums, vacuums_needed)
- **PostgreSQL 19** (nov 2026): autovacuum paralelo y observable

**Fuentes**: https://www.postgresql.org/docs/current/routine-vacuuming.html, https://medium.com/@jramcloud1/mastering-autovacuum-and-vacuum-in-postgresql-the-complete-guide-for-dbas-fba18c2b2477

### 3E. Replicación (streaming, WAL)

**WAL (Write-Ahead Log)**:
- Todo cambio se registra en WAL *antes* de aplicarse a data files
- Garantiza durabilidad: si falla energía, puede replay WAL para recuperar
- Estructura: segmentos de archivo, cada uno 16MB (configurable)
- `wal_level` configuración: `minimal`, `replica`, `logical`
- `max_wal_size`: tamaño máximo de WAL antes de checkpoint forzado

**Replicación streaming**:
- Replica(s) conectan al primary y solicitan cambios WAL en tiempo real
- **Architecture**: primary → wal sender process → replication worker en replica
- **Latencia típica**: 100ms-1s dependiendo de carga y red
- **Sincronización**: replica aplica cambios en orden de commit (preserva ordering)

**Replicación lógica** (logical replication):
- Publica tablas/databases específicas en primary
- Replica suscribe y transforma cambios en mensajes (INSERT/UPDATE/DELETE)
- Permite replicación cross-version (ej., PostgreSQL 13 → 15)
- Usado para: migraciones, HA, analytics offload

**Fuente**: https://www.postgresql.org/docs/current/wal.html, https://www.postgresql.org/docs/current/routine-vacuuming.html

### 3F. Proceso de transacción (BEGIN → locks → COMMIT/WAL flush)

```
1. BEGIN (o BEGIN TRANSACTION)
   - Asigna nuevo XID transacción
   - Inicia snapshot según nivel de aislamiento

2. Operations (READ/WRITE)
   - Cada UPDATE/INSERT/DELETE registra operación en WAL
   - Adquiere locks en filas afectadas
   - Versiones nuevas de filas creadas (MVCC)

3. COMMIT:
   - WAL flush: todos los cambios del transaction flushed a disco (fsync)
   - Commit record written to WAL (record type COMMIT)
   - Transaction's XID marcado como committed en catálogo del sistema
   - Locks liberados
   - Snapshot invalidated

4. ROLLBACK:
   - WAL entries marcados como abort
   - Cambios nunca escritos a data files permanentes
   - Locks liberados
   - Versiones de filas marcadas como invisibles (xmax set)
```

**WAL flush timing**:
- Cada `commit` típicamente fsync del WAL segment
- `wal_commithold` y `wal_syncmethod` configuran comportamiento
- `max_wal_size` checkpoint trigger

**Fuente**: https://www.postgresql.org/docs/current/wal.html

### 3G. Backup/restore PITR con WAL

**Backup base**:
- `pg_basebackup` → copia física de data directory
- O `COPY ... TO '...'` para backup lógico

**PITR (Point-in-Time Recovery)**:
1. Toma backup base
2. Configura replica con `primary_conninfo`, `restore_command` para fetch WAL files
3. Inicia server en modo recovery
4. Server aplica WAL files en orden hasta `recovery_target` (puede ser timestamp, tx ID, o nombre de marca)
5. Al alcanzar target, recovery se detiene y server queda listo para read-only queries

**Puntos clave**:
- `restore_command` en `recovery.conf`/`postgresql.conf`: `fetch '...' %p`
- `recovery_target_action`: `'promote'` para terminar recovery
- `recovery_target_time` / `recovery_target_xid` / `recovery_target_name`
- WAL must be retained on primary until replica confirms it; `max_slot_wal_keep_size` (PostgreSQL 13+) previene que WAL llene disco

**Fuente**: https://www.postgresql.org/docs/current/backup-dump.html

---

## 4. Proceso de colas y jobs

### 4A. Ciclo de vida de un job (enqueue → pickup → retry con backoff → DLQ)

1. **Enqueue**: Producer escribe job en cola
   - `redis RPUSH queue '{"job_id": "xyz", "type": "process_report", "payload": {...}}'`
   - O en PostgreSQL outbox table (ver sección 4C)
   - Incluye `job_id` único, `type`, `payload`, `created_at`

2. **Pickup**: Worker observa cola y pickup job
   - `BLPOP queue 0` (Bloqueante, espera si vacío)
   - O `RPOP` con tracking de processing
   - **Ack/NACK**: después de procesar, worker envía `ACK`; si falla, `NACK` y re-enqueue

3. **Retry con backoff**:
   - Si job falla, worker lo re-enqueue con delay creciente
   - **Exponential backoff**: delay = base * 2^n + jitter
   - Ejemplo: fallo 1 → retry en 1s, fallo 2 → 2s, fallo 3 → 4s, fallo 4 → 8s, etc.
   - Límite máximo de retries (typical 3-5); después de N fallos, mover a DLQ

4. **Dead Letter Queue (DLQ)**:
   - Jobs que excedieron max retries se mueven a DLQ
   - Cola separada (ej., `queue_dlq:job_id`)
   - Propósito: inspección manual, no re-process automático
   - Herramientas: Redis Streams DLQ, RabbitMQ dead-letter exchange

**Fuente**: https://redis.io/tutorials/redis-backed-job-queue-for-background-workers, https://github.com/chaitanya-mhetre/distributed-job-platform

### 4B. Idempotencia en workers

**Por qué necesaria**: retries naturales, re-delivery después de fallo, duplicatedelivery garantes en brokers (Kafka at-least-once, RabbitMQ default).

**Patrones de idempotencia**:

1. **Idempotent by design**: job operation es naturalmente idempotente
   - Ejemplo: `UPDATE ... ON CONFLICT DO NOTHING`
   - Ejemplo: `INSERT ... ON CONFLICT (unique_col) DO UPDATE SET ...`

2. **Unique job ID**: cada job trae `job_id` único
   - Worker verifica si `job_id` ya fue procesado en su store local/DB
   - Si ya procesado, retorna resultado cached sin re-execute

3. **Database unique constraint**: tabla de resultados tiene `UNIQUE(job_id)`
   - `INSERT INTO job_results ... ON CONFLICT (job_id) DO NOTHING`
   - Si insert succeeds → job processed; if conflict → already processed

**Fuente**: https://github.com/riya0920/job-queue-guarantees, https://levelup.gitconnected.com/transactional-outbox-with-rabbitmq-part-2-handling-retries-dead-letter-queues-and-observability-d53217cf45e9

### 4C. Patrón outbox paso a paso

**Por qué escribir en cola dentro de transaction falla**:
- Si se escribe event en cola Y DESPUÉS commit transaction, y transaction rollback → event se pierde (out-of-sync)
- Si se escribe event DESPUÉS commit, y transaction falla después de publish → duplicate delivery

**Solución Outbox + Relay**:

1. **Outbox table** en misma DB que business data:
   ```sql
   CREATE TABLE outbox (
     id BIGSERIAL PRIMARY KEY,
     event_type VARCHAR NOT NULL,
     aggregate_id VARCHAR NOT NULL,
     payload JSONB NOT NULL,
     status VARCHAR DEFAULT 'pending',
     created_at TIMESTAMP DEFAULT NOW(),
     processed_at TIMESTAMP
   );
   ```

2. **Within business transaction** (single ACID transaction):
   - `INSERT INTO orders (..., status='placed')`
   - `INSERT INTO outbox (event_type='order_placed', aggregate_id=..., payload=...)`
   - Ambos en un solo `COMMIT` → consistencia garantizada

3. **Relay process** (background worker):
   - Cada N segundos (ej., cada 1s): `SELECT * FROM outbox WHERE status='pending' LIMIT 10`
   - Para cada row:
     - Publicar evento a broker (Kafka, RabbitMQ, Redis Streams)
     - `UPDATE outbox SET status='sent', processed_at=NOW() WHERE id=...`
   - Si falla publish: retry con backoff; después de max retries → status='failed'

4. **Consumer** recibe evento del broker:
   - Procesa evento (idempotente, ver sección 4B)
   - No depende de timing de relay

**Ventajas**:
- Evento y datos consistentes (mismo transaction)
- No requiere 2PC o XA
- Desacopla escritura de publicación

**Desventajas**:
- Latencia entre commit y publicación (polling interval)
- Operación de mantenimiento extra (relay process)

**Implementaciones**:
- PostgreSQL WAL logical replication (Debezium, outboxd)
- Polling job (simple, low ops cost)

**Fuentes**: https://github.com/pivovarit/outboxd, https://www.softwarecraftsperson.com/posts/2025-10-08-transactional-outbox-pattern/, https://milanjovanovic.tech/blog/outbox-pattern-postgres-workers-vs-wal

### 4D. Webhooks entrantes (verificación de firma, replay protection)

1. **Recibir POST** en endpoint `/webhooks/:type`
2. **Verificar firma** (HMAC):
   - Stripe envía `Stripe-Signature` header
   - `timestamp, signature = header.split(',')`
   - `base64url_decode signature` → `signing_key = webhook_secret`
   - `expected_signature = hmac_sha256(timestamp + raw_request_body, signing_key)`
   - Comparar `expected_signature` con recibido (constant-time compare)
   - Rechazar si `abs(current_time - timestamp) > 5min` (replay protection)

3. **Replay protection**:
   - Almacenar `timestamp` de eventos procesados en DB con TTL (ej., 24h)
   - Si mismo timestamp ya procesado → reject con 200 (no re-process)
   - O usar `nonce` del payload

4. **Procesar evento**:
   - Parsear payload JSON
   - Validar `type` de evento
   - Ejecutar lógica de negocio
   - Retornar `200 OK` rápidamente (≤ 10s) para que Stripe no re-enqueue

**Fuente**: https://docs.stripe.com/docs/webhooks

### 4E. Webhooks salientes (retries, HMAC)

1. **Aplicación suscribe** a eventos y provee endpoint URL
2. **Stripe intenta entregar** webhook:
   - Envía POST con `Stripe-Signature` header (HMAC del timestamp + payload)
   - Espera `200 OK` response en ≤ 10s

3. **Si no hay 200 OK** o timeout:
   - Stripe reintenta con backoff exponencial
   - First retry: ~1 min, luego 5 min, 15 min, 1h, 4h, 8h, 24h
   - Después de 3 días de reintentos fallidos, evento marcado como "delivered" (failed silently)

4. **Idempotencia del lado receptor**:
   - Usar `event.id` (unique por evento) para dedup
   - `INSERT INTO processed_events (event_id, ...) ON CONFLICT DO NOTHING`
   - Verificar antes de ejecutar lógica crítica

**Fuente**: https://docs.stripe.com/webhooks

---

## 5. Flujo de pagos real (Stripe)

### 5A. Checkout con Stripe (PaymentIntent flujo)

Secuencia paso a paso:

1. **Create PaymentIntent**:
   - `POST /v1/payment_intents` con `amount`, `currency`, `payment_method_types[]`
   - Response: `client_secret`, `payment_intent.id`, `status=requires_payment_method`

2. **Client-side confirm** (por ejemplo con Stripe.js):
   - `stripe.confirmCardPayment(client_secret, { payment_method: { card: card_element, billing_details: ... } })`
   - Tokeniza tarjeta en cliente (nunca pasa por servidor)
   - Server recibe `payment_intent.id` y `payment_method.id` desde Stripe.js

3. **Server confirms PaymentIntent**:
   - `POST /v1/payment_intents/{payment_intent_id}/confirm`
   - Body: `payment_method={id}`
   - Stripe intenta cobrar; response: `status=succeeded` o `requires_action`

4. **Webhook delivery** (`payment_intent.succeeded`):
   - Stripe envía webhook a endpoint configurado
   - Verificar firma (ver sección 4D)
   - `event.type = 'payment_intent.succeeded'`
   - `event.data.object` contiene PaymentIntent final con `status=succeeded`, `charge.id`, `amount`, etc.

5. **Fulfillment**:
   - Después de webhook confirmado: entregar producto/servicio al cliente
   - Actualizar estado order en DB: `paid = true`, `payment_id = charge.id`

6. **Idempotencia**:
   - Usar `Client-Idempotency-Key` en todas las calls a Stripe API
   - Stripe guarda respuesta para key única; re-call retorna misma respuesta
   - *Never* reuse keys across different operations

**Fuentes**: https://docs.stripe.com/payments/payment-intents/verifying-status, https://stripe.dev/blog/building-a-mental-model-for-stripe-payments

### 5B. Suscripciones (estados, dunning, proration)

**Estados del subscription lifecycle** (de la docs Stripe):

| Status | Cuándo ocurre |
|--------|---------------|
| `trialing` | Suscripción en período de trial; transiciona a `active` tras primer pago exitoso |
| `active` | Suscripción en buen estado; pagos recurrentes exitosos |
| `incomplete` | Cliente debe pagar dentro de 23h para activar |
| `incomplete_expired` | Payment failed y customer no completó pago dentro de 23h |
| `past_due` | Latest invoice payment failed o no fue attemptada |
| `unpaid` | Configurado en Dashboard failed payment settings; Stripe dejó de reintentar |
| `canceled` | Cancelación realizada; state terminal |

**Dunning** (cobranza fallida automática):
- Stripe continúa generando invoices y attempting payment basado en retry settings
- **Smart Retries**: algoritmo inteligente que ordena retry attempts por probabilidad de éxito
- Configuración en Dashboard: `Failed payment settings` → qué hacer después de último retry:
  - `Cancel subscription` → mueve a `canceled`
  - `Mark as unpaid` → mueve a `unpaid`
  - `Keep as past_due` → permanece en `past_due`

**Proration** (cambio de precio mitad período):
- Cuando se cambia el price de una suscripción mitad del período de facturación:
  - Stripe calcula diferencia (positive = cobrar extra; negative = emitir crédito)
  - `proration_behavior`: `create_proration_immediately`, `create_proration_at_period_end`, `none`
  - Ejemplo: usuario suscribe $10/may 1, cambia a $20/may 15 → 
    - 10 días transcurridos de $10 = $3.33 creditado al customer
    - Se crea invoice por $16.67 (20 - 3.33) para cobrar resto
  - `proration_behavior=always_invoice` siempre crea invoice aunque el proration sea negativo (crédito)

**Fuentes**: https://docs.stripe.com/billing/subscriptions/overview, https://docs.stripe.com/billing/subscriptions/prorations, https://docs.stripe.com/billing/subscriptions/cancel

---

## 6. Rate limiting y caching de backend

### 6A. Token bucket vs sliding window implementación con Redis

**Token Bucket**:
- Bucket con capacidad máxima de `N` tokens
- Tokens añadidos a constante tasa (ej., 1 token/segundo)
- Cada request consume 1 token si disponible; si no → rate limited
- **Burst allowed**: bucket puede acumular tokens cuando tráfico bajo, luego usarlos en burst
- **Redis implementation** (Lua script atómico):
  ```lua
  local key = KEYS[1]
  local limit = tonumber(ARGV[1])
  local refill_rate = tonumber(ARGV[2]) -- tokens por segundo
  local now = tonumber(ARGV[3])
  
  local last_refill = redis.call('GET', key .. ':last_refill')
  if last_refill then
    local elapsed = now - tonumber(last_refill)
    local tokens_to_add = math.floor(elapsed * refill_rate)
    local current_tokens = math.min(limit, (last_tokens or limit) + tokens_to_add)
    if current_tokens >= 1 then
      redis.call('SET', key .. ':last_refill', now)
      redis.call('SET', key, current_tokens - 1)
      return 1 -- allowed
    end
  end
  return 0 -- rejected
  ```

**Sliding Window**:
- Registra cada request timestamp en sorted set (ZSET)
- En cada check: remueve entries viejas (`ZREMRANGEBYSCORE`), cuenta remaining
- Si count < limit → allow, sino → reject
- **No boundary bursts**: suaviza boundaries comparado con fixed window
- **Redis implementation**:
  ```lua
  local key = KEYS[1]
  local limit = tonumber(ARGV[1])
  local window = tonumber(ARGV[2]) -- e.g., 60 (seconds)
  local now = tonumber(ARGV[3])
  
  -- Remove entries outside window
  redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
  -- Count remaining
  local count = redis.call('ZCARD', key)
  
  if count < limit then
    -- Record this request
    redis.call('ZADD', key, now, now)
    -- Set expiry
    redis.expire(key, window + 10)
    return 1 -- allowed
  end
  return 0 -- rejected
  ```

**Comparación**:

| Característica | Token Bucket | Sliding Window |
|----------------|--------------|----------------|
| Burst tolerance | ✅ Alta (tokens acumularse) | ⚠️ Media |
| Boundary precision | ❌ Boundary fija | ✅ Suave (sin boundaries) |
| State size | O(1) (solo count + timestamp) | O(N) (cada request stored) |
| Complexity | Más simple | Más costosa (ZSET ops) |
| Caso uso típico | API rate limiting general | Precisión de ventana requerida |

**Fuentes**: https://redis.io/docs/latest/develop/use-cases/rate-limiter/go, https://www.xadd.dev/glossary/rate-limiting-algorithms-compared-fixed-window-sliding-window-token-bucket-leaky-bucket, https://github.com/dumitru-diacenco/distributed-rate-limiter

### 6B. Cache-aside flow completo (protección stampede)

**Flujo de read** (cache-aside con single-flight/stampede protection):

1. **Application checks cache** (`GET cache:key`)
2. **Cache HIT** (value exists y no expirado):
   - Retornar valor directamente (latencia ~0.1ms vs ~10ms DB)
   - Incrementar hit counter

3. **Cache MISS** (key no existe o expirado):
   - **Single-flight lock** (Lua script en Redis, ver sección anterior):
     - `SET NX PX` adquiere lock con TTL (ej., 500ms)
     - Solo el task que gana el lock fetchs de DB
     - Los demás tasks esperan y re-checkean cache
   - **Sin lock**: todos los concurrent readers fetchian DB → **cache stampede** (thundering herd)

4. **DB query** (solo el ganador del lock):
   - `SELECT ... FROM table WHERE id = key`
   - Retorna resultado

5. **Populate cache**:
   - `HSET cache:key fields`
   - `EXPIRE cache:key ttl` (ej., 300s)
   - Liberar lock (solo el ganador)

6. **Return result** a requestor:
   - Ganador retorna resultado fresco
   - Los que esperaron ahora ven value populate en cache

**Stampede protection with Lua lock** (del docs redis-rs):
- Script SET NX PX adquiere lock único por token
- Token único por caller; release script solo si todavía holds lock
- Evita que múltiples fetchs DB concurrentes en mismo key frío

**Write flow** (invalidación):
- Después de write a primary: `DEL cache:key` (invalidate, no rewrite)
- Next read will miss cache y fetch fresh data from primary

**Fuentes**: https://redis.io/docs/latest/develop/use-cases/cache-aside/rust, https://redis.io/blog/how-to-tame-the-thundering-herd-problem

### 6C. Invalidación por eventos

**Pattern**: en lugar de TTL timeout, invalidar cache cuando dato cambia.

1. **Write path**:
   - Update primary DB
   - `DEL cache:key` (invalidar entrada cache)
   - Opcional: publicar evento a Kafka/RabbitMQ para que otros servicios también invaliden

2. **Event-driven invalidation** (con outbox pattern, ver sección 4C):
   - Transaction commit escribe event en outbox
   - Relay publica event a broker
   - Consumer service recibe event y `DEL its local cache`
   - Garantiza consistencia across services sin distributed transaction

3. **Cache warmup** después de invalidation:
   - Si necesario, pre-populate cache con valor anticipado
   - O dejar que next read repopule (cache-aside natural)

**Fuente**: https://designgurus.substack.com/p/8-redis-patterns-every-backend-engineer

### 6D. Protección stampede con locks/single-flight

**Comparación de enfoques**:

| Enfoque | Mecanismo | Ventajas | Desventajas |
|---------|-----------|----------|-------------|
| **Mutex en aplicación** | Lock en proceso (Redis SET NX, Redlock) | Simple; funciona para single process | No distributed; single point de fallo |
| **Single-flight Redis Lua** | SET NX PX lock con script atómico | Distributed; atómico; TTL auto-release | Requiere Lua script management |
| **Semáforo contado** | Permit N concurrent requests | Permite cierto paralelismo | Más complejo de configurar |
| **Cache warming** | Pre-populate antes de invalidation | Elimina stampede completamente | Requiere lógica predictiva |

**Recomendación**: Single-flight Lua script es el patrón más robusto para producción; combinado con TTL en entradas cache para boundeado staleness.

**Fuentes**: https://redis.io/docs/latest/develop/use-cases/cache-aside/rust, https://redis.io/blog/how-to-tame-the-thundering-herd-problem

---

## Resumen rápido de timestamps de latencia típicos:

| Componente | Latencia típica (p95) | Herramienta |
|------------|----------------------|-------------|
| DNS resolution | 10-100ms | `dig`, browser API |
| TCP handshake | 20-100ms | `tcpdump`, curl timing |
| TLS handshake | 50-200ms | `openssl`, browser TLS timing |
| Load balancer routing | 1-10ms | APM, curl -w |
| Reverse proxy | 1-3ms | nginx logs |
| App server + middleware | 10-100ms | APM, custom metrics |
| DB query | 5-500ms | `EXPLAIN ANALYZE`, `pg_stat_statements` |
| Cache read (Redis) | 0.5-2ms | `redis-cli` |
| Total round-trip (WAN) | 100-2000ms | `curl -w`, Web Vitals |

---

*Informe generado con fuentes verificadas de 2025-2026. Para cada sección se incluyen URLs originales para referencia profunda.*