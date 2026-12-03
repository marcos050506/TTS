'use client';

import { useState } from 'react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Slider } from '@/components/ui/slider';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Loader2, Sparkles } from 'lucide-react';

const MAX_CHARS = 500;

const CUBAN_PRESETS = [
  {
    label: 'Saludo casual',
    text: '¡Asere, qué bola! ¿Cómo anda la cosa por ahí?',
  },
  {
    label: 'Despedida',
    text: 'Bueno, me piro que tengo jaleo. ¡Nos vemos luego, consorte!',
  },
  {
    label: 'Expresión de sorpresa',
    text: '¡No jodas, compay! ¡Eso no me lo esperaba ni en sueños!',
  },
  {
    label: 'Pregunta cotidiada',
    text: 'Oye, ¿tú sabes dónde puedo pillar un almendrón pa\' ir pa\'l centro?',
  },
  {
    label: 'Comentario de comida',
    text: 'Mi madre hace un congrí que te chupas los dedos, de verdad.',
  },
];

interface TextComposerProps {
  text: string;
  onTextChange: (text: string) => void;
  speed: number;
  onSpeedChange: (speed: number) => void;
  seed: number | null;
  onSeedChange: (seed: number | null) => void;
  disabled?: boolean;
}

export function TextComposer({
  text,
  onTextChange,
  speed,
  onSpeedChange,
  seed,
  onSeedChange,
  disabled = false,
}: TextComposerProps) {
  const [showPresets, setShowPresets] = useState(false);
  const charCount = text.length;

  const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    const newText = e.target.value;
    if (newText.length <= MAX_CHARS) {
      onTextChange(newText);
    }
  };

  const applyPreset = (presetText: string) => {
    onTextChange(presetText);
    setShowPresets(false);
  };

  const handleSpeedChange = (value: number[]) => {
    onSpeedChange(value[0]);
  };

  const handleSeedChange = (value: number[]) => {
    onSeedChange(value[0] === 0 ? null : value[0]);
  };

  const generateRandomSeed = () => {
    onSeedChange(Math.floor(Math.random() * 1000000));
  };

  const clearSeed = () => {
    onSeedChange(null);
  };

  return (
    <Card className="w-full">
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          Compositor de texto
          <Badge variant="outline" className="text-xs">
            {charCount}/{MAX_CHARS}
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Textarea */}
        <div className="space-y-2">
          <Label htmlFor="text-input" className="text-sm font-medium">
            Texto a sintetizar (máx. {MAX_CHARS} caracteres)
          </Label>
          <Textarea
            id="text-input"
            value={text}
            onChange={handleTextChange}
            disabled={disabled}
            rows={4}
            placeholder="Escribe aquí el texto que quieres sintetizar en español cubano..."
            className={cn(
              'resize-none transition-colors',
              charCount > MAX_CHARS * 0.9 && 'border-orange-500 focus:ring-orange-500',
              charCount >= MAX_CHARS && 'border-red-500 focus:ring-red-500'
            )}
            aria-describedby="char-count"
          />
          <div className="flex items-center justify-between">
            <span
              id="char-count"
              className={cn(
                'text-xs',
                charCount >= MAX_CHARS ? 'text-red-500' : charCount > MAX_CHARS * 0.9 ? 'text-orange-500' : 'text-muted-foreground'
              )}
            >
              {charCount} / {MAX_CHARS} caracteres
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowPresets(!showPresets)}
              disabled={disabled}
              className="gap-1"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Presets cubanos
            </Button>
          </div>
        </div>

        {/* Presets dropdown */}
        {showPresets && (
          <div className="space-y-2 border rounded-lg p-3 bg-accent animate-in fade-in slide-in-from-top-2">
            <p className="text-xs text-muted-foreground">Haz clic para usar:</p>
            <div className="flex flex-wrap gap-2">
              {CUBAN_PRESETS.map((preset, i) => (
                <Button
                  key={i}
                  variant="outline"
                  size="sm"
                  onClick={() => applyPreset(preset.text)}
                  disabled={disabled}
                  className="text-xs h-auto px-3 py-1.5"
                >
                  {preset.label}
                </Button>
              ))}
            </div>
          </div>
        )}

        {/* Parameters */}
        <div className="grid gap-4 sm:grid-cols-2">
          {/* Speed slider */}
          <div className="space-y-2">
            <Label htmlFor="speed" className="flex items-center justify-between text-sm">
              Velocidad
              <Badge variant="secondary" className="text-xs">
                {speed.toFixed(1)}x
              </Badge>
            </Label>
            <Slider
              id="speed"
              value={[speed]}
              onValueChange={handleSpeedChange}
              max={2.0}
              min={0.5}
              step={0.1}
              disabled={disabled}
              aria-label="Velocidad de síntesis"
            />
            <div className="flex justify-between text-xs text-muted-foreground">
              <span>0.5x (lento)</span>
              <span>2.0x (rápido)</span>
            </div>
          </div>

          {/* Seed slider */}
          <div className="space-y-2">
            <Label htmlFor="seed" className="flex items-center justify-between text-sm">
              Semilla (seed)
              <div className="flex items-center gap-2">
                {seed !== null ? (
                  <Badge variant="secondary" className="text-xs">
                    {seed}
                  </Badge>
                ) : (
                  <Badge variant="outline" className="text-xs">
                    Aleatoria
                  </Badge>
                )}
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={generateRandomSeed}
                  disabled={disabled}
                  aria-label="Generar semilla aleatoria"
                  className="h-6 w-6"
                >
                  <Loader2 className="h-3.5 w-3.5" />
                </Button>
                {seed !== null && (
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={clearSeed}
                    disabled={disabled}
                    aria-label="Usar semilla aleatoria"
                    className="h-6 w-6"
                  >
                    <span className="text-xs">✕</span>
                  </Button>
                )}
              </div>
            </Label>
            <Slider
              id="seed"
              value={[seed ?? 0]}
              onValueChange={handleSeedChange}
              max={999999}
              min={0}
              step={1}
              disabled={disabled}
              aria-label="Semilla para reproducibilidad (0 = aleatoria)"
            />
            <p className="text-xs text-muted-foreground">
              0 = semilla aleatoria cada vez. Usa un número fijo para resultados reproducibles.
            </p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}