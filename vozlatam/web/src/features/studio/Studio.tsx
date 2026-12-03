'use client';

import { useCallback, useState } from 'react';
import { QueryClient, QueryClientProvider, useMutation, useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import { Toaster } from '@/components/ui/sonner';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { Button } from '@/components/ui/button';
import { ThemeToggle } from '@/components/theme/theme-toggle';
import { VoiceSelector } from './VoiceSelector';
import { TextComposer } from './TextComposer';
import { SynthesizeButton } from './SynthesizeButton';
import { AudioPlayer } from './AudioPlayer';
import { EngineStatusBadge } from './EngineStatusBadge';
import { FlowRail, type FlowStep } from './FlowRail';
import { StepSection } from './StepSection';
import { AlertCircle, AudioWaveform, Info, RefreshCw } from 'lucide-react';
import { api } from '@/lib/api';
import { downloadAudioFile } from '@/lib/download';
import { fadeUp, staggerContainer } from '@/lib/motion';
import { cn } from '@/lib/utils';
import type { EngineStatus, SynthesizeRequest, SynthesizeResponse, Voice } from '@/types';

function getQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: { staleTime: 30000, retry: 1, refetchOnWindowFocus: false },
    },
  });
}

function useVoices() {
  return useQuery({ queryKey: ['voices'], queryFn: api.getVoices });
}

function useHealth() {
  return useQuery({ queryKey: ['health'], queryFn: api.health, refetchInterval: 30000, retry: 3 });
}

function useSynthesize() {
  return useMutation({ mutationFn: api.synthesize });
}

function BrandMark() {
  return (
    <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-soft">
      <AudioWaveform className="h-5 w-5" aria-hidden />
    </span>
  );
}

