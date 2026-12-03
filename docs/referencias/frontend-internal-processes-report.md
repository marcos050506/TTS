# Investigación Profunda: Procesos Internos del Frontend (2025-2026)

*Informe denso y organizado por proceso, con secuencias paso a paso, datos concretos y URLs fuentes. Sin conceptos generales: solo mecanismos y secuencias.*

---

## 1. Pipeline de Build Moderno: Source → Bundle

### Secuencia Completa Paso a Paso

```text
1. Entrada: source files (JS/TSX/TS)
   └─ main.jsx  └─ components/  └─ node_modules/

2. Parser inicial (Vite dev):
   └─ Vite sirve archivos sobre native ESM al navegador
   └─ El navegador parsea el HTML → DOM
   └─ Los imports JS se resuelven como módulos ESM

3. Dependency Pre-bundling (Vite + esbuild):
   └─ Vite escanea "bare imports" desde node_modules
   └─ esbuild (escrito en Go) convierte CJS/UMD → ESM
   └─ Output: /node_modules/.vite/deps/*.js con hashing
   └─ Cache persistente en .vite/cache/
   └─ Speed: ~20-30x faster que tsc, ~10-100x faster que Node bundlers

4. Transformación y AST (Vite dev):
   └─ Cada módulo fuente → SWC parser → AST
   └─ Transformaciones: JSX → JS, TypeScript → JS, minificación ligera
   └─ esbuild pipeline: scan → link → print (paralelo)
   └─ Output: módulos transformados listos para ESM browser

5. Build Production (Rollup/Rolldown):
   └─ Entry points identification
   └─ Module graph traversal (profundo)
   └─ Tree-shaking (ESM): análisis de imports/exports estáticos
   └─ sideEffects en package.json: indica qué módulos tienen efectos colaterales
     - "sideEffects": false → todo el módulo es puro → tree-shaking agresivo
     - "sideEffects": ["*.css"] → solo CSS tiene efectos → tree-shaking selectivo
   └─ Code splitting dinámico:
     - import() → chunks generados con nombres hash
     - React.lazy + Suspense → boundaries automáticas
   └─ Minificación:
     - esbuild (rápida) o Terser (más agresiva)
     - Dead code elimination (DCE)

6. Source Maps y Hash/Cache Busting:
   └─ Source map generation: mapea línea/columna del código compilado → source original
   └─ File hashing: content hash (contenthash) en nombre de archivo
     - Ejemplo: app.[contenthash].js → hash cambia si el contenido cambia
   └─ Cache busting: el hash en la URL fuerza nueva descarga cuando el contenido cambia
   └─ Webpack: output.filename [contenthash][chunkhash][name].[ext]
   └─ Vite: assetsDir/[name]-[hash].[ext]

7. Diferencias Clave 2025:

| Característica | Vite | Turbopack | Webpack |
|---|---|---|---|
| Lenguaje | Go (esbuild) + JS | Rust (SWC + Turbo) | JavaScript |
| Modo Dev | native ESM + esbuild pre-bundle | Rust incremental computation | Module graph completo |
| HMR Speed | 50-200ms | <50ms (constant) | 300ms-900ms |
| Cold Start | 1-3s | 2-8s | 10-78s |
| Incremental | Module-level | Function-level | Module-level |
| Persistent Cache | No | Sí | Via plugins |
| CSS Modules | Nativo | Nativo | Via loaders |
| Server Components | Via plugins | Nativo | Via loaders |

Fuentes:
- https://leapcell.io/blog/vite-s-core-magic-how-esbuild-and-native-esm-reinvent-frontend-development
- https://zairalabs.ai/guide/compare/esbuild-vs-vite
- https://blog.bytescrum.com/turbopack-vs-webpack-a-next-gen-bundler-comparison
- https://minhvo.is-a.dev/blogs/next-js-15-with-turbopack-rust-powered-bundler
- https://techsy.io/blog/turbopack-vs-webpack-vs-vite
```

---

## 2. Pipeline de Renderizado del Navegador: HTML → Pantalla

### Secuencia Paso a Paso (Critical Rendering Path)

