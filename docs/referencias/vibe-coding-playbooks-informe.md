# VIBE CODING PRÁCTICO AVANZADO: Playbooks Operativos Reales (2025-2026)

*Informe denso con configuraciones concretas, ejemplos y URLs. Sin definiciones teóricas.*

---

## 1. PLAYBOOKS POR HERRAMIENTA CON CONFIGURACIONES CONCRETAS

### 1.1 Claude Code

#### Estructura óptima de CLAUDE.md (ejemplos reales)

**Minimal CLAUDE.md (ejemplo real - 82 líneas):**
```markdown
# Mi Proyecto

## Stack
- Language: TypeScript
- Framework: Next.js 14
- Database: PostgreSQL
- Testing: Jest + Testing Library

## Comandos clave
- `dev`: `next dev`
- `build`: `next build`
- `test`: `jest`
- `lint`: `biome check .`
- `typecheck`: `tsc --noEmit`

## Reglas críticas (NUNCA romper)
- Nunca commitear archivos .env
- Nunca modificar configuración de producción sin revisión
- Siempre usar `pnpm` (no npm ni yarn)
- Los componentes deben ser puros salvo que se indique lo contrario

## Convenciones
- Componentes en `src/components/`, utils en `src/utils/`
- Los hooks deben tener prefijo `use-`
- Los nombres de archivos en kebab-case para páginas, PascalCase para componentes

## Estructura de skills
- `.claude/skills/` - Skills personalizadas por dominio
- `.claude/rules/` - Rules .mdc con globs específicos

## Skills y hooks (ver .claude/settings.json)
```
```

#### Hooks configurables (ejemplos JSON de hooks de lint/test)

**settings.json con hooks PostToolUse (ejemplo real - 3 hooks):**
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write",
        "hooks": [
          {
            "type": "command",
            "command": "echo '📝 Escritura detectada: $PATH' >> /tmp/claude-activity.log",
            "timeout": 2000
          }
        ]
      },
      {
        "matcher": "Edit",
        "hooks": [
          {
            "type": "command",
            "command": "biome check --write $PATH 2>&1 >> /tmp/claude-activity.log",
            "timeout": 5000
          }
        ]
      },
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "echo '🔧 Ejecución bash: $COMMAND' >> /tmp/claude-activity.log",
            "timeout": 2000
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Bash|Write|Edit",
        "hooks": [
          {
            "type": "assert",
            "assertion": "not $INPUT.command.includes('rm -rf /')",
            "message": "Comando peligroso bloqueado por política de seguridad"
          }
        ]
      }
    ]
  }
}
```

**Cuándo usar --dangerously-skip-permissions:**
- ✅ CUANDO: Instalando dependencias en un nuevo proyecto sin package manager configurado, o cuando el agente necesita crear directorios en rutas no estándar
- ❌ NO CUANDO: Modificando archivos de configuración de producción, escribiendo rutas críticas, o cuando el workspace tiene permisos restrictivos configurados
- **Regla práctica**: Solo usarlo cuando el 100% del código es nuevo y no hay producción involucrada. Para proyectos existentes, siempre configurar permisos adecuados.

#### Plan mode workflow real
1. `/plan` - Claude Code propone un plan estructurado
2. Revisar y aprobar el plan
3. `/execute` - Ejecutar paso a paso con validaciones intermedias
4. `/compact` - Resetear sesión cuando el contexto se contamina (>200 líneas efectivas)
5. Resetear sesión cuando: el agente empieza a repetirse, comete el mismo error 2 veces, o el contexto supera las 40K tokens

#### Comandos slash útiles
- `/plan` - Proponer plan de trabajo
- `/compact` - Limpiar contexto, mantener solo lo esencial
- `/review` - Revisar cambios recientes
- `/docs` - Cargar documentación del proyecto
- `/context` - Ver qué se está cargando en el contexto

#### Contextos: /compact, /clear, cuándo resetear
- `/compact` - Mantiene la esencia, elimina conversaciones largas. Usar cuando la sesión lleva >30 minutos o 5+ herramientas usadas.
- `/clear` - Borra todo el contexto. Usar solo cuando el agente se pierde completamente o hay cambios drásticos en la dirección.
- **Resetear sesión** cuando: el agente deja de seguir CLAUDE.md, comete errores sistemáticos, o el contexto de conversación supera las 50 líneas efectivas.

---

### 1.2 Cursor

#### .cursor/rules (*.mdc rules) - ejemplos reales por dominio

