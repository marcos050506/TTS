'use client';

import { cn } from '@/lib/utils';
import { Check } from 'lucide-react';

export type StepState = 'done' | 'current' | 'todo';

export interface FlowStep {
  label: string;
  state: StepState;
}

export function FlowRail({ steps, className }: { steps: FlowStep[]; className?: string }) {
  return (
    <ol
      className={cn('flex flex-wrap items-center gap-x-3 gap-y-2', className)}
      aria-label="Pasos del flujo"
    >
      {steps.map((step, i) => (
        <li key={step.label} className="flex items-center gap-2.5">
          <span
            aria-current={step.state === 'current' ? 'step' : undefined}
            className={cn(
              'relative flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-medium tabular-nums transition-colors',
              step.state === 'done' && 'border-primary bg-primary text-primary-foreground',
              step.state === 'current' && 'border-primary text-primary',
              step.state === 'todo' && 'border-border text-muted-foreground'
            )}
          >
            {step.state === 'done' ? <Check className="h-3.5 w-3.5" aria-hidden /> : i + 1}
            {step.state === 'current' && (
              <span className="absolute inset-0 rounded-full ring-1 ring-primary/40 animate-pulse-ring" aria-hidden />
            )}
          </span>
          <span
            className={cn(
              'text-xs font-medium transition-colors',
              step.state === 'todo' ? 'text-muted-foreground' : 'text-foreground'
            )}
          >
            {step.label}
          </span>
          {i < steps.length - 1 && (
            <span className="ml-1 hidden h-px w-6 bg-border sm:block" aria-hidden />
          )}
        </li>
      ))}
    </ol>
  );
}
