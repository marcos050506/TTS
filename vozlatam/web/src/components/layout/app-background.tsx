/**
 * Fondo atmosférico: aurora cálida + grano fílmico.
 * Capa fija, decorativa y sin eventos; nunca sobre contenedores con scroll.
 */
export function AppBackground() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <div className="absolute inset-0 bg-aurora" />
      <div className="absolute inset-0 bg-grain opacity-[0.04] mix-blend-multiply dark:opacity-[0.06] dark:mix-blend-screen" />
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-primary/40 to-transparent" />
    </div>
  );
}
