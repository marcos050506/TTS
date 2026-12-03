'use client';

import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { Wifi, WifiOff, Cpu, Loader2 } from 'lucide-react';

type EngineStatus = 'mock' | 'connected' | 'down' | 'checking';

interface EngineStatusBadgeProps {
  status: EngineStatus;
  engine?: 'mock' | 'cosyvoice';
  details?: string;
}

const statusConfig = {
  mock: {
    label: 'Motor de prueba',
    icon: Cpu,
    variant: 'secondary' as const,
    dot: 'bg-warning',
    description: 'Motor mock local: genera audio sintético sin GPU ni red.',
  },
  connected: {
    label: 'Motor conectado',
    icon: Wifi,
    variant: 'success' as const,
    dot: 'bg-success-foreground',
    description: 'CosyVoice está en línea y listo para sintetizar.',
  },
  down: {
    label: 'Motor caído',
    icon: WifiOff,
    variant: 'destructive' as const,
    dot: 'bg-destructive-foreground',
    description: 'El motor no responde. Revisa Colab + ngrok o usa el motor de prueba.',
  },
  checking: {
    label: 'Comprobando…',
    icon: Loader2,
    variant: 'outline' as const,
    dot: 'bg-muted-foreground',
    description: 'Verificando el estado del motor…',
  },
};

export function EngineStatusBadge({ status, engine, details }: EngineStatusBadgeProps) {
  const config = statusConfig[status];
  const Icon = config.icon;
  const isSolid = status === 'connected' || status === 'down';

  return (
    <TooltipProvider delayDuration={150}>
      <Tooltip>
        <TooltipTrigger asChild>
          <Badge
            variant={config.variant}
            className={cn(
              'cursor-default gap-1.5 py-1 pl-2 pr-2.5',
              status === 'checking' && 'animate-pulse'
            )}
          >
            {!isSolid && <span className={cn('h-1.5 w-1.5 rounded-full', config.dot)} aria-hidden />}
            <Icon
              className={cn(
                'h-3.5 w-3.5',
                status === 'checking' && 'animate-spin',
                isSolid && 'opacity-90'
              )}
              aria-hidden
            />
            {config.label}
          </Badge>
        </TooltipTrigger>
        <TooltipContent side="bottom" align="end">
          <div className="space-y-1.5">
            <p className="font-medium text-foreground">{config.label}</p>
            <p className="leading-relaxed text-muted-foreground">{config.description}</p>
            {engine && (
              <p className="text-muted-foreground">
                Motor configurado: <code className="font-mono text-foreground">{engine}</code>
              </p>
            )}
            {details && <p className="text-muted-foreground">{details}</p>}
            {status === 'down' && (
              <div className="space-y-1 border-t pt-1.5 text-muted-foreground">
                <p className="font-medium text-foreground">Cómo recuperarlo</p>
                <ul className="list-disc space-y-0.5 pl-4">
                  <li>Arranca el notebook de Colab o Kaggle.</li>
                  <li>Ejecuta ngrok sobre el puerto del servidor.</li>
                  <li>
                    Define <code className="font-mono text-foreground">INFERENCE_URL</code> en el backend.
                  </li>
                  <li>
                    O trabaja con el motor de prueba (<code className="font-mono text-foreground">ENGINE=mock</code>).
                  </li>
                </ul>
              </div>
            )}
          </div>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
