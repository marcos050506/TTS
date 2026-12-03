import type { Variants } from 'framer-motion';

/** Curva de entrada/salida coherente con el sistema (nada de linear/ease-in-out). */
export const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];
export const EASE_OUT: [number, number, number, number] = [0.22, 1, 0.36, 1];

/** Entrada suave de bloques: fade + leve desplazamiento vertical. */
export const fadeUp: Variants = {
  hidden: { opacity: 0, y: 12 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, ease: EASE },
  },
};

/** Contenedor que escalona la aparición de sus hijos. */
export const staggerContainer = (stagger = 0.06, delay = 0.04): Variants => ({
  hidden: {},
  show: {
    transition: { staggerChildren: stagger, delayChildren: delay },
  },
});

/** Aparición/desaparición de resultados y alertas. */
export const resultVariants: Variants = {
  hidden: { opacity: 0, y: 14, scale: 0.99 },
  show: { opacity: 1, y: 0, scale: 1, transition: { duration: 0.45, ease: EASE } },
  exit: { opacity: 0, y: -8, transition: { duration: 0.2, ease: EASE_OUT } },
};
