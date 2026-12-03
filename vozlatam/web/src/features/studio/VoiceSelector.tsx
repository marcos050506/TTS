'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import { cn } from '@/lib/utils';
import { Input } from '@/components/ui/input';
import { api } from '@/lib/api';
import { AlertCircle, Check, Loader2, Pause, Play, Search } from 'lucide-react';
import type { Voice } from '@/types';

type VoiceFilter = 'all' | 'train' | 'held-out';

interface VoiceSelectorProps {
  voices: Voice[];
  selectedVoice: Voice | null;
  onSelect: (voice: Voice) => void;
  filter: VoiceFilter;
  onFilterChange: (filter: VoiceFilter) => void;
  disabled?: boolean;
}

const FILTERS: { id: VoiceFilter; label: string }[] = [
  { id: 'all', label: 'Todas' },
  { id: 'train', label: 'Train' },
  { id: 'held-out', label: 'Held-out' },
];

function splitMeta(split: Voice['split']) {
  switch (split) {
    case 'train':
      return { label: 'Train', className: 'bg-success/12 text-success' };
    case 'dev':
      return { label: 'Dev', className: 'bg-warning/15 text-warning' };
    default:
      return { label: 'Eval', className: 'bg-destructive/12 text-destructive' };
  }
}

function Equalizer() {
  return (
    <span className="flex h-4 items-end gap-[2px]" aria-hidden>
      <span className="h-full w-[2px] origin-bottom rounded-full bg-current animate-equalize" />
      <span className="h-full w-[2px] origin-bottom rounded-full bg-current animate-equalize [animation-delay:150ms]" />
      <span className="h-full w-[2px] origin-bottom rounded-full bg-current animate-equalize [animation-delay:300ms]" />
    </span>
  );
}

