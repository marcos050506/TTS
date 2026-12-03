'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import WaveSurfer from 'wavesurfer.js';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  AudioLines,
  Download,
  Loader2,
  Pause,
  Play,
  RotateCcw,
  RotateCw,
  Volume2,
  VolumeX,
} from 'lucide-react';

interface AudioPlayerProps {
  audioUrl: string | null;
  onDownload?: () => void | Promise<void>;
  pending?: boolean;
}

// Ámbar de marca: legible en claro y oscuro.
const WAVE_COLOR = 'rgba(240, 166, 58, 0.32)';
const PROGRESS_COLOR = 'rgba(224, 138, 34, 0.95)';
const CURSOR_COLOR = 'rgba(240, 166, 58, 0.9)';

function formatTime(time: number) {
  if (!Number.isFinite(time) || time < 0) time = 0;
  const mins = Math.floor(time / 60);
  const secs = Math.floor(time % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

export function AudioPlayer({ audioUrl, onDownload, pending = false }: AudioPlayerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wavesurferRef = useRef<WaveSurfer | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [duration, setDuration] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);
  const [muted, setMuted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [waveformReady, setWaveformReady] = useState(false);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    if (!audioUrl) {
      wavesurferRef.current?.destroy();
      wavesurferRef.current = null;
      return;
    }
    if (!containerRef.current) return;

    setWaveformReady(false);
    setError(null);
    setIsPlaying(false);
    setCurrentTime(0);

    const wavesurfer = WaveSurfer.create({
      container: containerRef.current,
      waveColor: WAVE_COLOR,
      progressColor: PROGRESS_COLOR,
      cursorColor: CURSOR_COLOR,
      cursorWidth: 2,
      barWidth: 2,
      barGap: 2,
      barRadius: 2,
      height: 84,
      normalize: true,
      url: audioUrl,
      backend: 'WebAudio',
      interact: true,
      hideScrollbar: true,
      autoCenter: true,
    });

    wavesurferRef.current = wavesurfer;

    wavesurfer.on('ready', () => {
      setDuration(wavesurfer.getDuration());
      setWaveformReady(true);
    });
    wavesurfer.on('play', () => setIsPlaying(true));
    wavesurfer.on('pause', () => setIsPlaying(false));
    wavesurfer.on('timeupdate', (time) => setCurrentTime(time));
    wavesurfer.on('seeking', (time) => setCurrentTime(time));
    wavesurfer.on('finish', () => {
      setIsPlaying(false);
      setCurrentTime(0);
    });
    wavesurfer.on('error', () => setError('No se pudo cargar el audio.'));

    return () => {
      wavesurfer.destroy();
      wavesurferRef.current = null;
    };
  }, [audioUrl]);

  const togglePlay = useCallback(() => wavesurferRef.current?.playPause(), []);
  const toggleMute = useCallback(() => {
    const ws = wavesurferRef.current;
    if (!ws) return;
    const next = !ws.getMuted();
    ws.setMuted(next);
    setMuted(next);
  }, []);

  const handleDownload = useCallback(async () => {
    if (!onDownload || downloading) return;
    setDownloading(true);
    try {
      await onDownload();
    } finally {
      setDownloading(false);
    }
  }, [onDownload, downloading]);

  // --- Estado: aún sin audio ---
  if (!audioUrl) {
    return (
      <div
        className={cn(
          'rounded-xl border border-dashed p-8 text-center transition-colors',
          pending ? 'border-primary/40 bg-primary/[0.04]' : 'bg-muted/30'
        )}
        aria-live="polite"
      >
        {pending ? (
          <>
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-primary/15 text-primary">
              <Loader2 className="h-5 w-5 animate-spin" aria-hidden />
            </div>
            <p className="mt-3 text-sm font-medium">Generando el audio…</p>
            <p className="mt-1 text-xs text-muted-foreground">La onda aparecerá aquí en un instante.</p>
            <div className="mx-auto mt-5 flex h-12 max-w-sm items-end justify-center gap-1" aria-hidden>
              {[0.4, 0.75, 0.55, 1, 0.65, 0.35, 0.85, 0.5].map((h, i) => (
                <span
                  key={i}
                  className="w-1.5 origin-bottom rounded-full bg-primary/40 animate-equalize"
                  style={{ height: `${h * 100}%`, animationDelay: `${i * 90}ms` }}
                />
              ))}
            </div>
          </>
        ) : (
          <>
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-muted text-muted-foreground">
              <AudioLines className="h-5 w-5" aria-hidden />
            </div>
            <p className="mt-3 text-sm font-medium">Aquí aparecerá tu audio</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Elige una voz, escribe el texto y pulsa «Sintetizar voz».
            </p>
          </>
        )}
      </div>
    );
  }

  // --- Estado: audio listo ---
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="flex items-center gap-2 text-sm font-medium">
            <span
              className={cn(
                'flex h-2 w-2 rounded-full',
                isPlaying ? 'bg-primary' : 'bg-muted-foreground/40'
              )}
              aria-hidden
            />
            {isPlaying ? 'Reproduciendo' : 'Listo para escuchar'}
          </span>
        </div>
        <Badge variant="soft">WAV · 24 kHz · mono</Badge>
      </div>

      <div
        ref={containerRef}
        role="img"
        aria-label="Forma de onda del audio sintetizado"
        className="overflow-hidden rounded-xl border bg-muted/30 px-3 py-2"
      />

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-destructive/30 bg-destructive/[0.07] p-3 text-sm text-destructive"
        >
          {error}
        </div>
      )}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={() => wavesurferRef.current?.skip(-5)}
            disabled={!waveformReady}
            aria-label="Retroceder 5 segundos"
          >
            <RotateCcw className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            variant="default"
            size="icon"
            onClick={togglePlay}
            disabled={!waveformReady}
            aria-label={isPlaying ? 'Pausar' : 'Reproducir'}
            aria-pressed={isPlaying}
            className="h-11 w-11 rounded-full"
          >
            {isPlaying ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5 translate-x-[1px]" />}
          </Button>
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={() => wavesurferRef.current?.skip(5)}
            disabled={!waveformReady}
            aria-label="Adelantar 5 segundos"
          >
            <RotateCw className="h-4 w-4" />
          </Button>
        </div>

        <div className="tabular flex items-center gap-1 text-sm text-muted-foreground">
          <span className="text-foreground">{formatTime(currentTime)}</span>
          <span aria-hidden>/</span>
          <span>{formatTime(duration)}</span>
        </div>

        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={toggleMute}
            disabled={!waveformReady}
            aria-label={muted ? 'Activar el sonido' : 'Silenciar'}
            aria-pressed={muted}
          >
            {muted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
          </Button>
          <Button
            type="button"
            variant="soft"
            onClick={handleDownload}
            disabled={downloading}
            className="gap-2"
            aria-label="Descargar el audio en WAV"
          >
            {downloading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Download className="h-4 w-4" />
            )}
            <span className="hidden sm:inline">Descargar</span>
          </Button>
        </div>
      </div>
    </div>
  );
}
