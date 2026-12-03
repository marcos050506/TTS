# VozLatam · Estudio de voz — notas de diseño

> Capa visual e interactiva del **flujo único** del MVP (elegir voz → escribir texto → sintetizar →
> reproducir → descargar). No se tocó el contrato de datos (`src/lib/api.ts`, `src/types.ts`) ni el flujo funcional.

## 1. Dirección visual

**"Estudio cálido".** Un cuarto de grabación al atardecer: tinta cálida (no negro puro), mucho aire y un único
acento **ámbar «ember»** que evoca la luz de una cabina y el sol caribeño. Identidad cubana/LatAm sugerida por
la calidez y la tipografía, sin caricatura (sin palmeras, sin banderas, sin verde/rojo de bandera).

- **Sobrio y cohesivo**: superficies en capas, hairlines suaves, sin "card soup".
- **Un solo lugar para el riesgo**: el ámbar (botón principal, onda, marca). Todo lo demás queda en calma.

## 2. Palette (tokens, no colores sueltos)

Todo vive como variables HSL en `src/app/globals.css` y se expone en `tailwind.config.ts`
(`hsl(var(--token))`). **Dark y light comparten la misma lógica.**

| Token | Light | Dark | Uso |
|---|---|---|---|
| `--background` | papel cálido `40 38% 98%` | cuarto `26 15% 7%` | lienzo |
| `--surface` / `--card` | blanco tibio | superficie elevada | paneles |
| `--foreground` | tinta cálida `28 24% 12%` | `36 28% 93%` | texto |
| `--primary` (ember) | ámbar profundo `26 82% 34%` | ámbar `33 90% 60%` | CTA, foco, onda, marca |
| `--muted-foreground` | `30 12% 40%` | `34 12% 66%` | texto secundario |
| `--success` / `--warning` / `--destructive` | saturados y oscuros | luminosos | estados del motor y del texto |

Contraste revisado para **WCAG 2.1 AA** (texto ≥ 4.5:1). En light el ámbar se oscurece para servir tanto de
relleno de botón (con texto claro) como de color de texto; en dark se aclara (con texto oscuro).

## 3. Tipografía

- **Marca / titulares — Fraunces** (serif old-style variable, vía `next/font/google`): cálida, con carácter,
  nada de plantilla.
- **Interfaz / cuerpo — Geist** (local, ya incluido).
- **Datos / cifras — Geist Mono** (`tabular-nums`): latencias, contadores, tiempos del reproductor.

## 4. Movimiento (Framer Motion)

Sutil y con propósito (entrada 200–500 ms, `cubic-bezier(0.16, 1, 0.3, 1)`):

- **Orquestación de entrada**: héroe y workspace aparecen escalonados (`staggerContainer` + `fadeUp`).
- **Transiciones de estado**: `AnimatePresence` para los ejemplos y la aparición del resultado/alertas.
- **Feedback del reproductor**: botón de play redondo, igualador animado en la fila que suena, anillo pulsante.
- **Reduced motion**: `MotionConfig reducedMotion="user"` + bloque `prefers-reduced-motion` en CSS. Sólo
  quedan fundidos; se desactivan desplazamientos, escalas y bucles.

## 5. Flujo único y estados

- **Raíl de pasos** (`FlowRail`) siempre visible: 1 Voz · 2 Texto · 3 Sintetizar · 4 Escuchar · 5 Descargar,
  con estado *pendiente / actual / hecho* (número de paso + check).
- **Estados cubiertos**: catálogo cargando (skeletons), catálogo caído (tarjeta de error + Reintentar),
  voz sin elegir, sin texto, **sintetizando** (spinner + onda fantasma), **listo** (reproductor + toast),
  **error** de síntesis (`role="alert"`).
- **Estado del motor** (`EngineStatusBadge`): *Motor de prueba* (mock) · *Motor conectado* · *Motor caído* ·
  *Comprobando…*. Icono + punto + texto (nunca sólo color) y tooltip con instrucciones de recuperación.

## 6. Reproductor y descarga

- WaveSurfer en ámbar; altura 84, barras redondeadas; play/pausa, ±5 s, silenciar, tiempo y **Descargar**.
- **Descarga cross-origin resuelta**: el backend está en otro origen (`localhost:8000`), donde el atributo
  `download` de `<a>` se ignora. `src/lib/download.ts` hace `fetch` → `blob` → object URL → `<a download>`,
  y se libera la URL tras usarla. (El backend además envía `Content-Disposition: attachment`.)

## 7. Accesibilidad

- Foco visible global (`:focus-visible`, anillo ámbar) y estados `aria-pressed` / `aria-busy` / `aria-live`.
- Controles con `aria-label`; lista, sliders y filtros etiquetados; navegación por teclado.
- Nunca se transmite estado sólo por color (siempre icono/texto + color).
- Contraste AA revisado en ambos temas.

## 8. Responsive

- Móvil: una columna; héroe fluido; lista de voces con scroll propio.
- Tablet/desktop: workspace en 12 columnas (voz 4 / flujo 8); el panel de voz se pega (`sticky`) y scrollea
  por dentro. Header fijo con `backdrop-blur` (sólo en el elemento sticky).
