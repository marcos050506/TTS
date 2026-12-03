/**
 * Cliente API para el backend de VozLatam
 * Usa NEXT_PUBLIC_API_BASE (default: http://localhost:8000)
 */

import type { Voice, SynthesizeRequest, SynthesizeResponse, HealthResponse } from '@/types';

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://localhost:8000';
const API_VERSION = '/api/v1';

function buildUrl(path: string): string {
  return `${API_BASE}${API_VERSION}${path}`;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorMessage = `Error ${response.status}: ${response.statusText}`;
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorMessage;
    } catch {
      // Ignore JSON parse error
    }
    throw new Error(errorMessage);
  }
  return response.json();
}

export const api = {
  /**
   * Health check del backend
   */
  async health(): Promise<HealthResponse> {
    const response = await fetch(buildUrl('/health'), {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });
    return handleResponse<HealthResponse>(response);
  },

  /**
   * Obtiene la lista de voces del catálogo
   */
  async getVoices(): Promise<Voice[]> {
    const response = await fetch(buildUrl('/voices'), {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
    });
    return handleResponse<Voice[]>(response);
  },

  /**
   * Obtiene la URL de preview de una voz (reference audio)
   */
  getVoiceRefUrl(voiceId: string): string {
    return buildUrl(`/voices/${voiceId}/ref`);
  },

  /**
   * Sintetiza texto con una voz específica
   */
  async synthesize(request: SynthesizeRequest): Promise<SynthesizeResponse> {
    const response = await fetch(buildUrl('/synthesize'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    });
    return handleResponse<SynthesizeResponse>(response);
  },

  /**
   * Obtiene la URL de audio sintetizado
   */
  getAudioUrl(jobId: string): string {
    return buildUrl(`/audio/${jobId}.wav`);
  },
};