export function VoiceSelector({
  voices,
  selectedVoice,
  onSelect,
  filter,
  onFilterChange,
  disabled = false,
}: VoiceSelectorProps) {
  const [query, setQuery] = useState('');
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  const [errorId, setErrorId] = useState<string | null>(null);
  const audioRefs = useRef<Map<string, HTMLAudioElement>>(new Map());

  // Detiene y libera todo audio al desmontar.
  useEffect(() => {
    const refs = audioRefs.current;
    return () => {
      refs.forEach((audio) => {
        audio.pause();
        audio.src = '';
      });
      refs.clear();
    };
  }, []);

  const filteredVoices = useMemo(() => {
    const q = query.trim().toLowerCase();
    return voices.filter((voice) => {
      if (filter === 'train' && voice.split !== 'train') return false;
      if (filter === 'held-out' && voice.split === 'train') return false;
      if (!q) return true;
      return (
        voice.name.toLowerCase().includes(q) ||
        voice.ref_text.toLowerCase().includes(q) ||
        voice.id.toLowerCase().includes(q)
      );
    });
  }, [voices, filter, query]);

  const counts = useMemo(
    () => ({
      train: voices.filter((v) => v.split === 'train').length,
      heldOut: voices.filter((v) => v.split !== 'train').length,
    }),
    [voices]
  );

  /** Reproduce o detiene el preview de una voz (permite pausar mientras suena). */
  const togglePreview = (voice: Voice) => {
    if (disabled) return;

    let audio = audioRefs.current.get(voice.id);
    if (!audio) {
      // ref_url es relativo (/api/v1/...); se resuelve contra el backend real.
      audio = new Audio(api.getVoiceRefUrl(voice.id));
      audio.preload = 'auto';
      audioRefs.current.set(voice.id, audio);

      audio.onplay = () => {
        setLoadingId(null);
        setPlayingId(voice.id);
      };
      audio.onpause = () => setPlayingId((cur) => (cur === voice.id ? null : cur));
      audio.onended = () => {
        audio!.currentTime = 0;
        setPlayingId((cur) => (cur === voice.id ? null : cur));
      };
      audio.onerror = () => {
        setLoadingId(null);
        setPlayingId((cur) => (cur === voice.id ? null : cur));
        setErrorId(voice.id);
      };
    }

    // Si ya suena esta voz, pausar (permite detener el preview).
    if (playingId === voice.id && !audio.paused) {
      audio.pause();
      return;
    }

    // Detener cualquier otra reproducción en curso.
    audioRefs.current.forEach((other, id) => {
      if (id !== voice.id && !other.paused) {
        other.pause();
        other.currentTime = 0;
      }
    });

    setErrorId(null);
    setLoadingId(voice.id);
    audio.currentTime = 0;
    audio.play().catch(() => {
      setLoadingId(null);
      setErrorId(voice.id);
    });
  };

  return (
    <div className="flex h-full flex-col gap-4">
      {/* Filtro segmentado + búsqueda */}
      <div className="space-y-3">
        <div
          role="group"
          aria-label="Filtrar voces por conjunto"
          className="inline-flex w-full rounded-lg border bg-muted/50 p-0.5"
        >
          {FILTERS.map((f) => (
            <button
              key={f.id}
              type="button"
              aria-pressed={filter === f.id}
              onClick={() => onFilterChange(f.id)}
              className={cn(
                'flex-1 rounded-md px-3 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
                filter === f.id
                  ? 'bg-card text-foreground shadow-soft'
                  : 'text-muted-foreground hover:text-foreground'
              )}
            >
              {f.label}
            </button>
          ))}
        </div>

        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
          <Input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            disabled={disabled}
            placeholder="Buscar por nombre o frase…"
            aria-label="Buscar voz"
            className="h-10 pl-9"
          />
        </div>
      </div>

      {/* Lista de voces */}
      <ul
        aria-label="Voces disponibles"
        className="-mr-2 max-h-[24rem] space-y-2 overflow-y-auto pr-2 lg:max-h-none lg:flex-1"
      >
        {filteredVoices.length === 0 ? (
          <li className="rounded-xl border border-dashed py-14 text-center text-sm text-muted-foreground">
            No hay voces que coincidan con este filtro.
          </li>
        ) : (
          filteredVoices.map((voice) => {
            const selected = selectedVoice?.id === voice.id;
            const isPlaying = playingId === voice.id;
            const isLoading = loadingId === voice.id;
            const meta = splitMeta(voice.split);

            return (
              <li key={voice.id}>
                <div
                  className={cn(
                    'group flex items-center gap-2.5 rounded-xl border p-2.5 transition-all duration-200',
                    selected
                      ? 'border-primary/60 bg-primary/[0.07] ring-1 ring-primary/30'
                      : 'border-border/70 hover:border-border hover:bg-accent/50'
                  )}
                >
                  <button
                    type="button"
                    onClick={() => togglePreview(voice)}
                    disabled={disabled}
                    aria-pressed={isPlaying}
                    aria-label={
                      isPlaying ? `Detener la muestra de ${voice.name}` : `Escuchar la muestra de ${voice.name}`
                    }
                    className={cn(
                      'relative flex h-10 w-10 shrink-0 items-center justify-center rounded-full border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50',
                      isPlaying
                        ? 'border-primary bg-primary text-primary-foreground'
                        : 'border-border bg-background text-foreground hover:border-primary/50 hover:text-primary'
                    )}
                  >
                    {isLoading ? (
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
                    ) : isPlaying ? (
                      <Pause className="h-4 w-4" aria-hidden />
                    ) : (
                      <Play className="h-4 w-4 translate-x-[1px]" aria-hidden />
                    )}
                    {isPlaying && (
                      <span className="absolute inset-0 rounded-full ring-2 ring-primary/40 animate-pulse-ring" aria-hidden />
                    )}
                  </button>

                  <button
                    type="button"
                    onClick={() => onSelect(voice)}
                    aria-pressed={selected}
                    className="flex min-w-0 flex-1 items-start justify-between gap-3 rounded-lg text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    <span className="min-w-0">
                      <span className="flex items-center gap-2">
                        <span className="truncate text-sm font-medium">{voice.name}</span>
                        <span
                          className={cn(
                            'shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide',
                            meta.className
                          )}
                        >
                          {meta.label}
                        </span>
                        {isPlaying && <Equalizer />}
                      </span>
                      <span className="mt-0.5 flex items-center gap-1.5 text-[11px] tabular text-muted-foreground">
                        <span>{voice.lang}</span>
                        <span aria-hidden>·</span>
                        <span>{voice.duration_s.toFixed(1)} s</span>
                      </span>
                      <span className="mt-1 block line-clamp-2 text-xs leading-relaxed text-muted-foreground/80">
                        {voice.ref_text}
                      </span>
                    </span>
                    <span
                      className={cn(
                        'mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border transition-colors',
                        selected
                          ? 'border-primary bg-primary text-primary-foreground'
                          : 'border-border text-transparent'
                      )}
                      aria-hidden
                    >
                      <Check className="h-3 w-3" />
                    </span>
                  </button>
                </div>
                {errorId === voice.id && (
                  <p className="mt-1.5 flex items-center gap-1.5 px-2 text-[11px] text-destructive" role="alert">
                    <AlertCircle className="h-3 w-3" aria-hidden />
                    No se pudo cargar la muestra de esta voz.
                  </p>
                )}
              </li>
            );
          })
        )}
      </ul>

      <p className="text-xs text-muted-foreground" aria-live="polite">
        {filteredVoices.length} de {voices.length} voces ·{' '}
        <span className="tabular">{counts.train} train · {counts.heldOut} held-out</span>
      </p>
    </div>
  );
}
