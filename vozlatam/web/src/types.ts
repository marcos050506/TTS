/**
 * Tipos que reflejan el contrato API del backend (§3 ARQUITECTURA_WEB_MVP.md)
 */

export interface Voice {
  id: string;
  name: string;
  split: 'train' | 'dev' | 'eval';
  duration_s: number;
  ref_url: string;
  ref_text: string;
  lang: string;
  tags: string[];
}

export interface SynthesizeRequest {
  voice_id: string;
  text: string;
  speed?: number;
  seed?: number;
}

export interface SynthesizeResponse {
  job_id: string;
  voice_id: string;
  audio_url: string;
  duration_s: number;
  sample_rate: number;
  format: 'wav';
  engine: 'mock' | 'cosyvoice';
  elapsed_s: number;
}

export interface HealthResponse {
  status: 'ok' | 'degraded' | 'down';
  engine: 'mock' | 'cosyvoice';
  engine_ready: boolean;
  version: string;
}

export type EngineStatus = 'mock' | 'connected' | 'down' | 'checking';

export interface StudioState {
  status: 'idle' | 'synthesizing' | 'ready' | 'error';
  selectedVoice: Voice | null;
  text: string;
  speed: number;
  seed: number | null;
  result: SynthesizeResponse | null;
  error: string | null;
  engineStatus: EngineStatus;
}