**Estructura de directorio por capas:**
```
.project-root/
├── .cursor/
│   └── rules/
│       ├── 01-code-style.mdc          # Siempre aplicable
│       ├── 02-frontend.mdc            # Glob: app/**, *.{tsx,jsx}
│       ├── 03-backend.mdc             # Glob: server/**/*.{ts,js}
│       ├── 04-testing.mdc             # Glob: tests/**/*
│       └── 05-security.mdc            # Glob: **/*.{ts,js}
```

**01-code-style.mdc (siempre apply):**
```mdc
---
description: Convenciones de código consistentes
globs: always
alwaysApply: true
---
# Estilo de Código

- **Tipado estricto**: Usar TypeScript con `strict: true` en tsconfig
- **Componentes funcionales**: Preferir `const Componente = () =>` sobre funciones con clase
- **Tailwind CSS**: Usar clases `sm:` `md:` `lg:` para responsive, nunca estilos inline
- **Nombres**: camelCase para variables, PascalCase para componentes, UPPER_SNAKE_CASE para constantes
- **Errores**: Usar `try/catch` con manejo apropiado, nunca `console.error` sin contexto
```

**02-frontend.mdc (frontend específico):**
```mdc
---
description: Rules for React/Next.js frontend components
globs: app/**, *.{tsx,jsx}
alwaysApply: true
---
# Componentes Frontend

- **Siempre usar Tailwind** para styling (nunca CSS puro o styled-components a menos que esté documentado)
- **Framer Motion** para animaciones: `variant` objects deben estar en un archivo separado `variants.ts`
- **Accesibilidad**: Cada componente debe tener `aria-label` o `aria-labelledby` cuando no hay texto visible
- **Testing**: Componentes deben tener archivo `__tests__/Componente.test.tsx` con tests de render y interacción básica
- **Data fetching**: Usar `useSWR` o `useQuery` de React Query, nunca fetch directo en componentes
```

**04-testing.mdc (testing específico):**
```mdc
---
description: Testing conventions for Cursor agent
globs: tests/**/*
alwaysApply: true
---
# Testing

- **Jest + Testing Library** para componentes frontend
- **Tests de unidad** deben cubrir: render, interacción, y props principales
- **Nunca mockear** implementaciones internas; mockear solo interfaces externas (APIs, contextos)
- **Property-based testing** cuando sea posible (usar fast-check para invariantes)
- **Cobertura mínima**: 80% line coverage, 70% branch coverage
- **Tests de regresión visual** con Playwright: `await page.toHaveScreenshot()` baselines commitadas
```

#### Notepads
- **Notepads en Cursor**: Archivos `.md` en `.cursor/notepads/` que el agente puede leer pero no modificar directamente
- **Uso práctico**: Documentar decisiones arquitectónicas, lista de bugs conocidos, credenciales de entornos (nunca commitadas)
- **Ejemplo**: `notepads/tech-decisions.md` con decisiones tomadas en sesiones anteriores, leído con `@notepads/tech-decisions` en cada nueva sesión

#### Agent mode vs ask mode
| Aspecto | Agent Mode | Ask Mode |
|---------|-----------|----------|
| **Capacidad de edición** | Puede editar archivos, correr comandos, navegar browser | Solo lectura - puede leer archivos y git history |
| **Cuándo usar** | Tareas complejas que requieren múltiples ediciones | Explorar código, responder preguntas específicas |
| **@-mentions** | `@file`, `@folder`, `@docs`, `@git` funcionan para referenciar | Igual, pero el agente no puede cambiar lo referenciado |
| **Background agents** | Se pueden lanzar en segundo plano con `&` o comandos específicos | No applicable |

#### @-mentions (@file @folder @docs @git)
- `@auth.ts` - Incluye el archivo completo en el contexto
- `@src/components/` - Incluye todos los archivos matching el glob
- `@docs/CLAUDE.md` - Incluye la documentación del proyecto
- `@git` - Trae el diff del último commit o rango especificado

**Ejemplo práctico:**
```
@auth.ts @src/components/ Botón de login necesita un nuevo prop `disabled` y el handler de onClick. Por favor implementa.
```

#### Background agents
- En Cursor, se pueden crear agents secundarios que trabajan mientras el agente principal continúa
- **Comando**: `Ctrl+Shift+I` → "Create background agent" o mencionar con `@background`
- **Caso de uso**: Mientras el agente principal implementa un feature, un background agent puede estar corriendo tests o verificando lint

---

