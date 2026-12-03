'use client';

import { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Slider } from '@/components/ui/slider';
import { Badge } from '@/components/ui/badge';
import { Label } from '@/components/ui/label';
import { Dices, Sparkles, X } from 'lucide-react';
import { EASE, fadeUp, staggerContainer } from '@/lib/motion';

const MAX_CHARS = 500;

const CUBAN_PRESETS = [
  { label: 'Saludo', text: '¡Asere, qué bola! ¿Cómo anda la cosa por ahí?' },
  { label: 'Despedida', text: 'Bueno, me piro que tengo jaleo. ¡Nos vemos luego, consorte!' },
  { label: 'Sorpresa', text: '¡No jodas, compay! ¡Eso no me lo esperaba ni en sueños!' },
  { label: 'En la calle', text: "Oye, ¿tú sabes dónde puedo pillar un almendrón pa' ir pa'l centro?" },
  { label: 'Comida', text: 'Mi madre hace un congrí que te chupas los dedos, de verdad.' },
];

interface TextComposerProps {
  text: string;
  onTextChange: (text: string) => void;
  speed: number;
  onSpeedChange: (speed: number) => void;
  seed: number | null;
  onSeedChange: (seed: number | null) => void;
  disabled?: boolean;
}

export function TextComposer({
  text,
  onTextChange,
  speed,
  onSpeedChange,
  seed,
  onSeedChange,
  disabled = false,
}: TextComposerProps) {
  const [showPresets, setShowPresets] = useState(false);
  const charCount = text.length;
  const ratio = charCount / MAX_CHARS;
  const nearLimit = ratio >= 0.9 && charCount < MAX_CHARS;
  const atLimit = charCount >= MAX_CHARS;

  const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const next = e.target.value;
    if (next.length <= MAX_CHARS) onTextChange(next);
  };

  const applyPreset = (presetText: string) => {
    onTextChange(presetText);
    setShowPresets(false);
  };

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <div className="flex items-center justify-between gap-3">
          <Label htmlFor="text-input" className="text-xs font-medium text-muted-foreground">
            Lo que quieres decir
          </Label>
          <span
            id="char-count"
            className={cn(
              'tabular text-xs',
              atLimit ? 'text-destructive' : nearLimit ? 'text-warning' : 'text-muted-foreground'
            )}
          >
            {charCount} / {MAX_CHARS}
          </span>
        </div>

        <Textarea
          id="text-input"
          value={text}
          onChange={handleTextChange}
          disabled={disabled}
          rows={5}
          placeholder="Escribe aquí tu texto en español cubano…"
          aria-describedby="char-count char-meter"
          className={cn(
            'min-h-[8.5rem] resize-y leading-relaxed',
            nearLimit && 'border-warning/60 focus-visible:ring-warning/40',
            atLimit && 'border-destructive/70 focus-visible:ring-destructive/40'
          )}
        />

        <div id="char-meter" className="h-1 w-full overflow-hidden rounded-full bg-muted" aria-hidden>
          <div
            className={cn(
              'h-full rounded-full transition-all duration-300 ease-out',
              atLimit ? 'bg-destructive' : nearLimit ? 'bg-warning' : 'bg-primary/70'
            )}
            style={{ width: `${Math.min(ratio * 100, 100)}%` }}
          />
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <Button
          type="button"
          variant="soft"
          size="sm"
          onClick={() => setShowPresets((v) => !v)}
          disabled={disabled}
          aria-expanded={showPresets}
          aria-controls="presets-panel"
        >
          <Sparkles className="h-3.5 w-3.5" />
          Ejemplos cubanos
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => onTextChange('')}
          disabled={disabled || text.length === 0}
          className="text-muted-foreground"
        >
          Limpiar
        </Button>
      </div>

      <AnimatePresence initial={false}>
        {showPresets && (
          <motion.div
            id="presets-panel"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.25, ease: EASE }}
            className="overflow-hidden"
          >
            <motion.div
              variants={staggerContainer(0.04)}
              initial="hidden"
              animate="show"
              className="flex flex-wrap gap-2 rounded-xl border border-dashed bg-muted/40 p-3"
            >
              {CUBAN_PRESETS.map((preset) => (
                <motion.button
                  key={preset.label}
                  variants={fadeUp}
                  type="button"
                  onClick={() => applyPreset(preset.text)}
                  disabled={disabled}
                  className="rounded-full border bg-card px-3 py-1.5 text-xs font-medium text-foreground shadow-soft transition-colors hover:border-primary/50 hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
                >
                  {preset.label}
                </motion.button>
              ))}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="grid gap-5 border-t pt-4 sm:grid-cols-2">
        {/* Velocidad */}
        <div className="space-y-2.5">
          <div className="flex items-center justify-between">
            <Label htmlFor="speed" className="text-xs font-medium text-muted-foreground">
              Velocidad
            </Label>
            <span className="tabular text-xs font-medium text-foreground">{speed.toFixed(1)}x</span>
          </div>
          <Slider
            id="speed"
            value={[speed]}
            onValueChange={(v) => onSpeedChange(v[0])}
            min={0.5}
            max={2}
            step={0.1}
            disabled={disabled}
            aria-label="Velocidad de la síntesis"
          />
          <div className="flex justify-between text-[11px] text-muted-foreground">
            <span>0.5x · pausado</span>
            <span>2.0x · rápido</span>
          </div>
        </div>

        {/* Semilla */}
        <div className="space-y-2.5">
          <div className="flex items-center justify-between">
            <Label htmlFor="seed" className="text-xs font-medium text-muted-foreground">
              Semilla
            </Label>
            <div className="flex items-center gap-1.5">
              <Badge variant={seed === null ? 'outline' : 'soft'} className="tabular">
                {seed === null ? 'Aleatoria' : seed}
              </Badge>
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                onClick={() => onSeedChange(Math.floor(Math.random() * 1_000_000))}
                disabled={disabled}
                aria-label="Generar una semilla al azar"
              >
                <Dices className="h-3.5 w-3.5" />
              </Button>
              {seed !== null && (
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  onClick={() => onSeedChange(null)}
                  disabled={disabled}
                  aria-label="Volver a semilla aleatoria"
                >
                  <X className="h-3.5 w-3.5" />
                </Button>
              )}
            </div>
          </div>
          <Slider
            id="seed"
            value={[seed ?? 0]}
            onValueChange={(v) => onSeedChange(v[0] === 0 ? null : v[0])}
            min={0}
            max={999999}
            step={1}
            disabled={disabled}
            aria-label="Semilla para resultados reproducibles (0 = aleatoria)"
          />
          <p className="text-[11px] leading-relaxed text-muted-foreground">
            Con una semilla fija obtienes siempre el mismo resultado.
          </p>
        </div>
      </div>
    </div>
  );
}
