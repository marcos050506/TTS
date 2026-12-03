'use client';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Loader2, CheckCircle, AlertCircle, Mic2 } from 'lucide-react';

type SynthesizeStatus = 'idle' | 'synthesizing' | 'ready' | 'error';

interface SynthesizeButtonProps {
  status: SynthesizeStatus;
  onClick: () => void;
  disabled?: boolean;
  engine?: 'mock' | 'cosyvoice';
  elapsed?: number;
  error?: string | null;
}

export function SynthesizeButton({
  status,
  onClick,
  disabled = false,
  engine,
  elapsed,
  error,
}: SynthesizeButtonProps) {
  const isLoading = status === 'synthesizing';
  const isReady = status === 'ready';
  const isError = status === 'error';

  const getButtonContent = () => {
    if (isLoading) {
      return (
        <>
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          Sintetizando...
        </>
      );
    }

    if (isReady) {
      return (
        <>
          <CheckCircle className="mr-2 h-4 w-4 text-green-500" />
          ¡Listo! {elapsed !== undefined && `(${elapsed.toFixed(1)}s)`}
        </>
      );
    }

    if (isError) {
      return (
        <>
          <AlertCircle className="mr-2 h-4 w-4 text-red-500" />
          Error
        </>
      );
    }

    return (
      <>
        <Mic2 className="mr-2 h-4 w-4" />
        Sintetizar
      </>
    );
  };

  const getVariant = () => {
    if (isReady) return 'default';
    if (isError) return 'destructive';
    return 'default';
  };

  return (
    <div className="w-full space-y-2">
      <Button
        type="button"
        size="lg"
        className={cn('w-full gap-2', isReady && 'bg-green-600 hover:bg-green-700')}
        variant={getVariant()}
        onClick={onClick}
        disabled={disabled || isLoading}
        aria-busy={isLoading}
        aria-live={isLoading ? 'polite' : 'off'}
      >
        {getButtonContent()}
      </Button>

      {/* Engine info and latency */}
      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span className="flex items-center gap-1">
          Motor:
          <span
            className={cn(
              'px-1.5 py-0.5 rounded text-[10px] font-mono',
              engine === 'cosyvoice' ? 'bg-blue-100 text-blue-800' : 'bg-gray-100 text-gray-800'
            )}
          >
            {engine ?? '—'}
          </span>
        </span>
        {elapsed !== undefined && !isLoading && (
          <span className="font-mono">Latencia: {elapsed.toFixed(2)}s</span>
        )}
      </div>

      {isError && error && (
        <div
          className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-3"
          role="alert"
        >
          {error}
        </div>
      )}
    </div>
  );
}