### 1.3 Copilot Agent Mode

#### Workflow issue → plan → PR

**Flujo estándar GitHub Copilot Agent:**
1. **Assign issue** - Asignar un issue a Copilot en GitHub
2. **Plan mode** - Copilot propone un plan de ejecución (se revisa primero)
3. **Execution** - Copilot explora código, hace cambios, corre tests
4. **Draft PR** - Se crea un Pull Request draft con los cambios
5. **Review** - El agente o humano revisa el PR
6. **Iterate** - Nuevos cambios si el review lo requiere
7. **Merge** - Fusionar cuando todo pasa

**Ejemplo real de .github/copilot-instructions.md:**
```markdown
# Custom Instructions for GitHub Copilot

## Project Context
- **Stack**: React + TypeScript + Node.js
- **Database**: Prisma ORM with PostgreSQL
- **Deployment**: Vercel + CI/CD GitHub Actions

## Code Conventions
- Usar `interface` en lugar de `type` para props de componentes
- Los hooks deben tener prefijo `use-`
- Errores con `throw new Error(`mensaje`)`
- Commit messages en formato Conventional Commits

## Path-Specific Instructions
### src/components/**
- Siempre crear tests con Jest + Testing Library
- Usar React Query para data fetching
- Maximum 100 lines por componente

### prisma/**
- Los migrations deben tener descripción clara
- Nunca generar migrations en producción sin review

## Review Instructions
- **CodeRabbit** para revisiones automáticas
- **Semgrep** para security scanning en cada PR
- **Cobertura mínima**: 80% en código modificado
- **Bloquear merge** si hay warnings de seguridad (Semgrep critical/high)
```

#### Instrucciones por ruta (.github/instructions/**/*.instructions.md)
- **Repository-wide**: `.github/copilot-instructions.md` - Convenciones generales, reglas de review
- **Path-specific**: `.github/instructions/feature-x.instructions.md` - Reglas que aplican solo cuando el agente trabaja en `feature-x/`
- **Example**: `.github/instructions/api.instructions.md` solo se carga cuando el agente trabaja en endpoints API

**Ejemplo path-specific:**
```markdown
# API Development Conventions

globs: api/**, routes/**, **/*.{ts,js}

- Usar Zod para validación de schemas
- Los endpoints deben retornar `json` con status 200/400/500
- Tests con SuperTest, cubrir status codes y mensajes de error
- Rate limiting en endpoints públicos
```

---

## 2. GESTIÓN DE PROYECTOS GRANDES CON AGENTES

### Evitar el caos en codebases que crecen

#### Milestone docs / plan.md vivos
- **Plan.md**: Documento vivo que se actualiza después de cada milestone. Contiene:
  - Decisiones tomadas y por qué
  - Alternativas rechazadas con razones
  - Estado actual de cada tarea
  - Próximos pasos concretos
- **Milestone docs**: `docs/milestone-001.md`, `docs/milestone-002.md`, etc.
- **Actualización automática**: Después de cada sesión, el agente debe escribir un resumen al plan.md

#### Estructura de specs
```
docs/specs/
├── 001-authentication/
│   ├── spec.md          # What and why
│   ├── acceptance.md    # Criteria testables
│   └── decisions.md     # Technical decisions
├── 002-payment-integration/
│   ├── spec.md
│   └── acceptance.md
└── README.md          # Índice general
```

**spec.md template:**
```markdown
# Spec: Authentication

## Objetivo
Qué problema resuelve y el valor empresarial.

## Límites
- Lo que NO incluye este spec
- Dependencias externas

## Acceptance Criteria
- [ ] Users can login with email/password
- [ ] Tokens are JWT with expiry
- [ ] Refresh token flow works
- [ ] Password reset flow works

## Technical Decisions
- Using NextAuth.js v5
- Tokens stored in httpOnly cookies
- Rate limiting: 5 attempts/minute
```

#### Onboard un agente a un codebase existente (exploración dirigida)
1. **Fase 1 - Mapeo**: Ejecutar `/michi-explore` o equivalente
   - Tech mapper: stack, frameworks, dependencies
   - Architecture mapper: patterns, layers, data flow
   - Quality mapper: conventions, testing practices
   - Concerns mapper: technical debt, risk areas
2. **Fase 2 - AGENTS.md**: Crear/actualizar `.planning/codebase/AGENTS.md`
   - Convenciones observadas
   - Rutas críticas
   - Comandos útiles
   - Areas de riesgo
