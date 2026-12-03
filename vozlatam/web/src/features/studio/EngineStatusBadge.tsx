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
    label: 'Mock (offline)',
    icon: Cpu,
    variant: 'secondary' as const,
    iconColor: 'text-gray-500',
    description: 'Motor de prueba local. Genera audio sintético sin GPU ni red.',
  },
  connected: {
    label: 'Conectado',
    icon: Wifi,
    variant: 'default' as const,
    iconColor: 'text-green-500',
    description: 'Motor CosyVoice conectado y listo para sintetizar.',
  },
  down: {
    label: 'Caído',
    icon: WifiOff,
    variant: 'destructive' as const,
    iconColor: 'text-red-500',
    description: 'El motor CosyVoice no responde. Verifica Colab + ngrok.',
  },
  checking: {
    label: 'Comprobando...',
    icon: Loader2,
    variant: 'outline' as const,
    iconColor: 'text-yellow-500',
    description: 'Verificando estado del motor...',
  },
};

export function EngineStatusBadge({ status, engine, details }: EngineStatusBadgeProps) {
  const config = statusConfig[status];
  const Icon = config.icon;

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Badge
            variant={config.variant}
            className={cn('gap-1.5 font-medium', status === 'checking' && 'animate-pulse')}
          >
            <Icon className={cn('h-3.5 w-3.5', config.iconColor)} />
            {config.label}
          </Badge>
        </TooltipTrigger>
        <TooltipContent side="bottom" align="start" className="max-w-xs">
          <div className="space-y-1">
            <p className="font-medium">{config.label}</p>
            <p className="text-sm text-muted-foreground">{config.description}</p>
            {engine && (
              <p className="text-xs text-muted-foreground">
                Motor configurado: <code className="font-mono">{engine}</code>
              </p>
            )}
            {details && (
              <p className="text-xs text-muted-foreground">{details}</p>
            )}
            {status === 'down' && (
              <div className="pt-1 border-t text-xs text-muted-foreground">
                <p>Soluciones:</p>
                <ul className="list-disc list-inside space-y-0.5">
                  <li>Arranca el notebook Colab/Kaggle</li>
                  <li>Ejecuta ngrok en el puerto del servidor</li>
                  <li>Configura <code className="font-mono">INFERENCE_URL</code> en el backend</li>
                  <li>O usa el motor <code className="font-mono">mock</code> (ENGINE=mock)</li>
                </ul>
              </div>
            )}
          </div>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}