```text
1. HTML Parsing & Tokenization
   └─ Byte stream → Characters → Tokens → Nodes → DOM Tree
   └─ HTMLTokenizer: reconoce tags, atributos, texto, comentarios
   └─ DOM Construction: nodos con padres/hijos, document.createNodeIterator

2. CSS Parsing & CSSOM
   └─ CSS rules → CSS Object Model (CSSOM)
   └─ CSS Parser: construye reglas con specificity y cascade
   └─ @import y <link rel="stylesheet"> bloquean el parser hasta que CSS esté listo

3. Render Tree Creation
   └─ Combina DOM + CSSOM
   └─ Excluye: nodos con display:none (no aparecen en render tree)
   └─ Solo nodos visibles con estilos computados

4. Style Calculation (crítico pero mostrado implícito)
   └─ Cada nodo recibe estilos computados (herencia, specificity, cascade)
   └─ Layout thrashing prevention: leer y escribir styles en lotes

5. Layout / Reflow (CPU)
   └─ Calcula geometría exacta: ancho, alto, posición viewport coordinates
   └─ Box model: content + padding + border + margin
   └─ Flujo recursivo: raíz → hijos
   └─ Multiple passes si elementos laterales afectan a los anteriores
   └─ Costo: operación cara, evita layout thrashing (leer-escribir-leer)

6. Paint / Raster (CPU/GPU)
   └─ Rellena píxeles: colores, texto, bordes, sombras
   └─ Crea capas de bitmap
   └─ Off-main-thread rasterization (OMT) cuando es posible

7. Composite (GPU Thread)
   └─ Las capas son combinadas por el GPU
   └─ transform y opacity en GPU son baratos (no trigger reflow/repaint)
   └─ Capas compositing: el navegador divide la página en layers, rasteriza, entrega a GPU

### Reflow vs Repaint vs Composite

| Tipo | Qué causa | Costo | Cuándo ocurre |
|---|---|---|---|
| **Reflow** | Cambio de geometría (width, height, margin, padding, display) | Alto (CPU) | Cambio de layout, resize, añadir/remover elementos |
| **Repaint** | Cambio visual sin afectar geometría (color, background, visibility) | Medio (CPU) | Cambio de color, border, opacity (sin reflow) |
| **Composite** | Transform/opacity en layers GPU | Muy bajo (GPU) | transform, opacity, filters, animaciones |

### Event Loop, requestAnimationFrame y scheduler.yield()

```text
Event Loop Cycle:
├─ 1. Timers (setTimeout, setInterval) → macrotasks
├─ 2. I/O Callbacks (network, file system)
├─ 3. setImmediate (Node.js)
├─ 4. close callbacks
├─ 5. check: microtasks queue (Promise.then, queueMicrotask)
└─ 6. UI rendering

requestAnimationFrame:
├─ Se programa al inicio del próximo frame (antes de paint)
├─ Callback fires antes de que el browser paint the screen
├─ Typical frequency: 60fps (16ms) o 120fps (8ms)
├─ Si el callback es largo (> 16ms) → frame drop, jank
├─ El browser puede coalescer múltiples rAF en un solo frame

scheduler.yield() (React 18+):
├─ Cede el control al scheduler de React (concurrent renderer)
├─ Permite que otras tareas continúen mientras
├─ Útil para dividir trabajo largo en chunks
├─ Disponible via: ReactDOM.unstable_scheduleCallback(scheduler.yield, ...)

isInputPending():
├─ API del User Timing API / Performance API
├─ Retorna true si hay entrada de usuario pendiente (teclado/mouse)
├─ Permite decidir: ¿continuar trabajo o ceder a input?
├─ Usado en: scheduler.yield() decision logic

Microtasks vs Macrotasks:
├─ Microtasks: Promise.then, queueMicrotask → se ejecutan después de cada macrotask
├─ Macrotasks: setTimeout, I/O, render → cycle completo del event loop
├─ Los microtasks pueden "starvation" del UI si son muchos
├─ Ejemplo: 1000 promise.then bloquean el render hasta que terminen

