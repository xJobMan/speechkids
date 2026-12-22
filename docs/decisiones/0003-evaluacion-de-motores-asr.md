# ADR-0003: Evaluación de variantes de Whisper para detectar errores de pronunciación

- **Estado:** parcialmente aceptada (D1 y D2 aceptadas; D3 a D6 propuestas, pendientes de las Fases 1c y 7).
- **Fecha:** 2026-12-22
- **Autoría:** líder de proyecto, con datos generados por el arnés `spike/eval/` (Fase 1b).
- **Resultados completos:** `spike/results/summary.md` y un CSV por motor en `spike/results/`.

## Contexto

El SPEC original decide por texto: transcribir con Whisper `base` y marcar "acierto" solo si el CER contra la palabra objetivo es 0. El SPEC incluye además un `initial_prompt` que contiene la palabra objetivo. Antes de fijar el motor había que comprobar con datos si esa regla detecta de verdad los errores de pronunciación o si el modelo "autocorrige" lo que oye.

## Método

- **Datos:** 139 grabaciones de 5 hablantes adultos (S01 a S04 y S07) que simulan errores de pronunciación con 14 palabras y 28 producciones por hablante. Hay 75 errores reales y 64 producciones correctas. A S04 le falta la grabación correcta de "mesa". El hablante S00 (pruebas) se excluyó.
- **Motores:** `faster-whisper` 1.2.1, CPU, int8, `temperature=0.0`, `language="es"`, `condition_on_previous_text=False`, `vad_filter=False`. Cinco variantes: `base` sin prompt, `base` con el prompt del SPEC (incluye la palabra objetivo), `base` con prompt neutro ("Palabra aislada en español."), `small` sin prompt y `small` con el prompt del SPEC.
- **Regla de decisión:** la del SPEC. Se normaliza el texto (minúsculas, sin acentos ni signos) y hay "acierto" solo si CER == 0.
- **Equipo:** CPU Intel de 20 hilos lógicos, 31.7 GB de RAM, Windows 11, Python 3.13.7.
- **Intervalos:** IC 95 % de Wilson sobre los clips. No son independientes (mismo hablante y mismo ítem), así que los intervalos son optimistas.

## Resultados

FAR es el porcentaje de errores reales aceptados como acierto. FRR es el porcentaje de producciones correctas rechazadas.

| Motor | FAR (IC 95 %) | FRR (IC 95 %) | Exactitud | Latencia mediana |
|---|---|---|---|---|
| base | 4.0 % (3/75) [1.4 a 11.1] | 25.0 % (16/64) [16.0 a 36.8] | 86.3 % | 0.39 s |
| base, prompt neutro | 1.3 % (1/75) [0.2 a 7.2] | 17.2 % (11/64) [9.9 a 28.2] | 91.4 % | 0.32 s |
| base, prompt con la palabra (SPEC) | 24.0 % (18/75) [15.8 a 34.8] | 3.1 % (2/64) [0.9 a 10.7] | 85.6 % | 0.31 s |
| small | 6.7 % (5/75) [2.9 a 14.7] | 4.7 % (3/64) [1.6 a 12.9] | 94.2 % | 1.01 s |
| small, prompt con la palabra (SPEC) | 22.7 % (17/75) [14.7 a 33.3] | 0.0 % (0/64) [0.0 a 5.7] | 87.8 % | 1.23 s |

## Hallazgos

1. **El `initial_prompt` con la palabra objetivo hace que Whisper acepte errores.** El FAR sube de 1.3 a 6.7 % sin la palabra hasta 22.7 a 24.0 % con ella, en ambos tamaños de modelo. Los intervalos no se solapan con los de las variantes sin la palabra. Con prompt neutro el efecto desaparece, así que el sesgo viene de la palabra, no de tener un prompt.
2. **Sin prompt, `base` rechaza demasiadas producciones correctas** (FRR 17 a 25 %). En una aplicación infantil es un problema: se le diría "inténtalo de nuevo" a un niño que habló bien. `small` equilibra mejor (FAR 6.7 %, FRR 4.7 %).
3. **Los errores aceptados sin prompt se concentran en pocos ítems.** Son pseudopalabras derivadas de palabras muy conocidas: "caraco" (caracol) en `base` y "etrella" (estrella) en 5 de 5 hablantes con `small`. Ninguna producción que fuera una palabra real del español fue aceptada sin prompt (0/45). La muestra efectiva es de unos 15 ítems de error, no de 75.
4. **Detectar que hubo un error no es identificar cuál.** Entre los errores detectados, entre 21 % y 44 % (según el motor) se detectaron porque Whisper transcribió algo distinto a lo dicho, no porque reprodujera fielmente el error. Ejemplos de `small`: "data" transcrito como "¡Nada!", "calo" como "Carlos Carlos". Con esa señal no se puede diagnosticar qué fonema falla.
5. **La comparación ortográfica penaliza pronunciaciones legítimas del español de México.** Ejemplos de falsos rechazos: "Meza" (seseo), "Estreya" (yeísmo), "Lovo" (b/v). "ferrocarril" fue la palabra más rechazada (palabra larga y difícil para el modelo).
6. **Whisper alucina y puede producir palabras inadecuadas** en clips cortos (se observó una groserería y frases sin relación con lo dicho). Nunca se debe mostrar la transcripción cruda a un niño.
7. **Rendimiento:** pico de RAM de 882.6 MB en el proceso de evaluación, que tenía cargados ambos modelos. Las latencias se midieron en una máquina de 20 hilos y no son extrapolables a un servidor gratuito con 1 a 2 vCPU.

## Limitaciones

- Hablantes adultos que simulan errores; no hay voces de niños. Las conclusiones no se pueden extender a habla infantil.
- 5 hablantes, 14 palabras y 15 ítems de error. La clasificación "palabra real" frente a "pseudopalabra" es un juicio manual.
- Se usó `faster-whisper` (int8), no la implementación de OpenAI que cita el SPEC, y el `beam_size` quedó en el valor por defecto del paquete.
- La normalización es ortográfica, no fonética.

## Decisiones

- **D1 (aceptada):** eliminar del SPEC el `initial_prompt` que contiene la palabra objetivo.
- **D2 (aceptada):** el texto reconocido nunca se muestra al niño. La retroalimentación se genera solo a partir de la decisión del sistema.
- **D3 (propuesta):** `small` sin prompt es el candidato provisional entre las variantes de Whisper. Falta medir latencia y memoria en el hosting objetivo.
- **D4 (propuesta):** comparar con normalización fonética del español de México (seseo, yeísmo, b/v, h muda) en lugar de ortográfica, y filtrar alucinaciones con `no_speech_prob` y `avg_logprob` (umbrales por calibrar).
- **D5 (propuesta):** Fase 1c, que evalúa un reconocedor de fonemas con el mismo arnés para obtener evidencia a nivel de fonema y poder diagnosticar el tipo de error.
- **D6 (propuesta):** una segunda ronda de grabación con más ítems de error del tipo "pseudopalabra de palabra conocida" (por ejemplo omisión en grupos consonánticos), que es donde fallan los motores.

## Reproducción

Desde `spike/`, con el entorno activado y `requirements-eval.txt` instalado:

```
python eval/run_eval.py --allow-incomplete
```

Los audios no están en el repositorio (`spike/data/` está ignorado). Los CSV de `spike/results/` contienen transcripciones y métricas, sin audio.