3. **Fase 3 - Primeros tasks**: Tasks pequeñas y bien definidas
   - Tamaño: 1-4 horas o bajo ~10 archivos
   - Contratos claros (inputs/outputs)
   - Criterios de verificación explícitos

#### Límite de tamaño de tarea (qué cabe en una sesión)
- **Óptimo**: 1-4 horas de trabajo concentrado
- **Límite suave**: ~10 archivos modificados o 3K líneas de cambio
- **Límite duro**: >20 archivos o el agente empieza a perder el hilo
- **Señal de over-limit**: El agente empieza a repetirse, comete errores de contexto, o pide "un poco más de tiempo"

#### Dividir un épico en sesiones encadenadas con handoffs
**Handoff artifact (formato hatch3r):**
```markdown
# Handoff: Feature Authentication

## Completed in this session
- [x] Login form component
- [x] Auth context setup
- [x] Basic validation

## Open questions
- Should we use session or JWT? (decision pending)

## State to preserve
- Auth context API: `useAuth()` returns { login, logout, user, loading }
- Session storage: localStorage with key "auth-token"
- Last tested: login works with valid credentials

## Next session should start with
1. Decide auth mechanism (JWT vs session)
2. Implement refresh token flow
3. Add password reset endpoint

## Artifact location
- `.hatch3r/handoffs/active/auth-handoff.md`
```

**Fractal epic structure (michi.tools):**
- **Explore**: Mapear códigobase, superficie suposiciones
- **Brainstorm**: Descomponer en milestones
- **Plan**: Plan doc por milestone con criterios de aceptación
- **Execute**: Sesión con disciplina Change → Test → Iterate
- **Verify**: Revisar criterios de aceptación uno por uno
- **Document**: Debrief que captura learnings al journal

#### Hacer que el agente actualice la documentación del propio proyecto
- **Skills de auto-documentación**: `self-documenting` skill (Claude Code), `doc-upkeep` (Claude Code)
- **Evolving CLAUDE.md**: Hace que CLAUDE.md crezca de forma saludable con hooks automáticos
- **Pensieve**: Knowledge graph que se auto-alimenta con cada commit
- **Worklow práctico**: Al final de cada cambio, el agente ejecuta `/doc-upkeep-audit` o equivalente

**Ejemplo workflow auto-documentation:**
```
1. Agent makes code change
2. Agent runs: /doc-upkeep-audit
3. Audit reports: "3 docs updated: CLAUDE.md, AGENTS.md, README.md"
4. Agent commits docs alongside code
5. PR includes both code + doc changes
```

---

## 3. DEBUGGING LOOPS CON AGENTES

### Técnica: pegar errores del runtime, pedir que el agente reproduzca el error primero

**Workflow probado:**
1. **Capture runtime evidence**: Stack trace, logs, consola output
2. **Ask agent to reproduce**: "Reproduce this error first, show me the exact output"
3. **Write failing test**: "Write a test that captures this bug behavior"
4. **Only then**: "Fix the implementation"
5. **Verify**: "Run the test and confirm it passes"

**Ejemplo práctico:**
```
Error: "Cannot read property 'email' of undefined at User.authenticate"

1. Pegar el stack trace completo al agente
2. "Reproduce this error first. Ejecuta: pnpm test auth-test -- -u 3"
3. Agente reproduce el error y muestra output
4. "Write a failing test that captures this behavior"
5. Agente escribe test que falla
6. "Now fix the implementation, run the test until it passes"
7. Agente arregla código y confirma test verde
```

### Estrategia "repro antes que fix"
- **Nunca** permitir que el agente toque código sin haber reproducido el error primero
- **Test before fix**: Escribir test que falle con el código actual y pase con el arreglado
- **Document root cause**: El test sirve como documentación de qué fallaba y por qué se arregló
- **Prevent regression**: El test evita que el bug reaparezca

### Usar el agente para escribir el test que falla y luego arreglar
```
Flujo completo:
1. "Aquí hay un error runtime. Escribe un test unitario que falle con el código actual"
2. Agente escribe test → test falla (rojo)
3. "Ahora arregla el código para que el test pase"
4. Agente modifica implementación → test pasa (verde)
5. "Confirma que el test captura el comportamiento y no la implementación"
6. Verificación manual del test
```