Fuentes:
- https://www.guideezy.com/learn/browser/rendering-pipeline
- https://www.paulserban.eu/blog/post/demystifying-the-browser-rendering-pipeline-a-comprehensive-guide
- https://jsinterview.dev/concepts/critical-render-path
- https://dev.to/ouvarov/i-crashed-a-mobile-browser-with-one-css-property-heres-what-i-learned-about-rendering-3o53
- https://naveenkarthik.com/articles/16-resource-hints
- https://vitalsfixer.com/blog/resource-hints-guide
```

---

## 3. Hidratación en Profundidad: React SSR → Client

### Proceso Exacto de Hydration

```text
1. Server-Side Rendering (SSR)
   └─ Next.js/React renderToString / renderToPipeableStream
   └─ HTML generado en el servidor
   └─ Enviado por HTTP response

2. Browser receives HTML
   └─ DOMContentLoaded fire (si no hay defer/async en scripts)
   └─ Navegar muestra HTML inmediatamente (pintado rápido)
   └─ <script src=...> o <script type=module> comienzan a cargarse

3. JavaScript Load & Parse
   └─ Los bundles JS se descargan y parsean
   └─ AST generation: source → tokens → AST
   └─ Execution: component functions run, VDOM generated

4. Hydration Start (createRoot + hydrateRoot)
   └─ React toma el DOM existente (del servidor)
   └─ Intenta attachEventListeners a los nodos del DOM
   └─ Compara server HTML vs client render first pass

5. Match Detection
   └─ Si server HTML === client render first pass → Éxito
   └─ React continúa attachando event listeners
   └─ App becomes interactive

6. Mismatch Detection (Error)
   └─ Si server HTML !== client render first pass → Hidration error
   └─ React no puede attachar listeners de forma segura
   └─ Opciones:
       • Advertir en consola
       • Descartar server HTML y re-renderizar completamente en client
       • Usar suppressHydrationWarning en el elemento exacto

7. Selective Hydration (React 18+)
   └─ Componentes envueltos en <Suspense> hidratan de forma independiente
   └─ Componentes no hidratados bloquean a los demás
   └─ Si usuario interactúa con componente no hidratado:
       • React prioriza hidratar ese subtree
       • Replay de la interacción del usuario
       • Luego el componente becomes interactive

8. Partial Hydration / Modular Rendering
   └─ Solo las partes interactivas se hidratan
   └─ Contenido estático permanece como HTML puro
   └─ Reduce JavaScript bundle size en client

### Hydration Mismatches Comunes (2025)

| Causa | Descripción | Solución |
|---|---|---|
| Browser-only APIs en render | `window`, `document`, `localStorage` usados en render/server | Mover a useEffect o verificar `typeof window !== 'undefined'` |
| Math.random() / Date.now() | Valores cambiados durante render | Usar useState con initializer que verifique `isClient` |
| Conditional rendering based on window | `if (window.innerWidth > 768)` en componente SSR | Mover condición a useEffect o default props |
| Nested mismatches | El error está en un hijo, no en el padre | Usar Chrome DevTools hydration warnings (component path shown) |
| suppressHydrationWarning misuse | Poner en padre cuando error está en hijo | Poner en el elemento exacto que señala el warning |

### Streaming SSR + Selective Hydration

```text
React 18+ Pipeline:

1. renderToPipeableStream (server)
   └─ No espera a que TODO el JS cargue
   └─ Renderiza el "shell" outer inmediatamente
   └─ Envuelve componentes lentos en <Suspense fallbacks>
   └─ Flush HTML al HTTP response en milisegundos

2. Inline script tags
   └─ A medida que componentes resuelven en server,
       React inyecta <script> tags que reemplazan skeletons
   └─ HTML se actualiza in-place en el navegador

3. Client-side: createRoot + selective hydration
   └─ ready components hydrate first
   └─ pending components wait for their code
   └─ User interaction → prioritize that subtree hydration

4. Partial Prerendering (Next.js PPR)
   └─ Static shell at CDN edge
   └─ Dynamic holes streamed per-request
   └─ Isolates content from client-side hydration risks
```

### RSC Flight Protocol

