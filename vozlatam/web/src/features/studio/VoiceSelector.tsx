'use client';

import { useState, useRef, useEffect } from 'react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Play, Pause } from 'lucide-react';
import type { Voice } from '@/types';

interface VoiceSelectorProps {
  voices: Voice[];
  selectedVoice: Voice | null;
  onSelect: (voice: Voice) => void;
  filter: 'all' | 'train' | 'held-out';
  onFilterChange: (filter: 'all' | 'train' | 'held-out') => void;
}

export function VoiceSelector({
  voices,
  selectedVoice,
  onSelect,
  filter,
  onFilterChange,
}: VoiceSelectorProps) {
  const [playingVoiceId, setPlayingVoiceId] = useState<string | null>(null);
  const audioRefs = useRef<Map<string, HTMLAudioElement>>(new Map());

  // Cleanup audio elements on unmount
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

  const filteredVoices = voices.filter((voice) => {
    if (filter === 'train') return voice.split === 'train';
    if (filter === 'held-out') return voice.split !== 'train';
    return true;
  });

  const handlePlayPreview = (voice: Voice) => {
    const existingAudio = audioRefs.current.get(voice.id);

    if (playingVoiceId === voice.id && existingAudio && !existingAudio.paused) {
      existingAudio.pause();
      setPlayingVoiceId(null);
      return;
    }

    // Pause any currently playing audio
    if (playingVoiceId && playingVoiceId !== voice.id) {
      const currentAudio = audioRefs.current.get(playingVoiceId);
      if (currentAudio) {
        currentAudio.pause();
        currentAudio.currentTime = 0;
      }
    }

    let audio = audioRefs.current.get(voice.id);
    if (!audio) {
      audio = new Audio(voice.ref_url);
      audioRefs.current.set(voice.id, audio);

      audio.onended = () => {
        setPlayingVoiceId(null);
      };

      audio.onerror = () => {
        setPlayingVoiceId(null);
        console.error(`Failed to load preview for voice ${voice.id}`);
      };
    }

    audio.currentTime = 0;
    audio.play().catch((err) => {
      console.error('Error playing audio:', err);
      setPlayingVoiceId(null);
    });

    setPlayingVoiceId(voice.id);
  };

  const isPlaying = (voiceId: string) => playingVoiceId === voiceId;

  return (
    <div className="space-y-4">
      {/* Filter tabs */}
      <div className="flex gap-2" role="tablist" aria-label="Filtrar voces">
        {(['all', 'train', 'held-out'] as const).map((f) => (
          <button
            key={f}
            role="tab"
            aria-selected={filter === f}
            onClick={() => onFilterChange(f)}
            className={cn(
              'px-3 py-1.5 text-sm rounded-md transition-colors',
              filter === f
                ? 'bg-primary text-primary-foreground'
                : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground'
            )}
          >
            {f === 'all' ? 'Todas' : f === 'train' ? 'Train' : 'Held-out'}
          </button>
        ))}
      </div>

      {/* Voices grid */}
      <div
        className="grid gap-4"
        style={{
          gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
        }}
        role="listbox"
        aria-label="Voces disponibles"
      >
        {filteredVoices.length === 0 ? (
          <div className="col-span-full text-center py-8 text-muted-foreground">
            No hay voces disponibles con este filtro.
          </div>
        ) : (
          filteredVoices.map((voice) => (
            <VoiceCard
              key={voice.id}
              voice={voice}
              isSelected={selectedVoice?.id === voice.id}
              isPlaying={isPlaying(voice.id)}
              onClick={() => onSelect(voice)}
              onPlayClick={(e) => {
                e.stopPropagation();
                handlePlayPreview(voice);
              }}
            />
          ))
        )}
      </div>
    </div>
  );
}

interface VoiceCardProps {
  voice: Voice;
  isSelected: boolean;
  isPlaying: boolean;
  onClick: () => void;
  onPlayClick: (e: React.MouseEvent) => void;
}

function VoiceCard({ voice, isSelected, isPlaying, onClick, onPlayClick }: VoiceCardProps) {
  const splitLabel = voice.split === 'train' ? 'Train' : voice.split === 'dev' ? 'Dev' : 'Eval';
  const splitColor =
    voice.split === 'train'
      ? 'bg-green-100 text-green-800'
      : voice.split === 'dev'
      ? 'bg-yellow-100 text-yellow-800'
      : 'bg-red-100 text-red-800';

  return (
    <Card
      className={cn(
        'cursor-pointer transition-all',
        isSelected
          ? 'ring-2 ring-primary border-primary'
          : 'hover:border-accent hover:shadow-md'
      )}
      onClick={onClick}
      role="option"
      aria-selected={isSelected}
    >
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg truncate">{voice.name}</CardTitle>
          <Badge className={cn(splitColor, 'text-xs')}>{splitLabel}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3 pt-0">
        <div className="flex items-center gap-2 text-sm text-muted-foreground">
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded-full bg-muted" />
            {voice.lang}
          </span>
          <span>•</span>
          <span>{voice.duration_s.toFixed(1)}s</span>
        </div>

        <p className="text-xs text-muted-foreground line-clamp-2">{voice.ref_text}</p>

        <div className="flex items-center gap-2 pt-2">
          <Button
            variant="outline"
            size="sm"
            className="flex-1 gap-1"
            onClick={onPlayClick}
            aria-label={isPlaying ? `Detener preview de ${voice.name}` : `Reproducir preview de ${voice.name}`}
            disabled={isPlaying}
          >
            {isPlaying ? (
              <>
                <Pause className="h-4 w-4" />
                Reproduciendo...
              </>
            ) : (
              <>
                <Play className="h-4 w-4" />
                Preview
              </>
            )}
          </Button>
          <Button
            variant={isSelected ? 'default' : 'ghost'}
            size="sm"
            onClick={onClick}
            className="flex-1"
            disabled={isSelected}
          >
            {isSelected ? 'Seleccionada' : 'Seleccionar'}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}