'use client';

import { cn } from '@/lib/utils';
import { Check } from 'lucide-react';

interface StepSectionProps {
  index: number;
  title: string;
  description?: string;
  done?: boolean;
  children: React.ReactNode;
  className?: string;
}

/** Sección del flujo con número de paso; separada por hairlines, sin "card soup". */
export function StepSection({
  index,
  title,
  description,
  done = false,
  children,
  className,
}: StepSectionProps) {
  return (
    <section aria-labelledby={`paso-${index}`} className={cn('scroll-mt-24', className)}>
      <header className="flex items-start gap-3">
        <span
          className={cn(
            'mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-semibold tabular-nums transition-colors',
            done
              ? 'border-primary bg-primary text-primary-foreground'
              : 'border-border text-muted-foreground'
          )}
          aria-hidden
        >
          {done ? <Check className="h-3.5 w-3.5" /> : index}
        </span>
        <div className="min-w-0">
          <h2 id={`paso-${index}`} className="text-sm font-semibold leading-tight tracking-tight">
            {title}
          </h2>
          {description && (
            <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">{description}</p>
          )}
        </div>
      </header>
      <div className="mt-4">{children}</div>
    </section>
  );
}