function SiteHeader({
  status,
  engine,
  details,
}: {
  status: EngineStatus;
  engine: 'mock' | 'cosyvoice';
  details?: string;
}) {
  return (
    <header className="sticky top-0 z-30 border-b border-border/60 bg-background/80 backdrop-blur-xl">
      <div className="container flex h-16 items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <BrandMark />
          <div className="leading-tight">
            <p className="font-display text-lg font-semibold tracking-tight">VozLatam</p>
            <p className="hidden text-[11px] text-muted-foreground sm:block">Estudio de voz</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <EngineStatusBadge status={status} engine={engine} details={details} />
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}

function StepBadge({ index, done }: { index: number; done: boolean }) {
  return (
    <span
      className={cn(
        'mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-semibold tabular-nums',
        done ? 'border-primary bg-primary text-primary-foreground' : 'border-border text-muted-foreground'
      )}
      aria-hidden
    >
      {index}
    </span>
  );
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

  const engineType: 'mock' | 'cosyvoice' = health?.engine ?? 'mock';
  const engineStatus: EngineStatus = healthLoading
    ? 'checking'
    : healthError || !health
      ? 'down'
      : health.engine === 'mock'
        ? 'mock'
        : health.engine_ready
          ? 'connected'
          : 'down';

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
      toast.success('Audio listo', {
        description: `${selectedVoice.name} · ${response.duration_s.toFixed(1)} s en ${response.elapsed_s.toFixed(2)} s`,
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : 'No se pudo sintetizar el texto.';
      setError(message);
      setSynthesizeStatus('error');
      toast.error('No se pudo sintetizar', { description: message });
    }
  }, [selectedVoice, text, speed, seed, synthesizeMutation]);

  const handleDownload = useCallback(async () => {
    if (!result) return;
    const filename = `vozlatam-${selectedVoice?.id ?? result.voice_id}-${result.job_id}.wav`;
    try {
      await downloadAudioFile(api.getAudioUrl(result.job_id), filename);
      toast.success('Descarga iniciada', { description: filename });
    } catch (err) {
      const message = err instanceof Error ? err.message : 'No se pudo descargar el audio.';
      toast.error('No se pudo descargar', { description: message });
    }
  }, [result, selectedVoice]);

  const handleRetry = useCallback(() => refetchVoices(), [refetchVoices]);

  const hasVoice = !!selectedVoice;
  const hasText = text.trim().length > 0;
  const isSynthesizing = synthesizeStatus === 'synthesizing';
  const hasResult = !!result;
  const voiceCount = voices?.length ?? 0;

  const currentStep = !hasVoice ? 1 : !hasText ? 2 : isSynthesizing ? 3 : !hasResult ? 3 : 5;
  const steps: FlowStep[] = [
    { label: 'Elegir voz', state: hasVoice ? 'done' : currentStep === 1 ? 'current' : 'todo' },
    { label: 'Escribir texto', state: hasText ? 'done' : currentStep === 2 ? 'current' : 'todo' },
    { label: 'Sintetizar', state: hasResult ? 'done' : currentStep === 3 ? 'current' : 'todo' },
    { label: 'Escuchar', state: hasResult ? 'done' : 'todo' },
    { label: 'Descargar', state: hasResult ? 'current' : 'todo' },
  ];

  return (
    <>
      <SiteHeader
        status={engineStatus}
        engine={engineType}
        details={healthLoading ? undefined : healthError ? 'Sin conexión con el backend' : undefined}
      />
      <main className="container py-8 sm:py-12">
        <motion.div
          variants={staggerContainer(0.08, 0.02)}
          initial="hidden"
          animate="show"
          className="space-y-8"
        >
          {/* Héroe — contenido real, visible al instante */}
          <motion.div variants={fadeUp} className="max-w-3xl">
            <span className="inline-flex items-center gap-2 rounded-full border bg-card/60 px-3 py-1 text-[11px] font-medium text-muted-foreground shadow-soft">
              <span className="h-1.5 w-1.5 rounded-full bg-primary" aria-hidden />
              Español de Cuba y Latinoamérica
            </span>
            <h1 className="mt-4 font-display text-4xl leading-[1.05] tracking-tight text-balance sm:text-5xl">
              Dale voz a tus palabras.
            </h1>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-muted-foreground sm:text-base">
              Elige {voiceCount > 0 ? `${voiceCount} voces` : 'una voz'} del catálogo, escribe lo que quieres
              decir y descarga el audio en WAV. Todo en un mismo flujo.
            </p>
            <FlowRail steps={steps} className="mt-6" />
          </motion.div>

          {/* Workspace: carga / error / listo */}
          {voicesLoading ? (
            <motion.div variants={fadeUp} className="grid gap-6 lg:grid-cols-12">
              <div className="lg:col-span-4">
                <Skeleton className="h-[30rem] rounded-2xl" />
              </div>
              <div className="space-y-6 lg:col-span-8">
                <Skeleton className="h-72 rounded-2xl" />
                <Skeleton className="h-44 rounded-2xl" />
              </div>
            </motion.div>
          ) : voicesError ? (
            <motion.div variants={fadeUp}>
              <Card className="border-destructive/30">
                <CardContent className="p-6 sm:p-8">
                  <div className="flex items-start gap-3.5">
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-destructive/12 text-destructive">
                      <AlertCircle className="h-5 w-5" aria-hidden />
                    </span>
                    <div className="space-y-1">
                      <h2 className="font-semibold">No se pudo cargar el catálogo de voces</h2>
                      <p className="text-sm text-muted-foreground">
                        {voicesError instanceof Error ? voicesError.message : 'Error desconocido.'}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        Comprueba que el backend esté en marcha en el puerto 8000.
                      </p>
                      <Button variant="outline" size="sm" onClick={handleRetry} className="mt-3">
                        <RefreshCw className="h-4 w-4" />
                        Reintentar
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ) : (
            <>
              <motion.div variants={fadeUp} className="grid gap-6 lg:grid-cols-12">
                {/* Paso 1 · Voz */}
                <div className="lg:col-span-4">
                  <Card className="flex flex-col lg:sticky lg:top-24 lg:max-h-[calc(100dvh-8rem)]">
                    <CardHeader>
                      <div className="flex items-start gap-3">
                        <StepBadge index={1} done={hasVoice} />
                        <div>
                          <CardTitle>Elige una voz</CardTitle>
                          <CardDescription>Escucha la muestra antes de decidir.</CardDescription>
                        </div>
                      </div>
                    </CardHeader>
                    <CardContent className="min-h-0 flex-1">
                      <VoiceSelector
                        voices={voices ?? []}
                        selectedVoice={selectedVoice}
                        onSelect={setSelectedVoice}
                        filter={filter}
                        onFilterChange={setFilter}
                        disabled={isSynthesizing}
                      />
                    </CardContent>
                  </Card>
                </div>

                {/* Pasos 2–4 · Texto, síntesis, escucha */}
                <div className="lg:col-span-8">
                  <Card>
                    <div className="divide-y">
                      <StepSection
                        index={2}
                        title="Escribe tu texto"
                        description="Hasta 500 caracteres. Ajusta la velocidad y la semilla si lo necesitas."
                        done={hasText}
                        className="p-6 sm:p-8"
                      >
                        <TextComposer
                          text={text}
                          onTextChange={setText}
                          speed={speed}
                          onSpeedChange={setSpeed}
                          seed={seed}
                          onSeedChange={setSeed}
                          disabled={isSynthesizing}
                        />
                      </StepSection>

                      <StepSection
                        index={3}
                        title="Sintetiza"
                        description={
                          selectedVoice
                            ? `Voz: ${selectedVoice.name} · ${speed.toFixed(1)}x${
                                seed !== null ? ` · semilla ${seed}` : ''
                              }`
                            : 'Elige una voz y escribe tu texto para empezar.'
                        }
                        done={hasResult}
                        className="p-6 sm:p-8"
                      >
                        <SynthesizeButton
                          status={synthesizeStatus}
                          onClick={handleSynthesize}
                          disabled={!hasVoice || !hasText || isSynthesizing}
                          disabledReason={
                            !hasVoice
                              ? 'Selecciona una voz de la lista para continuar.'
                              : !hasText
                                ? 'Escribe algo de texto para sintetizar.'
                                : undefined
                          }
                          engine={engineType}
                          elapsed={result?.elapsed_s}
                          error={error}
                        />
                      </StepSection>

                      <StepSection
                        index={4}
                        title="Escucha y descarga"
                        description="Reproduce el resultado y guárdalo en tu equipo."
                        done={hasResult}
                        className="p-6 sm:p-8"
                      >
                        <AudioPlayer
                          audioUrl={result ? api.getAudioUrl(result.job_id) : null}
                          onDownload={handleDownload}
                          pending={isSynthesizing}
                        />
                      </StepSection>
                    </div>
                  </Card>
                </div>
              </motion.div>

              <motion.ul
                variants={fadeUp}
                className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-muted-foreground"
              >
                <li className="flex items-center gap-1.5">
                  <Info className="h-3.5 w-3.5" aria-hidden />
                  Audio WAV mono · 24 kHz
                </li>
                <li className="flex items-center gap-1.5">
                  <Info className="h-3.5 w-3.5" aria-hidden />
                  Texto máximo 500 caracteres
                </li>
                <li className="flex items-center gap-1.5">
                  <Info className="h-3.5 w-3.5" aria-hidden />
                  Velocidad 0.5x – 2.0x
                </li>
                {engineType === 'cosyvoice' && (
                  <li className="flex items-center gap-1.5">
                    <Info className="h-3.5 w-3.5" aria-hidden />
                    Motor CosyVoice 3 base (zero-shot)
                  </li>
                )}
              </motion.ul>
            </>
          )}
        </motion.div>
      </main>
    </>
  );
}

export function Studio() {
  const [queryClient] = useState(getQueryClient);

  return (
    <QueryClientProvider client={queryClient}>
      <StudioContent />
      <Toaster position="bottom-right" richColors closeButton />
    </QueryClientProvider>
  );
}