```text
¿Qué es el payload RSC?
├─ Formato binario que serializa el árbol de componentes React Server
├─ Incluye: componente source code, props, state, hooks results
├─ Streaming: se envía poco a poco, no espera al bundle completo
├─ Protocol over HTTP/2 o HTTP/3 con compresión

Serialización de componentes:
├─ Componente function: nombre, parámetros, código (transformado)
├─ JSX elements: tipo, props, children (recursivo)
├─ Hooks results: valores retornados, estado interno
├─ No incluye: event listeners, referencias de callback

Flight Payload Structure:
├─ Header: versión, compresión info
├─ Tree: nodos anidados con offsets
├─ Data: valores serializados (strings, numbers, booleans, null)
├─ Suspense boundaries: markers para lazy loading
├─ End: checksum para validación

Partial Pre-rendering:
├─ Render static shell at build time
├─ Cache header/footer/etc at CDN edge
├─ Stream dynamic widgets per-request
├─ Personalized content without full hydration risk
├─ Next.js PPR feature: cacheComponents + dynamic rendering
```

Fuentes:
- https://arxiv.org/html/2504.03884v1
- https://blog.saeloun.com/2022/01/20/new-suspense-ssr-architecture-in-react-18
- https://faangprep.com/react/ssr-rsc/streaming-ssr-selective-hydration
- https://neciudan.dev/hydration-and-rendering-strategies
- https://dev.to/melvinprince/mastering-hydration-in-react-19-the-ultimate-guide-to-faster-smarter-rendering-46ep
- https://leapcell.io/blog/react-19-and-beyond-partial-hydration-for-web-performance
- https://github.com/reactjs/react.dev/pull/8422
```

---

## 4. Proceso de Data Fetching en Cliente: TanStack Query

### Ciclo de Vida de una Query (Step by Step)

```text
1. Query Creation (useQuery)
   └─ queryKey: ['users', { page: 1 }] → unique identifier
   └─ queryFn: async function that fetches data
   └─ options: { staleTime, gcTime, refetchInterval, ... }
   └─ Query object created in QueryCache

2. Observer Subscription
   └─ Componente monta → useQuery hook se suscribe
   └─ Observer added to query.observers array
   └─ Data immediately read from cache if available
   └─ Si cache vacío → state = "pending" (isFetching = true)

3. Fetch Execution
   └─ Si query está "fresh" → no network request, data de cache
   └─ Si query está "stale" (staleTime expirado) → background refetch
   └─ queryFn ejecutado con AbortController para cancellation
   └─ Retries: 3 attempts con backoff (1s, 2s, 4s)

4. State Transitions Timeline

   Estado → Descripción → Cuándo cambia
   ------ → ----------- → -------------------------
   Fetching → Data retrieved → Inicio, retry, refetch
   Fresh → Cached data usable → Inicial, mientras staleTime no expire
   Stale → Data past expiration → Después de staleTime ms
   Inactive → Zero subscribers → Después de unmount/observer removal
   Garbage Collected → gcTime expirado → 5 min por defecto

   Diagrama visual:
   0s ── Fetch ──► Fresh ──► (staleTime expirado) ──► Stale
                         │                              │
                         │                              └─► (gcTime expirado) ──► Deleted
                         │
                         └─► (remount/focus/reconnect) ──► Refetch
                         (data stays visible desde cache stale)

5. Deduplication de Requests
   └─ Mismo queryKey → una sola request network
   └─ Múltiples componentes usando mismo key → comparten cache
   └─ Primer observer trigger fetch, los demás wait
   └─ Si un refetch está en curso, los nuevos observers usan datos actuales

6. Refetch Triggers (cuándo se re-fetch automáticamente)
   └─ Component remount (uso de queryKey cambia o nuevo mount)
   └─ Window focus (usuario regresa a la pestaña)
   └─ Network reconnection (volver online después de offline)
   └─ Explicit invalidation (queryClient.invalidateQueries)
   └─ Si data es fresh → skip refetch, venir directo de cache

7. Optimistic Updates + Rollback
   └─ Mutación starts → UI update optimista inmediato
   └─ onMutate: snapshot current cache data
   └─ Write optimistic data a queryKey con setQueryData
   └─ Ejecutar queryFn en background
   └─ Si mutation succeeds → mantener optimistic state
   └─ Si mutation fails → rollback usando snapshot de onMutate
   └─ Error state UI refleja el error, no el optimistic UI

