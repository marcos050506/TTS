'use client';

import { motion, useReducedMotion } from 'framer-motion';
import { cn } from '@/lib/utils';
import { buttonVariants } from '@/components/ui/button';
import { AlertTriangle, CheckCircle2, Loader2, Mic } from 'lucide-react';

type SynthesizeStatus = 'idle' | 'synthesizing' | 'ready' | 'error';

interface SynthesizeButtonProps {
  status: SynthesizeStatus;
  onClick: () => void;
  disabled?: boolean;
  disabledReason?: string;
  engine?: 'mock' | 'cosyvoice';
  elapsed?: number;
  error?: string | null;
}

export function SynthesizeButton({
  status,
  onClick,
  disabled = false,
  disabledReason,
  engine,
  elapsed,
  error,
}: SynthesizeButtonProps) {
  const reduce = useReducedMotion();
  const isLoading = status === 'synthesizing';
  const isReady = status === 'ready';
  const isError = status === 'error';

  return (
    <div className="space-y-3">
      <motion.button
        type="button"
        onClick={onClick}
        disabled={disabled || isLoading}
        whileTap={reduce ? undefined : { scale: 0.985 }}
        aria-busy={isLoading}
        className={cn(
          buttonVariants({ size: 'lg' }),
          'h-12 w-full text-[0.95rem]',
          isError && 'bg-destructive text-destructive-foreground hover:bg-destructive/90'
        )}
      >
        {isLoading ? (
          <>
            <Loader2 className="h-5 w-5 animate-spin" aria-hidden />
            Sintetizando…
          </>
        ) : (
          <>
            <Mic className="h-5 w-5" aria-hidden />
            Sintetizar voz
          </>
        )}
      </motion.button>

      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="flex items-center gap-1.5 text-muted-foreground">
          Motor
          <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-[10px] text-foreground/80">
            {engine ?? '—'}
          </code>
        </span>

        {isReady && typeof elapsed === 'number' ? (
          <span className="flex items-center gap-1.5 font-medium text-success" aria-live="polite">
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden />
            <span className="tabular">Listo en {elapsed.toFixed(2)} s</span>
          </span>
        ) : isLoading ? (
          <span className="text-muted-foreground" aria-live="polite">
            Generando el audio…
          </span>
        ) : (
          <span className="text-muted-foreground">WAV mono · 24 kHz</span>
        )}
      </div>

      {!isReady && !isLoading && disabledReason && (
        <p className="text-xs text-muted-foreground" aria-live="polite">
          {disabledReason}
        </p>
      )}

      {isError && error && (
        <div
          role="alert"
          className="flex items-start gap-2.5 rounded-xl border border-destructive/30 bg-destructive/[0.07] p-3 text-sm text-destructive"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          <span className="leading-relaxed">{error}</span>
        </div>
      )}
    </div>
  );
}