### Debugging de UI con screenshots (herramientas: Playwright MCP, browser tools)
- **Playwright MCP**: `browser_take_screenshot`, `browser_snapshot` (accessibility tree)
- **Visual feedback loop**:
  1. Agent implements UI change
  2. Agent navigates to running app
  3. Agent takes screenshot with `browser_take_screenshot`
  4. Agent checks `browser_console_messages` for errors
  5. Agent reports: "Button visible, no console errors, layout OK at 390x844"
- **Playwright test integration**: Capturar baselines con `toHaveScreenshot()`, revisar diffs en CI

### Logs estructurados para dar contexto al agente
- **Formato JSON de logs**:
```json
{
  "timestamp": "2026-01-15T10:30:00Z",
  "level": "error",
  "message": "Database connection failed",
  "context": "UserAuthService.connect()",
  "correlationId": "req-abc123"
}
```
- **Campos obligatorios**: timestamp, level, message, context, correlationId
- **Beneficio**: El agente puede filtrar, agrupar y entender la estructura de fallos rápidamente
- **Integración**: Winston (Node), structlog (Python), o formato similar en cualquier stack

---

## 4. UI/UX CON AGENTES

### Iteración visual con screenshots
**Workflow visual iteration:**
1. **Reference screenshot**: Diseño Figma o screenshot de pantalla existente
2. **Agent implementation**: Agente crea componente/feature
3. **Screenshot comparison**: 
   - `browser_take_screenshot` vs reference
   - Playwright `toHaveScreenshot` baseline diff
4. **Agent iteration**: Agente ajusta basado en feedback visual
5. **Repeat** hasta que la visual coincida

**Herramientas:**
- **ProofShot**: `proofshot start --run "npm run dev" --port 3000` → screenshots, video, HTML viewer
- **Playwright MCP**: Nativo en Claude Code, configurables en Cursor/Copilot
- **Argos CI**: Visual regression en cada PR con baselines commitadas

### Design systems como constraints (darle tokens/componentes al agente)
- **Dar tokens del design system**: Colores, radios, espaciado como variables nombradas
- **Componente library**: Importar desde `@/components/ui` en lugar de generar desde cero
- **Constraint prompts**: "Usar exclusivamente los componentes de shadcn/ui disponibles en lib/components/ui/"
- **Token naming**: `color-primary`, `radius-md`, `spacing-4` en lugar de colores/valores arbitrarios

**Ejemplo prompt con design system constraints:**
```
Implementa el componente de tarjeta de perfil usando exclusivamente:
- Colores: `color-primary`, `color-primary-foreground` del design system
- Radios: `radius-md` 
- Espaciado: `spacing-4`, `spacing-6` del sistema de espaciado
- Componentes: `Avatar`, `Button` de shadcn/ui
- No usar estilos inline ni clases CSS personalizadas
```

### Cómo pedir que respete el design system existente
1. **Explicit list**: "Usar estos 5 componentes: Button, Input, Card, Avatar, Badge"
2. **Import path**: "Importar desde `@/components/ui/`, no generar nuevos"
3. **Token references**: "Los colores son `var(--color-primary)` no `#3b82f6`"
4. **Visual reference**: "Screenshot de la pantalla de referencia en `/tmp/reference.png`"
5. **Design system doc**: Enlazar a `docs/design-system.md` con todas las reglas

### Herramientas de visual iteration
- **v0.sh**: Genera UI desde prompts, iteración visual rápida
- **builder.io**: Visual building with design system constraints
- **Cursor + Playwright**: Iteración con screenshots y baselines
- **Claude Code + screenshot MCP**: Loop visual completo

---

## 5. TESTING DEL CÓDIGO GENERADO POR IA

### Estrategias

#### Pedir tests primero
- **Prompt pattern**: "Escribe los tests primero, luego el código que los haga pasar"
- **Benefit**: El agente diseña la implementación alrededor de los tests, no al revés
- **Ejemplo**: 
  ```
  "Primero escribe 3 tests unitarios para la función de cálculo de impuestos.
  Después implementa la función. Los tests deben fallar antes de implementar."
  ```

#### Property-based testing
- **Hypothesis (Python)**: `from hypothesis import given, strategies as st`
- **fast-check (TypeScript/JavaScript)**: `import { given, check } from 'fast-check'`
- **Ventaja**: El AI no puede "tunear" el código a inputs específicos
- **Ejemplo property**:
  ```typescript
  // Que el reverse siempre devuelva un array de mismo length
  property('reverse preserves length', arr => {
    expect(reverse(arr)).toHaveLength(arr.length);
  });
  ```