8. Prefetching (link hover / use)
   └─ Link hover (rel="prefetch" o framework auto)
   └─ useQuery prefetchOption: queryClient.prefetchQuery(key)
   └─ Llena cache antes de que el usuario navegue
   └─ No bloquea render actual, solo pre-carga datos

9. use() Hook for Data Fetching (React 19+)
   └─ Suspense boundary required
   └─ const data = use(queryKey) → lanza error si pending
   └─ Integra con TanStack Query bajo el hood
   └─ Prioriza hidratación dentro de Suspense

10. Error Handling & Retries
    └─ Fallo en queryFn → retry countdown (1s, 2s, 4s)
    └─ After 3 failures → state = "error"
    └─ onError callbacks en useMutation/queryClient
    └─ Stale data stays visible (stale-while-revalidate pattern)

### Stale-While-Revalidate HTTP Pattern

```text
Definición: Muestra datos cached inmediatamente mientras background refetch ocurre.

Flujo:
1. Componente monta → query state = "stale" (por defecto staleTime: 0)
2. Render inmediato → data de cache (aunque esté stale)
3. Background refetch starts → queryFn ejecutado
4. Cuando fresh data llega → cache actualizado
5. Re-render con datos frescos (opcional, depende de UI)

Configuración:
```js
useQuery({
  queryKey: ['todos'],
  queryFn: fetchTodos,
  staleTime: 30_000, // 30s considered fresh
  gcTime: 300_000,   // 5min before garbage collection
})
```

Default behavior (staleTime: 0):
- Data marked stale immediately
- User sees cached data instantly on navigation
- Background refetch triggers to keep sync
- Classic SWR pattern: stale-while-revalidate
```

Fuentes:
- https://www.mintlify.com/TanStack/query/concepts/caching
- https://tekraze.com/tanstack-query-cache-invalidation
- https://www.visionexperiencedeveloper.com/en/tanstack-query-lifecycle-the-difference-between-staletime-and-gctime
- https://tanstack.com/query/latest
- https://tanstackship.com/blog/tanstack-query-best-practices-2026
```

---

## 5. Cargas Críticas: Critical Rendering Path y Resource Hints

### Critical Rendering Path Optimizado

```text
1. Resource Discovery (HTML parsing)
   └─ <html> → DOM tree construction
   └─ <link rel="stylesheet"> → CSSOM build
   └─ <script src> / <script type=module> → JS request
   └─ <img>, <image> → resource requests

2. Critical Path (first paint)
   ├─ HTML download → parse → DOM
   ├─ CSS download → parse → CSSOM
   ├─ Render Tree creation (DOM + CSSOM visible)
   ├─ Layout / Reflow (geometry calculation)
   └─ Paint (pixels a la pantalla)

3. Core Web Vitals targets
   ├─ LCP (Largest Contentful Paint): < 2.5s
   ├─ FID (First Input Delay): < 100ms
   └─ CLS (Cumulative Layout Shift): < 0.1

4. Resource Prioritization
   └─ Navegador asigna priority automáticamente segú tipo
   └─ Low: images, stylesheets (a menos que se especifique)
   └─ Medium: scripts normales
   └─ High: scripts critical, fonts

5. Resource Hints (etiquetas <link> en <head>)

   ```html
   <!-- preload: critical resource, high priority -->
   <link rel="preload" href="/hero.webp" as="image" fetchpriority="high">
   
   <!-- prefetch: likely next page -->
   <link rel="prefetch" href="/about.html">
   
   <!-- preconnect: early connection to origin -->
   <link rel="preconnect" href="https://cdn.example.com">
   
   <!-- dns-prefetch: DNS only -->
   <link rel="dns-prefetch" href="https://analytics.example.com">
   
   <!-- fetchpriority: fine-tune after discovery -->
   <img src="hero.webp" fetchpriority="high">
   ```

### Priority de Recursos (fetchpriority attribute)

```text
Valores posibles:
├─ "high": Prioridad alta (sobre el default del navegador)
├─ "medium": Prioridad media (default del navegador)
└─ "low": Prioridad baja (postergada)

Uso recomendado 2025:
├─ LCP image: fetchpriority="high" + link rel="preload"
├─ Critical CSS: link rel="preload" as="style"
├─ Critical fonts: link rel="preload" as="font"
├─ Non-critical scripts: fetchpriority="low"
├─ Analytics/ads: fetchpriority="low"
└─ Imágenes below-the-fold: fetchpriority="low"
```

