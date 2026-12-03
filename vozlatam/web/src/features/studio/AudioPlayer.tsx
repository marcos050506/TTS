'use client';

import { useEffect, useRef, useState, useCallback } from 'react';
import WaveSurfer from 'wavesurfer.js';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Play, Pause, Volume2, VolumeX, Download, SkipBack, SkipForward } from 'lucide-react';

interface AudioPlayerProps {
  audioUrl: string | null;
  jobId: string | null;
  onDownload?: () => void;
}

export function AudioPlayer({ audioUrl, jobId, onDownload }: AudioPlayerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wavesurferRef = useRef<WaveSurfer | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [duration, setDuration] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [waveformReady, setWaveformReady] = useState(false);

  // Initialize WaveSurfer
  useEffect(() => {
    if (!containerRef.current || !audioUrl) return;

    // Destroy existing instance
    if (wavesurferRef.current) {
      wavesurferRef.current.destroy();
      wavesurferRef.current = null;
    }

    setWaveformReady(false);
    setError(null);

    const wavesurfer = WaveSurfer.create({
      container: containerRef.current,
      waveColor: 'rgb(99 102 241)', // indigo-500
      progressColor: 'rgb(79 70 229)', // indigo-600
      cursorColor: 'rgb(165 180 252)', // indigo-300
      barWidth: 2,
      barGap: 1,
      barRadius: 2,
      height: 80,
      normalize: true,
      url: audioUrl,
      backend: 'WebAudio',
      mediaControls: false,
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
    wavesurfer.on('finish', () => {
      setIsPlaying(false);
      setCurrentTime(0);
    });
    wavesurfer.on('audioprocess', () => {
      setCurrentTime(wavesurfer.getCurrentTime());
    });
    wavesurfer.on('error', (err) => {
      console.error('WaveSurfer error:', err);
      setError('Error al cargar el audio');
    });

    return () => {
      wavesurfer.destroy();
      wavesurferRef.current = null;
    };
  }, [audioUrl]);

  const togglePlay = useCallback(() => {
    if (wavesurferRef.current) {
      wavesurferRef.current.playPause();
    }
  }, []);

  const toggleMute = useCallback(() => {
    if (wavesurferRef.current) {
      wavesurferRef.current.setMuted(!wavesurferRef.current.getMuted());
    }
  }, []);

  const seekBackward = useCallback(() => {
    if (wavesurferRef.current) {
      wavesurferRef.current.skip(-5);
    }
  }, []);

  const seekForward = useCallback(() => {
    if (wavesurferRef.current) {
      wavesurferRef.current.skip(5);
    }
  }, []);

  const handleDownload = useCallback(() => {
    if (onDownload) {
      onDownload();
    } else if (audioUrl) {
      const a = document.createElement('a');
      a.href = audioUrl;
      a.download = `vozlatam-${jobId ?? 'audio'}.wav`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    }
  }, [audioUrl, jobId, onDownload]);

  const formatTime = (time: number) => {
    const mins = Math.floor(time / 60);
    const secs = Math.floor(time % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  if (!audioUrl) {
    return (
      <Card className="w-full">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            Reproductor
            <Badge variant="outline">Sin audio</Badge>
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-center py-8 text-muted-foreground">
            <p>Sintetiza un texto para ver el reproductor aquí.</p>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="w-full">
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          Reproductor
          <Badge variant="default">WAV 24kHz mono</Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Waveform */}
        <div
          ref={containerRef}
          className="rounded-lg bg-muted/50 overflow-hidden"
          role="img"
          aria-label="Forma de onda del audio sintetizado"
        />

        {/* Error state */}
        {error && (
          <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-3" role="alert">
            {error}
          </div>
        )}

        {/* Controls */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          {/* Transport controls */}
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="icon"
              onClick={seekBackward}
              disabled={!waveformReady}
              aria-label="Retroceder 5 segundos"
            >
              <SkipBack className="h-4 w-4" />
            </Button>
            <Button
              variant={isPlaying ? 'secondary' : 'default'}
              size="lg"
              onClick={togglePlay}
              disabled={!waveformReady}
              aria-label={isPlaying ? 'Pausar' : 'Reproducir'}
              className="min-w-[56px]"
            >
              {isPlaying ? <Pause className="h-5 w-5" /> : <Play className="h-5 w-5" />}
            </Button>
            <Button
              variant="outline"
              size="icon"
              onClick={seekForward}
              disabled={!waveformReady}
              aria-label="Adelantar 5 segundos"
            >
              <SkipForward className="h-4 w-4" />
            </Button>
          </div>

          {/* Time display */}
          <div className="flex items-center gap-2 text-sm font-mono text-muted-foreground">
            <span>{formatTime(currentTime)}</span>
            <span>/</span>
            <span>{formatTime(duration)}</span>
          </div>

          {/* Volume & Download */}
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="icon"
              onClick={toggleMute}
              aria-label={wavesurferRef.current?.getMuted() ? 'Activar sonido' : 'Silenciar'}
            >
              {wavesurferRef.current?.getMuted() ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
            </Button>
            <Button
              variant="outline"
              size="icon"
              onClick={handleDownload}
              aria-label="Descargar WAV"
            >
              <Download className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}