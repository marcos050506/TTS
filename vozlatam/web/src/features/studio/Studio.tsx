'use client';

import { useState, useCallback } from 'react';
import { QueryClient, QueryClientProvider, useQuery, useMutation } from '@tanstack/react-query';
import { Toaster } from '@/components/ui/sonner';
import { VoiceSelector } from './VoiceSelector';
import { TextComposer } from './TextComposer';
import { SynthesizeButton } from './SynthesizeButton';
import { AudioPlayer } from './AudioPlayer';
import { EngineStatusBadge } from './EngineStatusBadge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { AlertCircle, Info, RefreshCw } from 'lucide-react';
import { api } from '@/lib/api';
import type { Voice, SynthesizeRequest, SynthesizeResponse, EngineStatus } from '@/types';

// Create a client-side query client
function getQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30000,
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  });
}

// Hook for fetching voices
function useVoices() {
  return useQuery({
    queryKey: ['voices'],
    queryFn: api.getVoices,
  });
}

// Hook for health check
function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: api.health,
    refetchInterval: 30000,
    retry: 3,
  });
}

// Hook for synthesize mutation
function useSynthesize() {
  return useMutation({
    mutationFn: api.synthesize,
  });
}

function StudioContent() {
  const [selectedVoice, setSelectedVoice] = useState<Voice | null>(null);
  const [text, setText] = useState('');
  const [speed, setSpeed] = useState(1.0);
  const [seed, setSeed] = useState<number | null>(null);
  const [filter, setFilter] = useState<'all' | 'train' | 'held-out'>('train');
  const [synthesizeStatus, setSynthesizeStatus] = useState<'idle' | 'synthesizing' | 'ready' | 'error'>('idle');
  const [result, setResult] = useState<SynthesizeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const { data: voices, isLoading: voicesLoading, error: voicesError, refetch: refetchVoices } = useVoices();
  const { data: health, isLoading: healthLoading, error: healthError } = useHealth();
  const synthesizeMutation = useSynthesize();

  // Determine engine status
  const getEngineStatus = (): EngineStatus => {
    if (healthLoading) return 'checking';
    if (healthError) return 'down';
    if (!health) return 'down';
    if (health.engine === 'mock') return 'mock';
    return health.engine_ready ? 'connected' : 'down';
  };

  const engineStatus = getEngineStatus();
  const engineType = health?.engine ?? 'mock';

  const handleSynthesize = useCallback(async () => {
    if (!selectedVoice || !text.trim()) return;

    setSynthesizeStatus('synthesizing');
    setError(null);
    setResult(null);

    try {
      const request: SynthesizeRequest = {
        voice_id: selectedVoice.id,
        text: text.trim(),
        speed,
        seed: seed ?? undefined,
      };

      const response = await synthesizeMutation.mutateAsync(request);
      setResult(response);
      setSynthesizeStatus('ready');
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Error desconocido al sintetizar';
      setError(message);
      setSynthesizeStatus('error');
    }
  }, [selectedVoice, text, speed, seed, synthesizeMutation]);

  const handleDownload = useCallback(() => {
    if (result) {
      const url = api.getAudioUrl(result.job_id);
      const a = document.createElement('a');
      a.href = url;
      a.download = `vozlatam-${result.job_id}.wav`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }
  }, [result]);

  const handleRetry = useCallback(() => {
    refetchVoices();
  }, [refetchVoices]);

  // Render loading skeletons
  if (voicesLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-bold">VozLatam Studio</h1>
          <EngineStatusBadge status={engineStatus} engine={engineType} />
        </div>
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-1">
            <Card>
              <CardHeader>
                <CardTitle>Selección de voz</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {[1, 2, 3].map((i) => (
                    <Skeleton key={i} className="h-32 w-full" />
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
          <div className="lg:col-span-2 space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Compositor</CardTitle>
              </CardHeader>
              <CardContent>
                <Skeleton className="h-48 w-full" />
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Sintetizar</CardTitle>
              </CardHeader>
              <CardContent>
                <Skeleton className="h-24 w-full" />
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    );
  }

  // Render error state for voices
  if (voicesError) {
    return (
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-bold">VozLatam Studio</h1>
          <EngineStatusBadge status={engineStatus} engine={engineType} />
        </div>
        <Card className="border-red-200 bg-red-50">
          <CardContent className="pt-6">
            <div className="flex items-start gap-3">
              <AlertCircle className="h-5 w-5 text-red-500 mt-0.5 flex-shrink-0" />
              <div>
                <h3 className="font-medium text-red-800">No se pudo cargar el catálogo de voces</h3>
                <p className="text-sm text-red-600 mt-1">
                  {voicesError instanceof Error ? voicesError.message : 'Error desconocido'}
                </p>
                <Button variant="outline" size="sm" onClick={handleRetry} className="mt-3">
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Reintentar
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">VozLatam Studio</h1>
          <p className="text-sm text-muted-foreground">
            Flujo único: elegir voz → escribir texto → sintetizar → reproducir → descargar
          </p>
        </div>
        <div className="flex items-center gap-3">
          <EngineStatusBadge
            status={engineStatus}
            engine={engineType}
            details={healthLoading ? undefined : healthError ? 'Error de conexión' : health?.version}
          />
        </div>
      </div>

      {/* Main grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left column: Voice Selector */}
        <div className="lg:col-span-1">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Selección de voz
                <Badge variant="outline" className="text-xs">
                  {voices?.filter((v) => v.split === 'train').length ?? 0} train
                </Badge>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <VoiceSelector
                voices={voices ?? []}
                selectedVoice={selectedVoice}
                onSelect={setSelectedVoice}
                filter={filter}
                onFilterChange={setFilter}
              />
            </CardContent>
          </Card>
        </div>

        {/* Right column: Composer + Synthesize + Player */}
        <div className="lg:col-span-2 space-y-6">
          {/* Text Composer */}
          <Card>
            <CardHeader>
              <CardTitle>Compositor de texto</CardTitle>
            </CardHeader>
            <CardContent>
              <TextComposer
                text={text}
                onTextChange={setText}
                speed={speed}
                onSpeedChange={setSpeed}
                seed={seed}
                onSeedChange={setSeed}
                disabled={synthesizeStatus === 'synthesizing'}
              />
            </CardContent>
          </Card>

          {/* Synthesize Button */}
          <Card>
            <CardHeader>
              <CardTitle>Síntesis</CardTitle>
            </CardHeader>
            <CardContent>
              <SynthesizeButton
                status={synthesizeStatus}
                onClick={handleSynthesize}
                disabled={!selectedVoice || !text.trim() || synthesizeStatus === 'synthesizing'}
                engine={engineType}
                elapsed={result?.elapsed_s}
                error={error}
              />
            </CardContent>
          </Card>

          {/* Audio Player */}
          <AudioPlayer
            audioUrl={result ? api.getAudioUrl(result.job_id) : null}
            jobId={result?.job_id ?? null}
            onDownload={handleDownload}
          />
        </div>
      </div>

      {/* Footer info */}
      <Card className="border-muted/50">
        <CardContent className="pt-4">
          <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground">
            <div className="flex items-center gap-1">
              <Info className="h-3.5 w-3.5" />
              <span>Audio: WAV mono PCM16 24 kHz</span>
            </div>
            <div className="flex items-center gap-1">
              <Info className="h-3.5 w-3.5" />
              <span>Texto máx: 500 caracteres</span>
            </div>
            <div className="flex items-center gap-1">
              <Info className="h-3.5 w-3.5" />
              <span>Velocidad: 0.5x – 2.0x</span>
            </div>
            {engineType === 'cosyvoice' && (
              <div className="flex items-center gap-1">
                <Info className="h-3.5 w-3.5" />
                <span>Motor: CosyVoice 3 base (zero-shot)</span>
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export function Studio() {
  const [queryClient] = useState(getQueryClient);

  return (
    <QueryClientProvider client={queryClient}>
      <div className="container mx-auto px-4 py-6">
        <StudioContent />
      </div>
      <Toaster position="bottom-right" toastOptions={{ className: 'bg-background text-foreground' }} />
    </QueryClientProvider>
  );
}