### Service Workers y Estrategias de Cacheo PWA

```text
3 Estrategias Principales:

1. Cache-First
   └─ Priority: servir cache instantáneo
   └─ Flow: Service Worker → cache → si hit → return cached
   └─ Si miss → network → fetch → cache update → return
   └─ Best for: versionados static assets, fonts, app shell
   └─ Caveat: content could become stale
   
   ```js
   // Service Worker fetch event
   event.respondWith(
     caches.match(request).then(response => {
       if (response) return response;
       return fetch(request).then(networkResp => {
         caches.open(cacheName).then(cache => {
           cache.put(request, networkResp.clone());
         });
         return networkResp;
       });
     })
   );
   ```

2. Network-First (o Network-First con timeout)
   └─ Priority: siempre datos fresh
   └─ Flow: Service Worker → fetch network → si ok → cache + return
   └─ Si network fail → cache → return cached (fallback)
   └─ Best for: HTML personalizado, auth-gated APIs
   
   ```js
   event.respondWith(
     fetch(request).then(networkResp => {
       caches.open(cacheName).then(cache => {
         cache.put(request, networkResp.clone());
       });
       return networkResp;
     }).catch(() => caches.match(request))
   );
   ```

3. Stale-While-Revalidate (la más balanceada)
   └─ Priority: velocidad + freshness balance
   └─ Flow: Service Worker → cache → return cached immediately
   └─ Simultáneamente: network fetch → update cache
   └─ Best for: product pages, blog posts, public CSS
   └─ "One visit behind" freshness

   ```js
   event.respondWith(
     caches.match(request).then(cachedResp => {
       if (cachedResp) {
         // Fetch fresh data in background
         fetch(request).then(networkResp => {
           caches.open(cacheName).then(cache => {
             cache.put(request, networkResp.clone());
           });
         });
         return cachedResp;
       }
       // No cache → fetch from network
       return fetch(request);
     })
   );
   ```

### Preconnect, Preload, Prefetch, DNS-Prefetch: Cuándo Usar (2025)

| Hint | Cuándo Usar | Ahorro Típico 2025 | Riesgo |
|---|---|---|---|
| **preconnect** | 2-3 orígenes críticos (CDN, auth, fonts) | 100-300ms mobile, 30-80ms fixed | Socket cerrado después de ~10s sin uso |
| **dns-prefetch** | Orígenes menos críticos, fallback a preconnect | 20-120ms cold resolver | Ignorado si connection limit reached |
| **preload** | 1-3 recursos críticos para current page (LCP font) | Descubre 200-500ms LCP | Mal uso desperdicia bandwidth |
| **prefetch** | Recursos para next navigation (confidence high) | Prioridad baja, bandwidth mínimo | Demasiado preload degrade performance |
| **fetchpriority** | Ajuste fino después de discovery | Varía, optimiza order de fetch | Requiere HTML parse first |

### Ejemplo Óptimo 2025

```html
<head>
  <!-- Critical connection -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://cdn.example.com" crossOrigin>
  
  <!-- Critical resources preload -->
  <link rel="preload" href="/fonts/inter.woff2" as="font" type="font/woff2">
  <link rel="preload" href="/hero.webp" as="image" fetchpriority="high">
  <link rel="preload" href="/critical.css" as="style">
  
  <!-- DNS prefetch for third-parties -->
  <link rel="dns-prefetch" href="https://cdn.analytics.com">
  
  <!-- Prefetch for likely next page -->
  <link rel="prefetch" href="/about.html">
</head>
<body>
  <!-- Hero image con fetchpriority explícito -->
  <img src="/hero.webp" alt="Hero" fetchpriority="high">
</body>
```
```

