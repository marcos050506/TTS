# VozLatam Web — MVP Studio

Frontend Next.js 14 (App Router) para el flujo único de síntesis de voz:
**elegir voz → escribir texto → sintetizar → reproducir → descargar WAV**.

## Stack

- **Next.js 14** (App Router) + **TypeScript**
- **Tailwind CSS** + **shadcn/ui** (button, card, input, textarea, slider, badge, skeleton, sonner, tabs, tooltip)
- **WaveSurfer.js** para waveform y reproducción
- **@tanstack/react-query** para data fetching
- **Zustand** para estado global (preparado para uso futuro)

## Estructura (FSD ligero)

```
src/
├── app/                    # Rutas Next.js (App Router)
│   ├── layout.tsx         # Layout raíz + metadata
│   ├── page.tsx           # Página principal (Studio)
│   └── globals.css        # Estilos globales + Tailwind
├── components/ui/         # Componentes shadcn/ui
├── features/studio/       # Feature "Studio" (flujo único)
│   ├── Studio.tsx         # Componente principal orquestador
│   ├── VoiceSelector.tsx  # Grid de voces con preview ▶
│   ├── TextComposer.tsx   # Textarea + sliders speed/seed + presets cubanos
│   ├── SynthesizeButton.tsx # Botón con estados idle/synthesizing/ready/error
│   ├── AudioPlayer.tsx    # WaveSurfer + play/pause/seek + descargar
│   └── EngineStatusBadge.tsx # Badge mock/conectado/caído con tooltip
├── lib/
│   ├── api.ts             # Cliente API tipado (NEXT_PUBLIC_API_BASE)
│   └── utils.ts           # Utilidades (cn para classnames)
└── types.ts               # Tipos TypeScript (Voice, SynthesizeRequest/Response, Health, EngineStatus)
```

## Comandos

```bash
# Instalar dependencias
npm install

# Desarrollo (http://localhost:3000)
npm run dev

# Build de producción
npm run build

# Lint (ESLint + TypeScript)
npm run lint

# Iniciar servidor de producción
npm start
```

## Variables de entorno

Crea un archivo `.env.local` en `web/`:

```env
# URL base del backend FastAPI (default: http://localhost:8000)
NEXT_PUBLIC_API_BASE=http://localhost:8000
```

El cliente API (`src/lib/api.ts`) usa esta variable para construir las URLs:
- `GET /api/v1/health` → estado del motor
- `GET /api/v1/voices` → catálogo de voces
- `GET /api/v1/voices/{id}/ref` → preview de referencia (WAV)
- `POST /api/v1/synthesize` → sintetizar texto
- `GET /api/v1/audio/{job_id}.wav` → descargar/streaming WAV

## Flujo único (UX §7)

1. **Selección de voz**: Grid de tarjetas con nombre, split (train/held-out) y botón ▶ para preview del `ref_url`. Filtro train/held-out.
2. **Compositor**: Textarea con contador ≤500 chars, presets de ejemplo en español cubano, sliders velocidad (0.5–2.0x) y semilla (0 = aleatoria).
3. **Sintetizar**: Botón con estados visuales (idle/synthesizing/ready/error), muestra motor activo y latencia.
4. **Reproductor**: WaveSurfer con waveform, play/pausa/seek ±5s, volumen, botón **Descargar WAV**.
5. **Estados**: Badge de estado del motor (mock/conectado/caído) con tooltip explicativo. Mensajes claros si el motor está caído (instrucciones para Colab/ngrok o usar mock).

## Backend esperado

El frontend espera un backend FastAPI en `NEXT_PUBLIC_API_BASE` con el contrato §3:

- `GET /api/v1/health` → `{status, engine, engine_ready, version}`
- `GET /api/v1/voices` → array de `Voice`
- `POST /api/v1/synthesize` → `{voice_id, text, speed?, seed?}` → `SynthesizeResponse`
- `GET /api/v1/audio/{job_id}.wav` → WAV mono PCM16 24 kHz

Motor intercambiable: `mock` (offline, default) o `cosyvoice` (Colab/Kaggle + ngrok).

## Accesibilidad

- Navegación por teclado completa
- `aria-label` en botones y controles
- Focus visible (Tailwind `focus-visible:ring`)
- Contraste AA (shadcn/ui default)
- Idioma: español (ES)

## Notas

- **Sin pulido de diseño final**: UI funcional y ordenada; un diseñador hará el pase visual después.
- **Manejo de errores**: El cliente muestra estados de error claros si el backend no está disponible.
- **Privacidad**: Sin telemetría externa. El audio de referencia nunca sale a APIs de terceros.