#### Mutation testing para validar calidad de tests generados
- **Tools**: `mutmut` (Python), `StrykerJS` (JS/TS), `PIT` (Java)
- **Run**: En archivos cambiados de PR, no whole codebase
- **Interpretation**: 
  - Kill rate > 70%: Tests good quality
  - Kill rate 40-70%: Tests acceptable, some gaps
  - Kill rate < 40%: Tests need significant improvement
- **Google practice**: Run mutation testing on changed lines during code review

#### Qué cobertura es realista con IA
| Metric | Realistic with IA | Without IA |
|--------|------------------|------------|
| Line coverage | 70-85% | 80-95% |
| Branch coverage | 60-75% | 70-85% |
| Mutation kill rate | 40-60% | 60-80% |
| **Note**: Cobertura alta no significa calidad si tests son "tramposos"

#### Tests de regresión visual
- **Playwright `toHaveScreenshot`**: Baselines commitadas en `tests/**/*.snap`
- **Masking**: Valores dinámicos (timestamps, user-generated content) deben maskearse
- **Viewport**: Probar al menos 2 widths (desktop + mobile)
- **Estados**: Hover, focus, disabled, loading states
- **Never**: Regenerar baselines para "hacer pasar el test"

#### Cómo detectar tests "tramposos" que el agente escribe para pasar (cheating)
**Señales de test tramposo:**
1. **Mocks excesivos**: Mockear todo, hasta implementaciones internas
2. **Tests de implementación**: Testear cómo se implementa, no el comportamiento
3. **Coverage sin significado**: 90%+ coverage pero bugs en producción
4. **Assertions triviales**: `expect(true).toBe(true)` type tests
5. **Test isolation falsa**: Cada test mocka dependencias externas innecesariamente

**Detectores:**
- **Mutation testing**: Si mutants sobreviven, tests no están checking comportamiento real
- **Property-based testing**: Properties que fallan en implementaciones intencionalmente rotas
- **Code review**: Revisor humano pregunta "qué comportamiento testa este test?"
- **Metrics guardrails**: Kill rate floors en CI (ej. < 50% bloquea merge)

**Ejemplo de test "bueno" vs "tramposo":**

```typescript
// ❌ Test tramposo - testa implementación
test('calculateTax', () => {
  const result = calculateTax(1000);
  expect(result).toBe(200); // Hardcoded expected value
});

// ✅ Test bueno - testa comportamiento
test('calculateTax', () => {
  const result = calculateTax(1000);
  expect(result).toBeCloseTo(200, 2); // Business rule, not implementation
});

// ✅ Property test - robusto
property('tax is always positive for positive income', income => {
  const tax = calculateTax(income);
  expect(tax).toBeGreaterThan(0);
});
```

---

## 6. CI/CD PARA CÓDIGO GENERADO POR IA

### Gates recomendados (orden de ejecución)

1. **Lint** - Biome/Oxlint en archivos cambiados: `biome check --write .`
2. **Types** - TypeScript check: `tsc --noEmit --changed-files`
3. **Tests** - Suite relevante: `jest --testPathPattern="changed"`
4. **Coverage diff** - `jest --coverage` comparado con baseline
5. **Security scan** - Semgrep + Snyk: `semgrep --config=auto .`
6. **AI code review** - CodeRabbit/Greptile: Comentarios, no bloqueo automático
7. **Mutation testing** - No en cada PR, sino nightly o scope-limited

**Configuración CI/CD (.github/workflows/ai-gate.yml):**
```yaml
name: AI Code Gate

on: [pull_request]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Setup Node
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          
      - name: Install
        run: pnpm install --frozen-lockfile
      
      - name: Lint
        run: biome check --write .
        # Bloquea en fallo
      
      - name: Type Check
        run: tsc --noEmit
        # Bloquea en fallo
      
      - name: Test
        run: pnpm test --passWithNoTests
        # Bloquea en fallo (tests deben pasar)
      
      - name: Security Scan (Semgrep)
        run: semgrep --config=auto --json . > semgrep-results.json
        # Advertencia, no bloqueo automático para AI code
      
      - name: AI Code Review (CodeRabbit)
        uses: coderabbitai/gh-action@v1
        with:
          github_token: ${{ secrets.GITHUB_TOKEN }}
          # Modo warning, no error blocking
      
  # Coverage diff check
  coverage:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - name: Check coverage diff
        run: |
          BASELINE=80%
          CURRENT=$(pnpm test:coverage | grep 'Total' | awk '{print $4}')
          if (( $(echo "$CURRENT < $BASELINE" | bc -l) )); then
            echo "Coverage below threshold: $CURRENT < $BASELINE%"
            exit 1
          fi

### Dar al agente acceso al CI output para self-fix
- **GitHub Checks API**: Agente puede leer status de checks después de push
- **Self-healing workflow**: Si falla lint/types, agente puede auto-fix y re-push
- **Pattern**:
  1. Agent pushes branch
  2. CI runs, shows failures
  3. Agent reads failure output from CI
  4. Agent auto-fixes issues
  5. Agent re-pushes
  6. CI re-runs, confirms all green
- **Herramienta**: `github-cli` (`gh api`) para leer check status

**Ejemplo agente leyendo CI output:**
```bash
# Leer status de checks
gh run view $RUN_ID --json status,conclusion,output