Fuentes:
- https://tappwa.com/blog/service-worker-caching-strategies
- https://nbellocam.dev/blog/caching-strategies
- https://www.matthewedgar.net/blog/preload-prefetch-fetchpriority-preconnect
- https://generalistprogrammer.com/glossary/resource-hints
- https://atomicglue.co/glossary/preload-prefetch-preconnect
- https://blog.blazingcdn.com/en-us/resource-hints-with-a-cdn-preconnect-dns-prefetch-preload
```

---

## 6. Ciclo de Vida de Componentes React y React Compiler 2025

### Montaje: Efectos y Orden de Ejecución

```text
Fase de Mount (Component Creation):

1. Render Phase
   └─ React llama al componente function
   └─ VDOM generado (virtual DOM tree)
   └─ Comparación con VDOM anterior (reconciliation)

2. Commit Phase (DOM mutations + effects)
   └─ React inserta nodos DOM nuevos en el árbol
   └─ Order de execution crítico:

   ```text
   [UseLayoutEffect (síncrono, antes paint)]
   │
   ├── Child useLayoutEffect
   ├── Sibling useLayoutEffect
   ├── Parent useLayoutEffect
   │
   ▼
   [Browser Paint (UI becomes visible)]
   │
   ├── Child useEffect (asíncrono, después paint)
   ├── Sibling useEffect
   ├── Parent useEffect
   │
   └── [Commit cleanup functions]
       ├── Child useLayoutEffect cleanup
       ├── Sibling useLayoutEffect cleanup
       ├── Parent useLayoutEffect cleanup
       ├── Child useEffect cleanup
       ├── Sibling useEffect cleanup
       └── Parent useEffect cleanup
   ```

3. useLayoutEffect vs useEffect (orden y timing)

   ```text
   useLayoutEffect:
   └─ Fires SÍNCRONAMENTE después de DOM mutations
   └─ Antes de que el browser paint la pantalla
   └─ Bloquea el paint hasta completar
   └─ Casos de uso: mediciones de DOM, scroll position, tooltips positioning
   └─ No corre en el servidor (React warns)
   
   useEffect:
   └─ Fires ASÍNCRONAMENTE después de browser paint
   └─ El usuario ya ve el UI inicial
   └─ No bloquea el paint
   └─ Casos de uso: data fetching, subscriptions, analytics, setTimeout
   └─ Recomendación: preferir useEffect a menos que necesites pre-paint measurements
   ```

4. Mount Order Diagram (from orderfactory.com article):

   ```text
   App Render Start
   └─ Parent Render Start
   │    └─ Child Render Start
   │         └─ Child useMemo
   │         └─ Child Render End
   │         └─ Child useLayoutEffect (if present)
   │         └─ Sibling Render Start
   │              └─ Sibling useMemo
   │              └─ Sibling Render End
   │              └─ Sibling useLayoutEffect (if present)
   │         └─ Parent useLayoutEffect (if present)
   │         └─ Child useEffect (if present)
   │         └─ Store state on mount: {…}
   │    └─ Parent useMemo
   │    └─ Parent Render End
   └─ App useEffect
   ```

### Cuándo Vuelve a Renderizar React (Reconciliation)

```text
Trigger de Re-render:

1. State change (useState, useReducer)
   └─ setState() llamado
   └─ Componente re-ejecutado
   └─ VDOM generado nuevo

2. Parent re-render
   └─ Si parent re-renderiza → children re-renderizan (a menos que memo)
   └─ Cambio de contexto (Context API)

3. Force update
   └─ this.forceUpdate() (clases)
   └─ key changes en hijos

4. Parent re-render con mismo props
   └─ Hijo re-renderiza sí no usa React.memo / useMemo / useCallback

Bailout Conditions (cuándo React SALTA re-render):

1. React.memo con props estables
   └─ Si props son === (referencia misma) → bailout
   └─ Evita re-renderizar hijo innecesario

2. useMemo devuelve valor cached
   └─ Si dependencies son === (mismo reference) → valor cached usado
   └─ Evita recomputación costosa

3. useCallback devuelve función cached
   └─ Si dependencies son === → misma función reference
   └─ Pasar a hijos memoizados evita re-render

4. React Compiler 1.0 (Oct 2025+)
   └─ Automatic memoization at build time
   └─ Bailout when code violates Rules of React
   └─ No necesita useMemo/useCallback manual en mayoría de casos
```

### React Compiler 1.0 (2025): Qué Automatiza

