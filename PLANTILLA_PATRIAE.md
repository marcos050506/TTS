# Plantilla de solicitud de licencia — Patriae (Voces Cubanas)

> **Estado:** lista para enviar. **Plazo pre-registrado:** 5 días hábiles desde el envío; sin respuesta a tiempo, Patriae queda **fuera del MVP** (plan §6.1c, Fase 3).
> **Acciones:** (1) comentario/issue en el repo de Patriae (SomosNLP), (2) mismo texto por el canal de contacto que tengan (email/formulario/Discord), (3) registrar fecha de envío abajo.

## Asunto

Consulta sobre licencia del corpus de audio cubano (Patriae) y el modelo `patriae-cuban-speech-tts-model`

## Mensaje

Hola, equipo de Patriae / SomosNLP:

Estoy construyendo **VozLatam**, un proyecto de síntesis de voz (TTS) para el español de Cuba, con datos propios grabados en Santiago de Cuba y fine-tuning de modelos abiertos (CosyVoice 3, Apache-2.0). Antes de usar cualquier material suyo, quiero aclarar por escrito lo que no está público:

1. **El modelo `somosnlp-hackathon-2026/patriae-cuban-speech-tts-model` es gated y declara CC-BY-NC-SA-4.0.** ¿Es esa la licencia definitiva de los pesos? ¿Permitirían términos distintos (p. ej. uso comercial o como teacher de un dataset sintético) previa solicitud?
2. **El modelo referencia el dataset `cuban-voices-dataset`, que no encuentro público.** ¿Existe/publicarán ese corpus de audio? Si existe: ¿bajo qué licencia (audio + transcripciones)? ¿Incluye consentimiento de los hablantes?
3. Si el corpus es privado: **¿hay algún canal para solicitar acceso/licencia**, o queda fuera del alcance de proyectos externos?
4. Para el corpus de texto (`patriae-cuban-literature-dataset`, CC-BY-NC-SA-4.0): ¿su uso como **prompts de texto** para generar audio sintético (no redistribuyendo el texto) entra dentro de la licencia, o requiere permiso aparte?

Contexto: uso interno de investigación + eventual servicio comercial de TTS con voces propias; nunca redistribuiría su corpus original. Si todo su material es NC-SA, igual nos sirve saberlo — ajustamos el alcance y no lo usamos comercialmente.

Gracias de antemano. Si prefieren, abro issue en el repo para dejar la respuesta documentada públicamente.

[Nombre]
VozLatam

## Issue (si se abre en GitHub)

**Título:** [LICENSE] ¿Bajo qué licencia se distribuye el dataset "Voces Cubanas"?

Cuerpo: el mensaje de arriba, más un enlace a la model card/repo donde se declara la licencia del código pero no la de los datos.

## Registro

| Campo | Valor |
|---|---|
| Fecha de envío | ______ (completar) |
| Canal(es) | ______ |
| Respuesta recibida | ______ |
| Decisión (≤ 5 días hábiles) | entra al MVP / queda fuera |
