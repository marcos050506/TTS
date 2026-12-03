/**
 * Descarga robusta de audio.
 *
 * El backend está en otro origen (localhost:8000) que la web (localhost:3000),
 * y el atributo `download` de un <a> se ignora entre orígenes: al hacer clic,
 * el navegador navegaría a la URL del WAV en lugar de descargar. La solución
 * fiable es traer el audio con `fetch` (permitido por el CORS del backend),
 * convertirlo a Blob y descargar desde una object URL del mismo origen.
 */
export async function downloadAudioFile(url: string, filename: string): Promise<void> {
  const response = await fetch(url, { method: 'GET' });
  if (!response.ok) {
    throw new Error(`No se pudo descargar el audio (HTTP ${response.status})`);
  }

  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);

  try {
    const anchor = document.createElement('a');
    anchor.href = objectUrl;
    anchor.download = filename;
    anchor.rel = 'noopener';
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
  } finally {
    // Liberar la object URL en cuanto el navegador termine de usarla.
    window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
  }
}