```text
React Compiler v1.0 (stable desde octubre 2025):

1. Qué AUTOMATICAMENTE memoiza (ya no necesitas useMemo/useCallback):

   ```text
   ✅ Calculations costosas en render
   ✅ Stable function references pasadas a hijos
   ✅ JSX expressions con props variables
   ✅ Inline arrows escritas en JSX
   ✅ Valores definidos después de early returns
   ✅ Objetos y arrays creados en el componente
   ```

2. Qué NO memoiza (sigue siendo manual):

   ```text
   ❌ useEffect dependencies (el compiler no toca effects)
   ❌ Side-effects during render (compiler bail out)
   ❌ Mutaciones in-place de props/state
   ❌ Lectura de variables globales mutables durante render
   ❌ Accesos inseguros a refs durante render
   ```

3. **Technical Mechanics**:

   ```text
   1. Análisis de Flujo de Control (CFG)
      └─ Compiler parses cada componente React
      └─ Builds CFG: control flow graph
      └─ Identifica qué valores dependen de qué inputs
   
   2. Memoization Insertion (granular)
      └─ No solo wrap component en React.memo
      └─ Inserta memoización en nivel de expresión individual
      └─ Ejemplo: const filtered = useMemo(() => items.filter(...), [items])
      └─ El compiler genera código equivalente automáticamente
   
   3. Bailout Conditions (seguridad)
      └─ Si code violates React rules → compiler skips optimization
      └─ Application continúa en modo no-compiled (funciona)
      └─ ESLint rules help pre-flight auditing
   ```

4. **Migration Guide 2026**:

   ```text
   ✅ Default: No usar useMemo/useCallback
   ✅ Confiar en el Compiler primero
   ✅ Existing useMemo/useCallback: no los quites apresuradamente
   ✅ Si compiler bail out: auditar semántica antes de cambiar
   ✅ Para identidad exacta: mantener escape hatch explícito
   
   Situations to keep manual memoization:
   - Compiler bailout that can't be refactored
   - Interfacing with legacy systems
   - Exact reference equality needed (useRef alternative)
   - Shared expensive computations (global cache vs compiler)
   ```

5. **Reconciliation Deep Details**:

   ```text
   How React decides what to update:

   1. VDOM diffing (O(n) algorithm, not O(2^n))
      └─ Top-down traversal
      └─ Keys help identify same-element identity
      └─ Without keys: O(n³) behavior en worst case
   
   2. Bailout with memo
      └─ Si componente padre re-renderiza
      └─ Hijo memoizado con props === → bailout, no re-render
      └─ Hijo sin memo → re-render obligatorio
   
   3. Keys requirement
      └─ Estable identidad entre renders
      └─ <li key={id}> → React puede reusar DOM node
      └─ Sin keys → React descarta y recrea DOM
      └─ Warning: keys deben ser únicos entre siblings
   
   4. Fiber architecture
      └─ Cada nodo VDOM → Fiber node
      └─ Linked list structure: memoizedState → linked list of hooks
      └─ Hook order: useState → useEffect → useMemo (fiber level)
      └─ Reconciliation walks fiber tree, not VDOM tree
   ```

Fuentes:
- https://easyinterview.me/blogs/the-interview-questions-that-matter/react-advanced-interview-guide
- https://yagyaraj234.medium.com/hooks-explained-reactjs-0d355a8fd4f1
- https://prepstack.co.in/blog/react-senior-interview-questions-hooks-reconciliation-fiber-performance-deep-answers
- https://ggprompts.com/architecture/react
- https://dev.to/parsajiravand/react-compiler-10-what-usememo-you-can-delete-hgm
- https://dev.to/parsajiravand/react-compiler-10-what-usememo-you-can-delete-hgm
- https://www.devlogjournal.blog/2026/05/react-compiler-in-2026-stop-using.html
- https://coldfusion-example.blogspot.com/2026/02/do-you-still-need-usememo-in-2026-react.html
- https://www.codewithseb.com/blog/react-compiler-deep-dive-automatic-memoization-guide
- https://ncctcr.com/blog/react-compiler-auto-memoization
- https://bestpractic.org/blog/react-weekly-compiler-memoization
- https://www.refontelearning.com/blog/react-compiler-production-assessment