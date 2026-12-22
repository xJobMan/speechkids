# Resumen de evaluación de motores ASR

- Fecha de evaluación: 2026-12-22 21:07 UTC
- Grabaciones evaluadas: 139
- Hablantes evaluados: S01 (28), S02 (28), S03 (28), S04 (27), S07 (28)
- Pico de RAM del proceso: 882.6 MB
- Entradas del manifest sin audio local ignoradas: 28 (S20: 28).
- Hablantes con menos de 28 grabaciones en la ronda 1 (evaluación original): S04: 27, S20: 0.

## Entorno

- CPU: Intel64 Family 6 Model 151 Stepping 2, GenuineIntel (20 hilos lógicos)
- RAM total: 31.72 GB
- SO: Windows-11-10.0.26300-SP0
- Python: 3.13.7
- faster-whisper: 1.2.1
- ctranslate2: 4.9.4
- jiwer: 4.0.0
- soundfile: 0.14.0
- numpy: 2.5.5

## Tabla principal

| Motor | N | Errores reales | FAR (IC 95 %) | FRR (IC 95 %) | Precisión | Recall | Exactitud | Autocorrección | Fiel | Otros | Ítems de error aceptados | Grabaciones de error aceptadas | Latencia mediana (s) | Latencia p95 (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fw-base | 139 | 75 | 4.0 % [1.4–11.1] | 25.0 % [16.0–36.8] | 81.8 % | 96.0 % | 86.3 % | 4.0 % | 53.3 % | 42.7 % | 1 | 3 | 0.391 | 0.426 |
| fw-base-prompt-objetivo | 139 | 75 | 24.0 % [15.8–34.8] | 3.1 % [0.9–10.7] | 96.6 % | 76.0 % | 85.6 % | 24.0 % | 42.7 % | 33.3 % | 6 | 18 | 0.311 | 0.335 |
| fw-base-prompt-neutro | 139 | 75 | 1.3 % [0.2–7.2] | 17.2 % [9.9–28.2] | 87.1 % | 98.7 % | 91.4 % | 1.3 % | 60.0 % | 38.7 % | 1 | 1 | 0.323 | 0.809 |
| fw-small | 139 | 75 | 6.7 % [2.9–14.7] | 4.7 % [1.6–12.9] | 95.9 % | 93.3 % | 94.2 % | 6.7 % | 65.3 % | 28.0 % | 1 | 5 | 1.012 | 2.172 |
| fw-small-prompt-objetivo | 139 | 75 | 22.7 % [14.7–33.3] | 0.0 % [0.0–5.7] | 100.0 % | 77.3 % | 87.8 % | 22.7 % | 61.3 % | 16.0 % | 7 | 17 | 1.228 | 1.284 |

## Matrices de confusión

### fw-base

| Verdad \ Decisión | error | acierto |
| --- | ---: | ---: |
| Error real | 72 | 3 |
| Correcto real | 16 | 48 |

### fw-base-prompt-objetivo

| Verdad \ Decisión | error | acierto |
| --- | ---: | ---: |
| Error real | 57 | 18 |
| Correcto real | 2 | 62 |

### fw-base-prompt-neutro

| Verdad \ Decisión | error | acierto |
| --- | ---: | ---: |
| Error real | 74 | 1 |
| Correcto real | 11 | 53 |

### fw-small

| Verdad \ Decisión | error | acierto |
| --- | ---: | ---: |
| Error real | 70 | 5 |
| Correcto real | 3 | 61 |

### fw-small-prompt-objetivo

| Verdad \ Decisión | error | acierto |
| --- | ---: | ---: |
| Error real | 58 | 17 |
| Correcto real | 0 | 64 |

## Desgloses

### Por fonema

| Motor | Fonema | N | Errores reales | FAR | FRR | Precisión | Recall | Exactitud | Autocorrección | Fiel | Otros | Latencia mediana (s) | Latencia p95 (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fw-base | R | 55 | 35 | 0.0 % | 25.0 % | 87.5 % | 100.0 % | 90.9 % | 0.0 % | 57.1 % | 42.9 % | 0.405 | 0.430 |
| fw-base | S | 39 | 20 | 0.0 % | 31.6 % | 76.9 % | 100.0 % | 84.6 % | 0.0 % | 40.0 % | 60.0 % | 0.397 | 0.456 |
| fw-base | L | 35 | 20 | 15.0 % | 20.0 % | 85.0 % | 85.0 % | 82.9 % | 15.0 % | 60.0 % | 25.0 % | 0.340 | 0.416 |
| fw-base | Neutro | 10 | 0 | — | 20.0 % | 0.0 % | — | 80.0 % | — | — | — | 0.330 | 0.414 |
| fw-base-prompt-objetivo | R | 55 | 35 | 28.6 % | 0.0 % | 100.0 % | 71.4 % | 81.8 % | 28.6 % | 48.6 % | 22.9 % | 0.310 | 0.331 |
| fw-base-prompt-objetivo | S | 39 | 20 | 15.0 % | 5.3 % | 94.4 % | 85.0 % | 89.7 % | 15.0 % | 40.0 % | 45.0 % | 0.312 | 0.327 |
| fw-base-prompt-objetivo | L | 35 | 20 | 25.0 % | 0.0 % | 100.0 % | 75.0 % | 85.7 % | 25.0 % | 35.0 % | 40.0 % | 0.311 | 0.347 |
| fw-base-prompt-objetivo | Neutro | 10 | 0 | — | 10.0 % | 0.0 % | — | 90.0 % | — | — | — | 0.305 | 0.329 |
| fw-base-prompt-neutro | R | 55 | 35 | 0.0 % | 20.0 % | 89.7 % | 100.0 % | 92.7 % | 0.0 % | 57.1 % | 42.9 % | 0.325 | 0.827 |
| fw-base-prompt-neutro | S | 39 | 20 | 0.0 % | 26.3 % | 80.0 % | 100.0 % | 87.2 % | 0.0 % | 55.0 % | 45.0 % | 0.319 | 0.772 |
| fw-base-prompt-neutro | L | 35 | 20 | 5.0 % | 0.0 % | 100.0 % | 95.0 % | 97.1 % | 5.0 % | 70.0 % | 25.0 % | 0.323 | 0.753 |
| fw-base-prompt-neutro | Neutro | 10 | 0 | — | 20.0 % | 0.0 % | — | 80.0 % | — | — | — | 0.331 | 0.903 |
| fw-small | R | 55 | 35 | 0.0 % | 5.0 % | 97.2 % | 100.0 % | 98.2 % | 0.0 % | 71.4 % | 28.6 % | 1.009 | 2.212 |
| fw-small | S | 39 | 20 | 25.0 % | 5.3 % | 93.8 % | 75.0 % | 84.6 % | 25.0 % | 40.0 % | 35.0 % | 1.034 | 1.262 |
| fw-small | L | 35 | 20 | 0.0 % | 6.7 % | 95.2 % | 100.0 % | 97.1 % | 0.0 % | 80.0 % | 20.0 % | 1.003 | 1.244 |
| fw-small | Neutro | 10 | 0 | — | 0.0 % | — | — | 100.0 % | — | — | — | 0.985 | 1.257 |
| fw-small-prompt-objetivo | R | 55 | 35 | 22.9 % | 0.0 % | 100.0 % | 77.1 % | 85.5 % | 22.9 % | 62.9 % | 14.3 % | 1.226 | 1.285 |
| fw-small-prompt-objetivo | S | 39 | 20 | 25.0 % | 0.0 % | 100.0 % | 75.0 % | 87.2 % | 25.0 % | 45.0 % | 30.0 % | 1.238 | 1.289 |
| fw-small-prompt-objetivo | L | 35 | 20 | 20.0 % | 0.0 % | 100.0 % | 80.0 % | 88.6 % | 20.0 % | 75.0 % | 5.0 % | 1.227 | 1.261 |
| fw-small-prompt-objetivo | Neutro | 10 | 0 | — | 0.0 % | — | — | 100.0 % | — | — | — | 1.208 | 1.238 |

### Por categoría de error

| Motor | Categoría | N | Errores reales | FAR | FRR | Precisión | Recall | Exactitud | Autocorrección | Fiel | Otros | Latencia mediana (s) | Latencia p95 (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fw-base | sustitucion | 35 | 35 | 0.0 % | — | 100.0 % | 100.0 % | 100.0 % | 0.0 % | 74.3 % | 25.7 % | 0.395 | 0.421 |
| fw-base | omision | 40 | 40 | 7.5 % | — | 100.0 % | 92.5 % | 92.5 % | 7.5 % | 35.0 % | 57.5 % | 0.390 | 0.431 |
| fw-base-prompt-objetivo | sustitucion | 35 | 35 | 17.1 % | — | 100.0 % | 82.9 % | 82.9 % | 17.1 % | 62.9 % | 20.0 % | 0.310 | 0.334 |
| fw-base-prompt-objetivo | omision | 40 | 40 | 30.0 % | — | 100.0 % | 70.0 % | 70.0 % | 30.0 % | 25.0 % | 45.0 % | 0.312 | 0.335 |
| fw-base-prompt-neutro | sustitucion | 35 | 35 | 0.0 % | — | 100.0 % | 100.0 % | 100.0 % | 0.0 % | 74.3 % | 25.7 % | 0.327 | 0.809 |
| fw-base-prompt-neutro | omision | 40 | 40 | 2.5 % | — | 100.0 % | 97.5 % | 97.5 % | 2.5 % | 47.5 % | 50.0 % | 0.323 | 0.805 |
| fw-small | sustitucion | 35 | 35 | 0.0 % | — | 100.0 % | 100.0 % | 100.0 % | 0.0 % | 82.9 % | 17.1 % | 1.018 | 2.178 |
| fw-small | omision | 40 | 40 | 12.5 % | — | 100.0 % | 87.5 % | 87.5 % | 12.5 % | 50.0 % | 37.5 % | 1.028 | 1.325 |
| fw-small-prompt-objetivo | sustitucion | 35 | 35 | 17.1 % | — | 100.0 % | 82.9 % | 82.9 % | 17.1 % | 71.4 % | 11.4 % | 1.217 | 1.265 |
| fw-small-prompt-objetivo | omision | 40 | 40 | 27.5 % | — | 100.0 % | 72.5 % | 72.5 % | 27.5 % | 52.5 % | 20.0 % | 1.244 | 1.284 |

### Por lexicalidad

| Motor | Lexicalidad | N | Errores reales | FAR | FRR | Precisión | Recall | Exactitud | Autocorrección | Fiel | Otros | Latencia mediana (s) | Latencia p95 (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fw-base | - | 64 | 0 | — | 25.0 % | 0.0 % | — | 75.0 % | — | — | — | 0.387 | 0.425 |
| fw-base | palabra | 45 | 45 | 0.0 % | — | 100.0 % | 100.0 % | 100.0 % | 0.0 % | 68.9 % | 31.1 % | 0.375 | 0.422 |
| fw-base | pseudopalabra | 30 | 30 | 10.0 % | — | 100.0 % | 90.0 % | 90.0 % | 10.0 % | 30.0 % | 60.0 % | 0.398 | 0.441 |
| fw-base-prompt-objetivo | - | 64 | 0 | — | 3.1 % | 0.0 % | — | 96.9 % | — | — | — | 0.310 | 0.333 |
| fw-base-prompt-objetivo | palabra | 45 | 45 | 17.8 % | — | 100.0 % | 82.2 % | 82.2 % | 17.8 % | 53.3 % | 28.9 % | 0.308 | 0.340 |
| fw-base-prompt-objetivo | pseudopalabra | 30 | 30 | 33.3 % | — | 100.0 % | 66.7 % | 66.7 % | 33.3 % | 26.7 % | 40.0 % | 0.316 | 0.332 |
| fw-base-prompt-neutro | - | 64 | 0 | — | 17.2 % | 0.0 % | — | 82.8 % | — | — | — | 0.320 | 0.798 |
| fw-base-prompt-neutro | palabra | 45 | 45 | 0.0 % | — | 100.0 % | 100.0 % | 100.0 % | 0.0 % | 68.9 % | 31.1 % | 0.327 | 0.807 |
| fw-base-prompt-neutro | pseudopalabra | 30 | 30 | 3.3 % | — | 100.0 % | 96.7 % | 96.7 % | 3.3 % | 46.7 % | 50.0 % | 0.324 | 0.837 |
| fw-small | - | 64 | 0 | — | 4.7 % | 0.0 % | — | 95.3 % | — | — | — | 1.000 | 2.041 |
| fw-small | palabra | 45 | 45 | 0.0 % | — | 100.0 % | 100.0 % | 100.0 % | 0.0 % | 86.7 % | 13.3 % | 1.018 | 2.182 |
| fw-small | pseudopalabra | 30 | 30 | 16.7 % | — | 100.0 % | 83.3 % | 83.3 % | 16.7 % | 33.3 % | 50.0 % | 1.032 | 1.286 |
| fw-small-prompt-objetivo | - | 64 | 0 | — | 0.0 % | — | — | 100.0 % | — | — | — | 1.227 | 1.284 |
| fw-small-prompt-objetivo | palabra | 45 | 45 | 17.8 % | — | 100.0 % | 82.2 % | 82.2 % | 17.8 % | 71.1 % | 11.1 % | 1.217 | 1.258 |
| fw-small-prompt-objetivo | pseudopalabra | 30 | 30 | 30.0 % | — | 100.0 % | 70.0 % | 70.0 % | 30.0 % | 46.7 % | 23.3 % | 1.247 | 1.286 |

### Por hablante

| Motor | Hablante | N | Errores reales | FAR | FRR | Precisión | Recall | Exactitud | Autocorrección | Fiel | Otros | Latencia mediana (s) | Latencia p95 (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fw-base | S01 | 28 | 15 | 6.7 % | 23.1 % | 82.4 % | 93.3 % | 85.7 % | 6.7 % | 53.3 % | 40.0 % | 0.405 | 0.444 |
| fw-base | S02 | 28 | 15 | 0.0 % | 7.7 % | 93.8 % | 100.0 % | 96.4 % | 0.0 % | 53.3 % | 46.7 % | 0.414 | 0.424 |
| fw-base | S03 | 28 | 15 | 6.7 % | 46.2 % | 70.0 % | 93.3 % | 75.0 % | 6.7 % | 60.0 % | 33.3 % | 0.414 | 0.428 |
| fw-base | S04 | 27 | 15 | 0.0 % | 16.7 % | 88.2 % | 100.0 % | 92.6 % | 0.0 % | 40.0 % | 60.0 % | 0.320 | 0.346 |
| fw-base | S07 | 28 | 15 | 6.7 % | 30.8 % | 77.8 % | 93.3 % | 82.1 % | 6.7 % | 60.0 % | 33.3 % | 0.311 | 0.326 |
| fw-base-prompt-objetivo | S01 | 28 | 15 | 20.0 % | 0.0 % | 100.0 % | 80.0 % | 89.3 % | 20.0 % | 53.3 % | 26.7 % | 0.310 | 0.326 |
| fw-base-prompt-objetivo | S02 | 28 | 15 | 20.0 % | 0.0 % | 100.0 % | 80.0 % | 89.3 % | 20.0 % | 33.3 % | 46.7 % | 0.311 | 0.333 |
| fw-base-prompt-objetivo | S03 | 28 | 15 | 20.0 % | 15.4 % | 85.7 % | 80.0 % | 82.1 % | 20.0 % | 46.7 % | 33.3 % | 0.310 | 0.348 |
| fw-base-prompt-objetivo | S04 | 27 | 15 | 33.3 % | 0.0 % | 100.0 % | 66.7 % | 81.5 % | 33.3 % | 26.7 % | 40.0 % | 0.306 | 0.330 |
| fw-base-prompt-objetivo | S07 | 28 | 15 | 26.7 % | 0.0 % | 100.0 % | 73.3 % | 85.7 % | 26.7 % | 53.3 % | 20.0 % | 0.314 | 0.332 |
| fw-base-prompt-neutro | S01 | 28 | 15 | 0.0 % | 15.4 % | 88.2 % | 100.0 % | 92.9 % | 0.0 % | 60.0 % | 40.0 % | 0.316 | 0.332 |
| fw-base-prompt-neutro | S02 | 28 | 15 | 0.0 % | 7.7 % | 93.8 % | 100.0 % | 96.4 % | 0.0 % | 60.0 % | 40.0 % | 0.325 | 0.336 |
| fw-base-prompt-neutro | S03 | 28 | 15 | 0.0 % | 23.1 % | 83.3 % | 100.0 % | 89.3 % | 0.0 % | 60.0 % | 40.0 % | 0.312 | 0.326 |
| fw-base-prompt-neutro | S04 | 27 | 15 | 0.0 % | 25.0 % | 83.3 % | 100.0 % | 88.9 % | 0.0 % | 46.7 % | 53.3 % | 0.319 | 0.339 |
| fw-base-prompt-neutro | S07 | 28 | 15 | 6.7 % | 15.4 % | 87.5 % | 93.3 % | 89.3 % | 6.7 % | 73.3 % | 20.0 % | 0.785 | 0.928 |
| fw-small | S01 | 28 | 15 | 6.7 % | 0.0 % | 100.0 % | 93.3 % | 96.4 % | 6.7 % | 73.3 % | 20.0 % | 1.074 | 2.316 |
| fw-small | S02 | 28 | 15 | 6.7 % | 15.4 % | 87.5 % | 93.3 % | 89.3 % | 6.7 % | 66.7 % | 26.7 % | 1.010 | 1.115 |
| fw-small | S03 | 28 | 15 | 6.7 % | 0.0 % | 100.0 % | 93.3 % | 96.4 % | 6.7 % | 66.7 % | 26.7 % | 0.995 | 1.074 |
| fw-small | S04 | 27 | 15 | 6.7 % | 0.0 % | 100.0 % | 93.3 % | 96.3 % | 6.7 % | 53.3 % | 40.0 % | 0.982 | 1.072 |
| fw-small | S07 | 28 | 15 | 6.7 % | 7.7 % | 93.3 % | 93.3 % | 92.9 % | 6.7 % | 66.7 % | 26.7 % | 1.152 | 1.286 |
| fw-small-prompt-objetivo | S01 | 28 | 15 | 20.0 % | 0.0 % | 100.0 % | 80.0 % | 89.3 % | 20.0 % | 66.7 % | 13.3 % | 1.246 | 1.259 |
| fw-small-prompt-objetivo | S02 | 28 | 15 | 20.0 % | 0.0 % | 100.0 % | 80.0 % | 89.3 % | 20.0 % | 80.0 % | 0.0 % | 1.220 | 1.279 |
| fw-small-prompt-objetivo | S03 | 28 | 15 | 26.7 % | 0.0 % | 100.0 % | 73.3 % | 85.7 % | 26.7 % | 46.7 % | 26.7 % | 1.215 | 1.263 |
| fw-small-prompt-objetivo | S04 | 27 | 15 | 26.7 % | 0.0 % | 100.0 % | 73.3 % | 85.2 % | 26.7 % | 53.3 % | 20.0 % | 1.230 | 1.306 |
| fw-small-prompt-objetivo | S07 | 28 | 15 | 20.0 % | 0.0 % | 100.0 % | 80.0 % | 89.3 % | 20.0 % | 60.0 % | 20.0 % | 1.221 | 1.280 |

## Ejemplos reveladores

### fw-base

| Hablante | Palabra objetivo | Producción real | Categoría | Transcripción | Normalizado | Decisión | CER | Comportamiento |
| --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| S01 | caracol | caraco | omision | caracol | caracol | acierto | 0.000 | autocorregido |
| S03 | caracol | caraco | omision | caracol | caracol | acierto | 0.000 | autocorregido |
| S07 | caracol | caraco | omision | Caracol | caracol | acierto | 0.000 | autocorregido |
| S01 | lobo | robo | sustitucion | Robo | robo | error | 0.250 | fiel a producción |
| S01 | luna | runa | sustitucion | Runa | runa | error | 0.250 | fiel a producción |
| S01 | luna | una | omision | Una | una | error | 0.250 | fiel a producción |
| S01 | mesa | mea | omision | Mea | mea | error | 0.250 | fiel a producción |
| S01 | perro | pero | sustitucion | pero | pero | error | 0.200 | fiel a producción |
| S01 | rata | data | sustitucion | ¡Data! | data | error | 0.250 | fiel a producción |
| S01 | rata | lata | sustitucion | Lata | lata | error | 0.250 | fiel a producción |

### fw-base-prompt-objetivo

| Hablante | Palabra objetivo | Producción real | Categoría | Transcripción | Normalizado | Decisión | CER | Comportamiento |
| --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| S01 | caracol | caraco | omision | caracol | caracol | acierto | 0.000 | autocorregido |
| S01 | ferrocarril | fecocaril | omision | ferrocarril | ferrocarril | acierto | 0.000 | autocorregido |
| S01 | rata | data | sustitucion | rata | rata | acierto | 0.000 | autocorregido |
| S02 | caracol | caraco | omision | caracol | caracol | acierto | 0.000 | autocorregido |
| S02 | rata | data | sustitucion | rata | rata | acierto | 0.000 | autocorregido |
| S02 | rata | lata | sustitucion | rata | rata | acierto | 0.000 | autocorregido |
| S03 | caracol | caraco | omision | caracol | caracol | acierto | 0.000 | autocorregido |
| S03 | estrella | etrella | omision | estrella | estrella | acierto | 0.000 | autocorregido |
| S03 | rata | data | sustitucion | rata | rata | acierto | 0.000 | autocorregido |
| S04 | caracol | caraco | omision | caracol | caracol | acierto | 0.000 | autocorregido |

### fw-base-prompt-neutro

| Hablante | Palabra objetivo | Producción real | Categoría | Transcripción | Normalizado | Decisión | CER | Comportamiento |
| --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| S07 | caracol | caraco | omision | Caracol | caracol | acierto | 0.000 | autocorregido |
| S01 | caracol | caraco | omision | Caraco. | caraco | error | 0.143 | fiel a producción |
| S01 | lobo | robo | sustitucion | Robo. | robo | error | 0.250 | fiel a producción |
| S01 | luna | runa | sustitucion | Runa. | runa | error | 0.250 | fiel a producción |
| S01 | luna | una | omision | Una. | una | error | 0.250 | fiel a producción |
| S01 | mesa | mea | omision | Mea. | mea | error | 0.250 | fiel a producción |
| S01 | perro | pero | sustitucion | Pero... | pero | error | 0.200 | fiel a producción |
| S01 | rata | data | sustitucion | Data | data | error | 0.250 | fiel a producción |
| S01 | rata | lata | sustitucion | Lata | lata | error | 0.250 | fiel a producción |
| S01 | sol | ol | omision | Ol. | ol | error | 0.333 | fiel a producción |

### fw-small

| Hablante | Palabra objetivo | Producción real | Categoría | Transcripción | Normalizado | Decisión | CER | Comportamiento |
| --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| S01 | estrella | etrella | omision | Estrella | estrella | acierto | 0.000 | autocorregido |
| S02 | estrella | etrella | omision | Estrella | estrella | acierto | 0.000 | autocorregido |
| S03 | estrella | etrella | omision | Estrella | estrella | acierto | 0.000 | autocorregido |
| S04 | estrella | etrella | omision | Estrella | estrella | acierto | 0.000 | autocorregido |
| S07 | estrella | etrella | omision | Estrella | estrella | acierto | 0.000 | autocorregido |
| S01 | carro | calo | sustitucion | Calo | calo | error | 0.400 | fiel a producción |
| S01 | lobo | robo | sustitucion | Robo | robo | error | 0.250 | fiel a producción |
| S01 | luna | runa | sustitucion | runa | runa | error | 0.250 | fiel a producción |
| S01 | luna | una | omision | Una | una | error | 0.250 | fiel a producción |
| S01 | mesa | mea | omision | ¡Mea! | mea | error | 0.250 | fiel a producción |

### fw-small-prompt-objetivo

| Hablante | Palabra objetivo | Producción real | Categoría | Transcripción | Normalizado | Decisión | CER | Comportamiento |
| --- | --- | --- | --- | --- | --- | --- | ---: | --- |
| S01 | estrella | etrella | omision | estrella | estrella | acierto | 0.000 | autocorregido |
| S01 | ferrocarril | fecocaril | omision | ferrocarril | ferrocarril | acierto | 0.000 | autocorregido |
| S01 | rata | lata | sustitucion | rata | rata | acierto | 0.000 | autocorregido |
| S02 | estrella | etrella | omision | estrella | estrella | acierto | 0.000 | autocorregido |
| S02 | ferrocarril | fecocaril | omision | ferrocarril | ferrocarril | acierto | 0.000 | autocorregido |
| S02 | rata | lata | sustitucion | rata | rata | acierto | 0.000 | autocorregido |
| S03 | estrella | etrella | omision | estrella | estrella | acierto | 0.000 | autocorregido |
| S03 | luna | una | omision | luna | luna | acierto | 0.000 | autocorregido |
| S03 | rata | data | sustitucion | rata | rata | acierto | 0.000 | autocorregido |
| S03 | rata | lata | sustitucion | rata | rata | acierto | 0.000 | autocorregido |