# Si falla lint, auto-fix
biome check --write .
git add .
git commit -m "fix: lint issues auto-detected"
git push origin $BRANCH
```

---

## 7. DATOS DE PRODUCTIVIDAD Y COSTOS

### Cuánto cuesta en tokens una sesión típica de agente

**Rangos reales de consumo de tokens (2026):**

| Tipo de sesión | Tokens típicos | Costo estimado (USD) |
|---------------|---------------|---------------------|
| **Mini-session** | 1,000-2,000 | $0.01-0.03 |
| **Standard session** | 3,000-5,000 | $0.05-0.10 |
| **Mega-session** | 10,000-20,000 | $0.15-0.30 |
| **Post-compaction** | 80+ (capped) | ~$0.29+ |

**Fuente clave**: CLAUDE.md files consume 10 tokens/line typically. Keep under 200 lines.

**Cost optimization:**
- `/compact` antes de larga sesión
- Mover configuraciones a Skills/hooks en lugar de CLAUDE.md gigante
- Usar prompt caching de Anthropic para contextos repetidos
- Mantener CLAUDE.md bajo 200 líneas (recomendación oficial Anthropic)

#### Comparativa de costos por herramienta

| Herramienta | Modelo típico | Costo aproximado sesión | Comentario |
|-------------|--------------|------------------------|------------|
| **Claude Code** | Opus 4.1 / Sonnet 3.5 | $3-5 por sesión estándar | Costo por token, caching ayuda |
| **Cursor** | Claude + own models | Incluido en suscripción ~$20/mes | Ilimitado dentro de plan |
| **GitHub Copilot** | Claude/Gemini/Claude | $10-15 por mes por usuario | Incluye agent mode |

**Costo por accepted change** (datos reales 2026):
```
Claude Code: US$5.00 por cambio aceptado
Cursor: US$4.00 por cambio aceptado  
GitHub Copilot: US$4.60 promedio
```
*(Fuente: HubBound blog 2026-10-26)*

#### Mediciones de velocidad (METR study sobre velocidad real de devs con IA, Google DORA)

**METR Study (2025, 16 devs, 246 issues):**
- **Resultado**: Desarrolladores experimentados fueron **19% más lentos** con AI
- **Percepción**: Sienten un 20% más rápidos (gap percepción vs realidad)
- **Causa**: Tiempo dedicado a prompting + revisión de generaciones AI
- **Herramientas usadas**: "Early-2025 tools" (context windows 4K-8K tokens)

**Google DORA 2025-2026 (10,000+ developers):**
- **Throughput**: +21% tasks completed per developer con IA
- **Instability**: AI asociado a aumento de delivery instability
- **PR review time**: +441% median time (bottleneck profundo)
- **Bugs per developer**: +54% increase
- **Incidents per PR**: +242.7% increase (lo llaman "Acceleration Whiplash")

**Hallazgo clave DORA 2026:**
> "AI improves throughput but increases instability. Without proper systems, local productivity gains get lost downstream."

**SDD vs Vibe Coding datos:**
- **SDD (Specification-Driven Development)**: +15-20% productivity con validación formal
- **Vibe Coding**: Productividad variable, más lento en codebases maduros (19% slowdown METR)
- **Cuándo vibe coding es MÁS lento**: 
  - Codebases con >2 años de existencia
  - Teams sin políticas de AI usage
  - Tasks que requieren deep knowledge del dominio
  - Cuando la cobertura de tests es < 50%

**Cuándo el vibe coding es MÁS rápido:**
- Proyectos nuevos (greenfield)
- Tasks de prototyping rápido
- Developers junior sin experiencia profunda
- Features aisladas sin dependencies complejas

**Productividad neta después de corrección de downstream:**
- Ganancias de coding: ~+15% tiempo ahorrado
- Costos de review/tests/security: ~-10% tiempo adicional
- **Ganancia neta**: +5% en workflows con gates CI/CD adecuados
- **Pérdida neta**: -14% en workflows sin validación

### Cuándo el vibe coding es MÁS lento que escribir código uno mismo
- Codebase con > 2 años, documentación desactualizada
- Teams sin experiencia con AI tools
- Tasks que requieren entender business domain profundo
- Cuando no hay gates CI/CD (revisiones manuales lentas)
- Mutation testing kill rate < 40% (tests de mala calidad)
- Cobertura de tests < 50%

### Cuándo el vibe coding es MÁS rápido
- Proyectos greenfield, primera versión
- Tasks de prototyping o POC
- Developers con buena habilidad de prompting
- Tasks aisladas, pocas dependencies
- Teams con AI policy y gates adecuados
- Mutation testing kill rate > 60%
- Cobertura de tests > 70%

---

## RESUMEN EJECUTIVO

**Playbooks operativos por herramienta:**
1. **Claude Code**: CLAUDE.md < 200 líneas, hooks JSON en settings.json, /compact cada 30 min, --dangerously-skip-permissions solo para proyectos nuevos
2. **Cursor**: .cursor/rules/*.mdc por dominio, @-mentions para contexto, agent vs ask mode distinction, background agents para tasks paralelas
3. **Copilot Agent**: .github/copilot-instructions.md + path-specific .instructions.md, workflow issue→plan→PR, revisión con CodeRabbit/Greptile

**Gestión de proyectos grandes:**
- Milestone docs y plan.md vivos, fractal epic structure (explore→plan→execute→verify→document)
- Onboarding dirigido con mapping de codebase
- Tamaño de tarea: 1-4 horas, ~10 archivos máximo
- Agentes auto-documentándose con skills type self-documenting/doc-upkeep

**Debugging loops:**
- Reproduce error primero → escribe test que falla → arregla código → verifica
- Nunca código sin reproducción previa
- Logs estructurados JSON con correlationId
- UI debugging con Playwright MCP screenshots

**UI/UX con agentes:**
- Iteración visual con screenshots (Playwright MCP, ProofShot)
- Design systems como constraints: tokens/nombres de componentes explícitos
- Screenshot comparison en cada iteración

**Testing código IA:**
- Property-based testing (Hypothesis/fast-check) para invariantes
- Mutation testing (mutmut/StrykerJS) para validar calidad de tests
- Cobertura realista: 70-85% line, pero enfocarse en kill rate no coverage
- Detectar tests tramposos: mocks excesivos, tests de implementación, coverage sin significado

**CI/CD para código IA:**
- Gates: lint → types → tests → coverage diff → security scan → AI review (warn only)
- CodeRabbit/Greptile como advisory, never blocking automáticamente
- Agente acceso CI output para self-fix
- Pre-commit hooks + CI checks alineados

**Productividad y costos:**
- METR 2025: 19% slowdown en developers experimentados
- DORA 2026: +21% throughput pero +54% bugs, +242% incidents per PR
- Costo sesión: $3-5 Claude, incluido Cursor en suscripción
- Vibe coding más lento cuando: codebase maduro, sin policy, sin gates
- Vibe coding más rápido cuando: greenfield, prototyping, policy adecuada

**URLs clave:**
- METR study: https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/
- DORA 2026: https://www.faros.ai/blog/key-takeaways-from-the-dora-report-2025
- Claude Code CLAUDE.md: https://docs.anthropic.com/en/docs/claude-code/claude-md
- Claude Code hooks: https://code.claude.com/docs/en/hooks
- Cursor rules: https://cursor.com/docs/rules
- GitHub Copilot instructions: https://docs.github.com/copilot/customizing-copilot/adding-repository-custom-instructions-for-github-copilot
- Playwright visual testing: https://playwright.dev/docs/test-snapshots
- Mutation testing tools: mutmut (Python), StrykerJS (JS), PIT (Java)
- Self-documenting skill: https://github.com/shivdeepak/self-documenting
- Evolving CLAUDE.md: https://www.alexmond.org/alexmskills/evolving-claude-md/
- Design loop Claude: https://github.com/tonymfer/design-loop
- CodeRabbit gates: https://docs.coderabbit.ai/tools/list
- Semgrep: https://semgrep.dev
- Snyk Code: https://snyk.io