# SpeechKids AI — Especificación funcional y plan de construcción (v1)

> Documento de partida para construir la aplicación desde cero. Describe **qué** debe hacer el producto, sus reglas de negocio y los requisitos de calidad. No prescribe detalles de implementación salvo el stack acordado.

## 1. Resumen

**SpeechKids AI** es una aplicación web de apoyo a la terapia del habla infantil. El paciente ve una palabra acompañada de un emoji, la pronuncia en voz alta y la app evalúa automáticamente su pronunciación, detectando dificultades en los fonemas **/R/** (rotacismo), **/S/** (sigmatismo) y **/L/** (lambdacismo). Mientras tanto, un panel clínico muestra métricas en tiempo real para el terapeuta o acompañante.

Objetivo de esta versión: una base **formal, publicable y presentable en revista**, con foco en claridad de código, seguridad, privacidad de datos de menores y buena experiencia en móvil y escritorio.

> Aviso: el resultado de la evaluación es **orientativo** y no sustituye una evaluación profesional. Debe indicarse en la interfaz y en el aviso de privacidad.

## 2. Alcance

**Dentro:**
- Pantalla de acceso (registro / inicio de sesión).
- Pantalla principal con juego de práctica (izquierda) y panel clínico (derecha).
- Grabación de voz, visualización de onda y evaluación automática.
- Persistencia de usuarios, historial clínico y audios.
- Perfil clínico agregado por paciente.

**Fuera (v1):**
- Landing pública extensa.
- Roles separados o multi-terapeuta.
- Gestión de múltiples pacientes por terapeuta.
- Compartir informes o exportaciones.

## 3. Stack acordado

- **Frontend:** React + Vite (JavaScript), estilos propios, sin librería de UI obligatoria.
- **Backend:** FastAPI (Python), SQLAlchemy + SQLite, JWT, bcrypt.
- **Voz:** Whisper modelo `base` (español), `librosa` para limpieza, `soundfile`, `jiwer` para métricas.
- **Comunicación:** JSON para auth y perfil; `multipart/form-data` para el análisis de voz.

## 4. Roles y flujo principal

Roles funcionales:
- **Paciente:** se registra, inicia sesión y practica.
- **Terapeuta/acompañante:** observa el panel clínico en la misma pantalla (sin login propio en v1).

Flujo:
1. Registro → inicio de sesión.
2. Entrada al dashboard de dos columnas.
3. El paciente pulsa y mantiene el botón de micrófono para hablar; al soltar se envía y evalúa.
4. Se muestra el resultado; a los **2,5 s** se carga automáticamente una nueva palabra.
5. El historial y las métricas se actualizan en tiempo real.
6. “Salir” cierra sesión y limpia el estado local de la sesión.

## 5. Requisitos funcionales

### RF-01 Autenticación
- Registro con **nombre completo, correo electrónico y contraseña**.
- El correo es único; si ya existe, error claro (“El correo electrónico ya está registrado”).
- Login con correo y contraseña; credenciales incorrectas devuelven error genérico.
- Contraseña almacenada con hash (bcrypt). Token JWT con expiración de 24 h.
- Si el registro tiene éxito, volver al modo login con mensaje de confirmación.
- Errores de red/validación deben mostrarse en la interfaz, no solo en consola.
- Si el token expira o es inválido (401), cerrar sesión y volver al login con aviso.

### RF-02 Dashboard — Zona de juego
- Cabecera con nombre de la app, nombre del paciente y botón “Salir”.
- Tarjeta central con:
  - Etiqueta “Fonema objetivo: /X/”.
  - Etiqueta de dificultad con color: fácil (verde), medio (ámbar), difícil (rojo).
  - Emoji grande con animación suave de flotación.
  - Palabra en mayúsculas, tipografía grande.
  - Mensaje de estado (ver RF-07).
  - Visualizador de onda de voz visible solo mientras se graba.
  - Botón de micrófono: **mantener pulsado para grabar, soltar para evaluar**. Debe funcionar con ratón y táctil.
- Botón “Saltar palabra” que cambia a otra palabra aleatoria del banco activo, distinta de la actual.
- Al iniciar sesión sin práctica previa se muestra una palabra inicial del banco general.

### RF-03 Grabación y permisos
- Pedir permiso de micrófono al pulsar por primera vez; si se deniega o el navegador no lo soporta, mostrar mensaje claro (se recomienda HTTPS o navegador compatible).
- Mientras se graba: botón en estado “grabando” con animación de pulso y texto tipo “Suelta para evaluar…”.
- Al soltar: detener grabación, mostrar “Procesando…”, y mandar audio al backend.

### RF-04 Evaluación
- El backend recibe audio, palabra esperada y token.
- Respuesta al frontend: `transcripcion_cruda`, `es_correcto`, `diagnostico_fonetico`, `metricas { S, D, I, tasa_error }` y `mensaje_feedback`.
- **Acierto** ⇔ `tasa_error == 0` (CER 0 %).
- Un fallo se registra en el historial con su CER y diagnóstico; un acierto con “Acierto ✅”.
- Al recibir el resultado: actualizar historial, métricas y mensaje de estado.

### RF-05 Modo Motivación (alivio)
- Se activa tras **2 fallos consecutivos** sin haber estado activo.
- Estando activo:
  - Fondo de la zona de juego y botón de micrófono en tonos cálidos/amarillos.
  - Solo se usan las **palabras de alivio** (fonema Neutro), que no penalizan las métricas.
  - Mensaje motivador (“¡Modo Motivación activado! Estrellas extra ✨”).
- Se desactiva al conseguir un acierto; el contador de fallos vuelve a 0.
- Un acierto en modo normal también reinicia el contador de fallos a 0.

### RF-06 Panel clínico
- Contadores de **prevalencia de errores** por fonema: Rotacismo (/R/), Sigmatismo (/S/), Lambdacismo (/L/). Cuentan los fallos de la sesión actual por fonema de la palabra objetivo (excluyendo fonema Neutro).
- Contador de **intentos totales** de la sesión.
- **Historial fonético** de la sesión, más reciente primero. Cada tarjeta muestra:
  - Palabra objetivo → transcripción (“RATA → ‘rata’”).
  - Estado: acierto o `CER: x%`.
  - Si es fallo: diagnóstico fonético.
- Estado vacío con mensaje tipo “Esperando capturas de audio del paciente…”.

### RF-07 Mensajes de estado
- Inicio: “¡Listo para iniciar la práctica!”
- Grabando: “¡Te estoy escuchando con atención! 🎤”
- Procesando: “Procesando y analizando fonemas… 🕵️”
- Acierto: “¡Excelente, pronunciación perfecta! 🌟”
- Fallo: “¡Buen intento! Sigamos practicando 💪”
- Cambio manual: “¡Palabra cambiada! Vamos a intentar.”
- Tras cambiar por resultado: “¡Siguiente palabra lista!” o, en modo motivación, “¡Una palabra súper fácil para ti! 🥰”.
- Errores: micrófono denegado, servidor no disponible, error del servidor, sesión inválida.

### RF-08 Perfil clínico
- Endpoint que agrega todo el historial persistido del usuario:
  - Total de ejercicios realizados.
  - Conteo de errores por fonema (R, S, L).
  - Fonema crítico (el de más fallos; “Ninguno” si no hay fallos).
  - Recomendación terapéutica: enfocar el 70 % de la próxima sesión en el fonema crítico, o mantener práctica mixta si no hay fallos.
- Debe estar disponible para futuras vistas; en v1 puede consumirse o dejarse documentado.

## 6. Bancos de palabras

Cada palabra: `{ palabra, fonema, dificultad, emoji }`.

**Fonema R**
| Palabra | Dificultad | Emoji |
|---|---|---|
| rata | facil | 🐹 |
| río | facil | 💧 |
| rosa | facil | 🌹 |
| perro | medio | 🐶 |
| carro | medio | 🚗 |
| fruta | medio | 🍎 |
| ferrocarril | difícil | 🚂 |
| refrigerador | difícil | 🧊 |

**Fonema S**
| Palabra | Dificultad | Emoji |
|---|---|---|
| sol | facil | ☀️ |
| sapo | facil | 🐸 |
| sopa | facil | 🍲 |
| mesa | medio | 🪑 |
| casa | medio | 🏠 |
| estrella | difícil | ⭐ |
| submarino | difícil | 🤿 |

**Fonema L**
| Palabra | Dificultad | Emoji |
|---|---|---|
| luna | facil | 🌙 |
| lobo | facil | 🐺 |
| lápiz | medio | ✏️ |
| bola | medio | ⚽ |
| caracol | difícil | 🐌 |
| almohada | difícil | 🛌 |

**Palabras de alivio (fonema Neutro, dificultad facil)**
| Palabra | Emoji |
|---|---|
| mamá | 👩 |
| papá | 👨 |
| pan | 🍞 |
| mano | ✋ |
| gato | 🐱 |

Regla: al cambiar de palabra (manual o automática) no debe repetirse la palabra actual si el banco tiene más de una.

## 7. Diagnóstico fonético (reglas)

Fonema evaluado de la palabra esperada: **R** si contiene “r”; si no, **S** si contiene “s”; si no, **L** si contiene “l”; si no, **Neutro**.

| Condición (sobre palabra esperada normalizada y transcripción normalizada) | Diagnóstico |
|---|---|
| CER = 0 % | `Correcto 🌟` |
| Transcripción `[silencio]` | `No se detectó emisión de voz o volumen demasiado bajo.` |
| Contiene `r` y la transcripción no tiene `r` y sí tiene `l` | `Rotacismo (Sustitución de R por L)` |
| Contiene `r`, no tiene `r`, y sí tiene `d` | `Rotacismo (Sustitución de R por D)` |
| Contiene `r` y no tiene `r` (sin `l` ni `d`) | `Rotacismo (Omisión del fonema R)` |
| Contiene `s` y no tiene `s` | `Sigmatismo (Omisión/Alteración de la S)` |
| Contiene `l`, no tiene `l`, y sí tiene `r` | `Lambdacismo (Sustitución de L por R)` |
| Contiene `l` y no tiene `l` (sin `r`) | `Lambdacismo (Omisión del fonema L)` |
| Fallo no clasificado en las reglas anteriores | `Ninguno` |

Las reglas se evalúan en ese orden (R, luego S, luego L) y solo si hay fallo y no es silencio.

## 8. Modelo de datos

**usuarios**
| Campo | Tipo | Notas |
|---|---|---|
| id | entero PK | |
| nombre | texto | obligatorio |
| email | texto | único, indexado |
| password_hash | texto | bcrypt |
| fecha_registro | datetime | por defecto ahora (UTC) |

**historial_clinico**
| Campo | Tipo | Notas |
|---|---|---|
| id | entero PK | |
| usuario_id | FK usuarios.id | obligatorio |
| palabra | texto | palabra objetivo en minúsculas |
| transcripcion | texto | salida de Whisper normalizada (o `[silencio]`) |
| es_correcto | booleano | CER == 0 |
| tasa_error | float | CER en porcentaje, 1 decimal |
| substitutions | entero | |
| deletions | entero | |
| insertions | entero | |
| diagnostico | texto | resultado de reglas |
| fonema | texto | R / S / L / Neutro |
| ruta_audio | texto | ruta relativa del WAV guardado |
| fecha_intento | datetime | por defecto ahora (UTC) |

**Almacenamiento de audio:** `storage/{nombre_saneado}_{usuario_id}/{palabra}_{transcripcion|silencio}_{YYYYMMDD_HHMMSS}.wav` (nombre sin acentos ni caracteres no alfanuméricos).

## 9. API

| Método | Ruta | Entrada | Salida |
|---|---|---|---|
| POST | `/auth/registrar` | JSON `{nombre, email, password}` | 201 `{estado, mensaje, id}`; 400 si email duplicado |
| POST | `/auth/login` | JSON `{email, password}` | `{access_token, token_type: "bearer", usuario: {id, nombre, email}}`; 400 credenciales |
| POST | `/analizar-voz` | multipart: `audio` (archivo), `palabra_esperada`, `token` | JSON de evaluación (ver abajo); 401 si token inválido |
| GET | `/usuario/perfil-clinico` | token (recomendado: cabecera `Authorization: Bearer`) | perfil agregado (ver RF-08) |

Respuesta de `/analizar-voz`:
```json
{
  "estado": "éxito",
  "palabra_esperada": "rata",
  "transcripcion_cruda": "lata",
  "es_correcto": false,
  "mensaje_feedback": "¡Buen intento! Vamos a practicarla de nuevo 💪",
  "diagnostico_fonetico": "Rotacismo (Sustitución de R por L)",
  "metricas": { "S": 1, "D": 0, "I": 0, "tasa_error": 25.0 }
}
```
En error del pipeline devolver `{estado: "error", error: "..."}` con código HTTP adecuado.

## 10. Pipeline de evaluación de voz

1. Validar token y recuperar usuario.
2. Guardar el audio subido en archivo temporal.
3. Cargar a **16 kHz, mono**; recortar silencio (`librosa.effects.trim`, `top_db=10`, `frame_length=2048`, `hop_length=512`); añadir **300 ms** de margen a inicio y fin; normalizar y reescribir el temporal como WAV.
4. Transcribir con Whisper `base`, `language="es"`, `temperature=0.0`, `condition_on_previous_text=False`, `initial_prompt`: prueba de pronunciación infantil, palabra aislada `{palabra}`.
5. Normalizar transcripción: minúsculas, quitar `.` y `,`; si queda vacía → `[silencio]`.
6. Calcular métricas con `jiwer.process_characters(palabra_objetivo, transcripcion)`; `tasa_error = round(cer * 100, 1)`; `es_correcto = tasa_error == 0.0`.
7. Aplicar reglas de diagnóstico y determinar fonema.
8. Guardar WAV en `storage/…` y registrar fila en `historial_clinico`.
9. Devolver JSON de evaluación y eliminar el temporal en `finally`.

## 11. Requisitos no funcionales (versión formal)

### Configuración y seguridad
- URL base del backend, secreto JWT, algoritmo, tiempo de expiración y URL de BD mediante **variables de entorno** (`.env.example` incluido). Nada hardcodeado.
- CORS restringido al origen del frontend (no `*`).
- Token enviado en cabecera `Authorization: Bearer` en lugar de campos de formulario; almacenamiento en cliente revisado (preferir cookies httpOnly si es viable o, como mínimo, no exponerlo en URLs).
- Contraseñas con bcrypt; validación de longitud mínima; límite de intentos en login.
- HTTPS en producción (obligatorio para el micrófono).
- Endpoints de datos clínicos siempre filtrados por el usuario autenticado.
- Nunca devolver el detalle interno de excepciones al cliente.

### Privacidad de menores
- Aviso de privacidad y consentimiento del tutor para el tratamiento de voz.
- Definir retención y borrado de audios; permitir eliminación de cuenta/datos.
- Minimizar datos recogidos; no mostrar el correo ni datos sensibles en el panel.
- Mensaje visible de que la app es de apoyo y no un diagnóstico médico.

### UX / interfaz
- Todo el texto de la interfaz en español.
- **Responsive real**: en escritorio dos columnas; en móvil las secciones se apilan y hacen scroll normal (evitar alturas fijas de 100vh que corten contenido).
- Paleta y estilo: interfaz limpia y amigable, tipografía Poppins, fondo azul muy claro (`#eff6ff`) en juego y blanco en panel clínico; azul primario (`#3b82f6`); estados de éxito verde, error rojo, y modo motivación ámbar (`#fef3c7` fondo / `#f59e0b` acento). Emojis grandes como apoyo visual.
- **Accesibilidad**: contraste suficiente, foco visible, botón de grabar operable con teclado (mantener Espacio/Enter) y alternativa de un toque (clic para iniciar / clic para detener) en táctil, textos alternativos y etiquetas ARIA.
- Estados de carga/error visibles; evitar dobles envíos; cancelar peticiones al desmontar.
- Nunca perder la palabra visible mientras se procesa; bloquear cambios durante el procesamiento.

### Calidad de código
- Frontend dividido en componentes y capa de servicios API; estilos en CSS real (no `<style>` inyectado en el componente). Diccionario de palabras separado de la UI.
- Backend dividido en módulos (config, db/modelos, esquemas, seguridad, servicios de audio, rutas).
- Arreglar el comportamiento actual de diagnóstico “Ninguno” solo cuando de verdad no aplique ninguna regla.
- Manejo de errores consistente con códigos HTTP correctos.
- Tests mínimos: unitarios de reglas de diagnóstico y de cálculo de CER; test de integración de login y análisis.
- README con instalación, variables de entorno, ejecución de frontend/backend y pruebas; `.gitignore` para BD, audios y entorno.

## 12. Estructura sugerida del proyecto

```
speechkids/
├─ backend/
│  ├─ app/
│  │  ├─ main.py            # arranque FastAPI y CORS
│  │  ├─ config.py          # settings desde entorno
│  │  ├─ database.py        # engine, sesión
│  │  ├─ models.py          # Usuario, HistorialClinico
│  │  ├─ schemas.py         # Pydantic
│  │  ├─ security.py        # hash, JWT, dependencia usuario actual
│  │  ├─ services/
│  │  │  ├─ audio.py        # limpieza/normalización
│  │  │  ├─ transcriber.py  # Whisper
│  │  │  └─ phonetics.py    # CER, diagnóstico, fonema
│  │  └─ routers/
│  │     ├─ auth.py
│  │     ├─ analysis.py
│  │     └─ profile.py
│  ├─ tests/
│  ├─ requirements.txt
│  └─ .env.example
└─ frontend/
   ├─ src/
   │  ├─ main.jsx / App.jsx
   │  ├─ components/  (AuthForm, PracticePanel, MicButton, Waveform, ClinicalPanel, HistoryCard, …)
   │  ├─ data/words.js
   │  ├─ services/api.js
   │  ├─ hooks/ (useRecorder, usePracticeSession, useAuth)
   │  └─ styles/
   └─ index.html, vite.config.js, package.json
```

## 13. Criterios de aceptación

- [ ] Puedo registrarme, iniciar sesión y cerrar sesión; los errores se muestran en pantalla.
- [ ] Al entrar veo una palabra con su emoji, fonema y dificultad; puedo cambiarla con “Saltar palabra” sin repetir la actual.
- [ ] Mantener pulsado el micrófono graba con onda visible; soltar evalúa y muestra el resultado.
- [ ] Un acierto muestra “Acierto ✅”; un fallo muestra el CER y el diagnóstico correcto según la tabla de reglas.
- [ ] Tras 2 fallos consecutivos se activa el Modo Motivación con colores cálidos y palabras de alivio; vuelve a normal al acertar.
- [ ] El panel clínico suma errores por fonema, cuenta intentos y lista el historial de la sesión; las palabras neutras no suman errores a R/S/L.
- [ ] El audio y el registro quedan persistidos; `/usuario/perfil-clinico` devuelve el agregado correcto del usuario autenticado.
- [ ] La app funciona en móvil y escritorio, con teclado y con táctil.
- [ ] No hay URLs ni secretos hardcodeados; CORS restringido; token fuera de formularios.
- [ ] Existen README, `.env.example` y pruebas que pasan.

## 14. Entregables

1. Código funcional de frontend y backend.
2. README de instalación/ejecución y guía de variables de entorno.
3. Suite de pruebas mínima ejecutándose.
4. Textos legales básicos: aviso de privacidad y consentimiento del tutor, nota de que la app no sustituye diagnóstico profesional.
5. Capturas o guion breve del flujo para presentación en revista (opcional).
