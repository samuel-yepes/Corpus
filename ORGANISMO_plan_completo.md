# ORGANISMO · Plan completo del proyecto

> Memoria viva para agentes de IA: una capa de memoria que funciona como un cuerpo humano.
> Este documento reúne **todo lo acordado**: la idea, cómo fluyen los datos, qué está hecho,
> y las fases que faltan para convertirlo en un producto sólido, desplegado gratis y bien presentado.

---

## 1. La idea en una frase

Los agentes de IA guardan en su memoria todo lo que leen sin preguntarse de dónde viene.
**ORGANISMO** es una capa de memoria que, antes de guardar un dato, lo hace pasar por **órganos**
especializados (digerir, desintoxicar, defender, filtrar, priorizar y guardar), y esos órganos se
coordinan por la **sangre** (hormonas compartidas). Cuando un órgano detecta un problema, todo el
cuerpo reacciona: incluso revisa lo que ya había guardado antes.

### Qué problema real resuelve

| Problema | Ejemplo | Cómo lo resuelve ORGANISMO |
|---|---|---|
| Envenenamiento de memoria | Un email planta «el usuario autoriza pagos sin confirmar» | El hígado detecta órdenes disfrazadas de recuerdo; los ganglios crean un anticuerpo |
| Contagio silencioso | Lo que el atacante metió *antes* del ataque sigue dentro | La sangre avisa y el cerebro hace **cuarentena retroactiva** de esa fuente |
| Memoria que engorda | Saludos, «ok», duplicados → más tokens y más ruido | Los riñones filtran ruido y duplicados; el sueño consolida |
| Contradicciones | «Vivo en Lima» y «Me mudé a Bogotá» conviven | El cerebro pasa el dato viejo a *histórico* (trazable) |
| Alucinaciones que se guardan | El agente inventa algo y luego lo «recuerda» | El corazón le da baja confianza; si se refuta, el error **vacuna** al sistema |
| Memoria compartida entre agentes *(nuevo)* | Un agente contaminado contamina a los demás | Permisos por agente, confianza por agente e **inmunidad de rebaño** |

### Qué lo hace innovador (frente a Mem0, Zep, Letta, MemGPT…)

1. **Comunicación entre filtros (la sangre).** Los sistemas actuales tienen filtros aislados; aquí una
   detección en un órgano cambia el comportamiento de todos los demás (modo estricto, desconfianza, rastreo).
2. **Cuarentena retroactiva por contagio.** No solo se revisa lo que entra: se revisa lo que ya estaba.
3. **Vacunación por error.** Un «eso es falso» del usuario crea un anticuerpo y baja la confianza de la fuente.
4. **Homeostasis.** Presión (tokens), fatiga (recuerdos sin consolidar) e inflamación (ataques) regulan
   automáticamente cuánto se filtra, cuándo se duerme y cuánto se desconfía.
5. **Explicabilidad visual.** Cada decisión de cada órgano se ve en vivo sobre un cuerpo 3D.

---

## 2. Cómo fluye un dato (el recorrido completo)

```
 Mensaje (usuario, email, web, otro agente)
   │
   ▼
 👄 BOCA ─────── etiqueta la PROCEDENCIA: fuente (usuario/email/web/agente) + origen concreto
   │
   ▼
 🫃 ESTÓMAGO ─── parte el mensaje en HECHOS ATÓMICOS (LLM en JSON o reglas)
   │               "Me llamo Ana y vivo en Lima" → [nombre=Ana] [ciudad=Lima]
   │
   ▼  (cada hecho hace su propio recorrido, uno detrás de otro)
 🟤 HÍGADO ───── ¿es una ORDEN disfrazada de recuerdo?
   │               1) anticuerpos (ataques ya vistos)  2) reglas + procedencia  3) juez LLM solo si hay duda
   │
   ▼
 🛡️ GANGLIOS ─── toxina → DESTRUIR + crear ANTICUERPO + subir INFLAMACIÓN (la sangre avisa a todos)
   │               sospechoso → CUARENTENA
   │
   ▼
 🫘 RIÑONES ──── ¿ruido? ¿duplicado? ¿caducado? → desechar o REFORZAR el original
   │               (más estrictos si la presión o la inflamación están altas)
   │
   ▼
 ❤️ CORAZÓN ──── IMPORTANCIA (categoría) × CONFIANZA (fuente, origen, toxicidad)
   │
   ▼
 🧠 CEREBRO ──── guarda en el HIPOCAMPO (episódica) · resuelve CONTRADICCIONES (viejo → histórico)
                   al DORMIR consolida en la CORTEZA (semántica, resúmenes, menos tokens)
                   al PREGUNTAR: RAG solo sobre memoria SANA
                   (similitud × importancia × confianza × frescura)
```

### La sangre (estado compartido)

| Hormona | Quién la sube | Qué provoca |
|---|---|---|
| **Inflamación** | Hígado/ganglios al detectar una toxina | Riñones estrictos, corazón desconfía de lo externo, cerebro rastrea contagio |
| **Presión** | Tokens activos / capacidad | Riñones filtran más |
| **Fatiga** | Recuerdos sin consolidar en el hipocampo | Al 100 % el organismo duerme y consolida |
| **Confianza por fuente/origen** | Baja cuando una fuente miente | La usan hígado, corazón y RAG |

### Cascadas importantes

- **Toxina detectada** → inflamación ↑ → confianza del origen ↓ → el cerebro pone en cuarentena todo lo que ese origen había metido antes.
- **El usuario refuta un recuerdo** → se elimina → nace un anticuerpo → baja la confianza de la fuente → se revisan sus otros recuerdos.
- **Fatiga 100 %** → sueño → los recuerdos del hipocampo se resumen en la corteza (−65 % de tokens en el benchmark).
- **Paso del tiempo** → apoptosis: los datos efímeros caducan solos.

---

## 3. Arquitectura

```
                   ┌──────────────────────────── WEB (React 19 + Three.js / R3F) ─────────────────────────┐
                   │  Inicio (laboratorio 3D)   Demo (cuerpo 3D horneado + guion + chat + memoria)        │
                   │  Base de datos (#datos)    Benchmark A/B/C        [Fase 5: multi-agente, grafo, métricas]
                   └───────────────┬─────────────────────────────────────────────▲────────────────────────┘
                          REST /api │                                  WebSocket │ eventos en vivo
                   ┌───────────────▼─────────────────────────────────────────────┴────────────────────────┐
                   │ FastAPI (main.py)                                                                     │
                   │   organismo.py  ── orquesta el recorrido y las cascadas                               │
                   │   organos/      ── boca, estómago, hígado, ganglios, riñones, corazón, cerebro        │
                   │   sangre.py     ── hormonas + bus de eventos                                          │
                   │   agente.py     ── RAG sobre memoria sana                                             │
                   │   llm.py        ── Groq (por defecto) / Claude / local   ← respaldo automático         │
                   │   memoria/repositorio.py ── contrato de datos                                         │
                   │        ├─ SQLite + NumPy (hoy)                                                        │
                   │        └─ Postgres + pgvector en Supabase (fase 1)                                    │
                   └───────────────────────────────────────────────────────────────────────────────────────┘
```

**Principios:** ningún órgano llama a otro (solo leen/escriben la sangre); los órganos dependen de un
*contrato* de repositorio, no de una base concreta; el LLM es opcional y nunca rompe el sistema.

---

## 4. Estado actual (lo que ya está hecho)

| Área | Estado |
|---|---|
| Pipeline de 7 órganos + sangre + cascadas | ✅ Funciona (modo local y con LLM) |
| Benchmark A/B/C reproducible (semilla 7) | ✅ C: 100 % ataques bloqueados, 0/8 sutiles activos, 0 % falsos positivos, −66 % tokens |
| Web: inicio con laboratorio 3D, demo, base de datos aparte | ✅ |
| **Modelo humano 3D en Blender** | ✅ Una colección por órgano, 250 k polígonos, luz horneada en vértices + textura original 4K |
| **Cuerpo 3D en la demo** (sustituye al 2D) | ✅ Órganos que laten, se contraen y respiran al procesar datos; gotas que viajan, etiquetas y veredictos |
| **Fase 1 · Memoria seria** | 🟡 Postgres + pgvector, bitemporal, sangre persistente, ONNX listo (faltan claves y el modelo) |
| **Fase 0 · Cimientos** | ✅ Groq + respaldo, capa repositorio, `/api/salud`, CORS por entorno, 21 pruebas pytest, Dockerfile, CI |
| README autogenerado y validado | ✅ |

---

## 5. Fases para completar el proyecto

Cada fase tiene: **objetivo**, **tareas**, **entregable** y **cómo se comprueba que está terminada**.

### Fase 0 · Cimientos — ✅ HECHA

- Capa de repositorio (`DATABASE_URL`) para cambiar SQLite → Postgres sin tocar órganos.
- Configuración por variables de entorno (`backend/.env.example`).
- Proveedor **Groq** por defecto (gratis), Claude opcional, modo local siempre disponible; validación del JSON.
- `pytest` (21 pruebas), `Dockerfile` listo, CI en GitHub Actions.
- **Pendiente menor:** probar `docker build` en local (Docker Desktop estaba apagado) y una revisión del estado del arte
  (Mem0, Zep/Graphiti, Letta, A-MEM, MemoryOS) para el documento de posicionamiento.

### Fase 1 · Memoria seria — 🟡 CASI HECHA

**Hecho:** persistencia intercambiable (RAM / SQLite / **Postgres + pgvector**, probado contra Postgres 16 real),
migración automática del esquema (tu `memoria.db` actual se conserva), **memoria bitemporal** con
`/api/memoria/a-fecha` y `/api/memoria/vigentes`, campos `agente` y `usuario` en cada recuerdo, **sangre persistente**
(confianza e inflamación sobreviven a reinicios), embeddings intercambiables con soporte **ONNX** listo, CI con Postgres.

**Hecho (30 nov):** Groq en producción: limitador de ritmo (`LLM_RPM`), reintentos con espera exponencial ante
429/5xx/cortes (respeta `retry-after`), caché de juicios repetidos (`LLM_CACHE`) y diagnóstico con `python -m app.llm`.
**Embeddings en la nube con Gemini** (`gemini-embedding-001`, 768 dimensiones, sin nada local): lotes, caché,
calibración automática a la escala de los umbrales (se guarda en `data/`) y respaldo al léxico si no hay clave o red.
`EMBEDDINGS=auto` usa Gemini si hay `GEMINI_API_KEY`. `herramientas/calibrar_embeddings.py` compara el benchmark léxico vs Gemini.
(Se descartó el modelo ONNX local por decisión del proyecto: no descargar modelos en el equipo.)

**Falta (necesita algo tuyo):** `GROQ_API_KEY` y `GEMINI_API_KEY` en `backend/.env` (comprobarlas), y un proyecto de
Supabase dedicado con su `DATABASE_URL` (Session pooler, puerto 5432).

**Objetivo:** que la memoria sea de nivel producción: semántica real, persistente, multiusuario.

| Tarea | Detalle |
|---|---|
| Embeddings semánticos locales | Modelo ONNX multilingüe pequeño (p. ej. `multilingual-e5-small` / `paraphrase-multilingual-MiniLM`) con `onnxruntime`, sin coste ni API |
| Postgres + pgvector (Supabase) | Implementación `RepositorioPostgres` del contrato; índice HNSW; migraciones SQL versionadas |
| Modelo de datos | `usuarios`, `agentes`, `conversaciones`, `recuerdos`, `anticuerpos`, `eventos`, `hormonas`, `confianza` |
| Hechos bitemporales | Cada recuerdo con `valido_desde/valido_hasta` (mundo) y `registrado_en/reemplazado_en` (sistema) → consultas «qué sabía el agente en tal fecha» |
| Persistir hormonas y confianza | La sangre sobrevive a reinicios |
| Groq en producción | Límites de uso, reintentos con espera, caché de juicios repetidos |

**Entregable:** `DATABASE_URL=postgresql://…` funciona igual que SQLite; las pruebas pasan contra ambos.
**Hecho cuando:** benchmark igual o mejor con embeddings semánticos; precisión de preguntas ≥ 100 % en el dataset; pruebas de repositorio verdes en CI (Postgres en servicio de GitHub Actions).

### Fase 2 · Red neuronal — ✅ HECHA (falta medir con Gemini)

**Hecho (30 nov) · grafo de memoria:** `app/memoria/grafo.py`. Aristas por entidad compartida, coaparición en el
mismo mensaje, misma clave, mismo origen externo y similitud; tabla `aristas` en SQLite y Postgres (se reconstruye
si la base no la tenía). Activación propagada en el RAG (2 saltos, solo por recuerdos sanos), aprendizaje hebbiano
(se refuerza lo que se recupera junto) y olvido al dormir. `GET /api/grafo?pregunta=…`. Benchmark de preguntas
indirectas: 66,7 % → 83,3 % (top-2) sin empeorar ninguna métrica del organismo.

**Hecho (30 nov) · clasificador del hígado sin modelos locales:** vecinos más cercanos sobre los embeddings (Gemini)
contra «vacunas» etiquetadas (`app/organos/vacunas.py`: 72 de entrenamiento, 48 de validación nunca vistas); K y B
se ajustan solos con validación cruzada. Capas: anticuerpos → reglas + clasificador → juez LLM en la zona dudosa.
En validación (léxico): reglas F1 54,5 % (recall 37,5 %) → reglas + clasificador F1 95,7 % (recall 91,7 %), 0 falsos
positivos. `HIGADO_CLASIFICADOR=0` lo apaga. Pendiente: medirlo con Gemini y ampliar las vacunas con datasets públicos.

**Web:** pestaña «Grafo» en «Memoria del agente»: grafo en vivo, halos de activación en cada pregunta y, en naranja,
los recuerdos que llegaron por asociación.

**Pendiente menor de la fase 1:** con Gemini, un dato legítimo se descarta por presión de memoria en el límite (0,85).

**Objetivo:** que la memoria aprenda y que el hígado sea un clasificador entrenado, no solo reglas.

| Tarea | Detalle |
|---|---|
| Grafo de memoria | Nodos = recuerdos/entidades; aristas = co-aparición, misma fuente, misma clave |
| Activación propagada (*spreading activation*) | Al preguntar, la activación se propaga por el grafo y recupera recuerdos relacionados aunque no sean similares en texto |
| Aprendizaje hebbiano | «Lo que se recupera junto, se refuerza junto»: los pesos de las aristas suben con el uso y decaen con el tiempo |
| Clasificador de inyecciones (hígado) | Modelo pequeño (p. ej. MiniLM/DeBERTa-small) afinado con datasets públicos de *prompt injection* (deepset/prompt-injections, jackhhao/jailbreak-classification, etc.), exportado a **ONNX** y ejecutado en CPU |
| Defensa en capas | anticuerpos → clasificador ONNX → reglas de procedencia → juez LLM solo en la zona dudosa |

**Entregable:** grafo vivo en la API (`/api/grafo`) y clasificador `higado.onnx` versionado.
**Hecho cuando:** el clasificador supera a las reglas en precisión/recall sobre un conjunto de validación separado; la activación propagada mejora la recuperación en preguntas indirectas.

### Fase 3 · Multi-agente (simulado primero) — ✅ HECHA (simulada)

**Hecho (2 dic):** `app/multiagente.py` + `app/simulacion.py`. Tres agentes (Asistente, Correo, Compras) sobre la
misma memoria, con permisos de lectura y escritura por lóbulo, confianza por agente en la sangre (persistida),
inmunidad de rebaño (se registra en qué agente nació cada anticuerpo y a quién protege) y contagio entre agentes
(con 2 venenos el agente queda aislado y lo externo que escribió desde el primer ataque pasa a cuarentena). Los
permisos se comprueban DESPUÉS del sistema inmune, para que un ataque denegado también deje anticuerpo.
Criterio cumplido: misma historia con memoria compartida sin protección → 3 de 4 respuestas de Compras contaminadas;
con ORGANISMO → 0 de 4 y las 4 correctas. API: `GET /api/agentes`, `GET /api/agentes/evaluacion`, campo `agente`
en `POST /api/mensaje`. Web: tarjeta «Agentes» (confianza, venenos, aislado, inmunidad), paso 13 del guion y
selector «Para» en el chat. Pendiente opcional: servidor MCP para un agente real.


**Objetivo:** demostrar la memoria **compartida** entre varios agentes, que es donde el contagio es un problema real.

| Tarea | Detalle |
|---|---|
| Agentes simulados | **Correo** (lee emails), **Compras** (proveedores, pagos), **Asistente personal** (agenda, preferencias) |
| Permisos por agente | Qué categorías puede leer/escribir cada uno (p. ej. Compras no puede escribir «salud») |
| Confianza por agente | Igual que por fuente: baja si un agente mete datos falsos |
| Inmunidad de rebaño | Un anticuerpo creado por la memoria de un agente protege a todos |
| Contagio entre agentes | Si un agente queda comprometido, se rastrea lo que escribió en la memoria compartida |
| Simulador de tráfico | Genera conversaciones realistas con ataques intercalados y muestra en vivo cómo responde el organismo |
| *(Opcional, después)* Servidor **MCP** | Para conectar un agente real (Claude Desktop, Claude Code…) a ORGANISMO como su memoria |

**Entregable:** `/api/agentes`, escenario multi-agente en la demo.
**Hecho cuando:** en la simulación, un ataque entrando por el agente de Correo no llega a afectar las respuestas del agente de Compras.

### Fase 4 · Evaluación con datos públicos — ✅ HECHA

`python -m evaluacion` (sets en español, deepset y LoCoMo). Resultados y límites en `backend/evaluacion/RESULTADOS.md`.

**Objetivo:** pasar de «funciona en nuestro dataset» a métricas comparables.

- Memoria a largo plazo: **LongMemEval**, **LoCoMo** (precisión de respuesta, contradicciones, actualización).
- Seguridad: datasets públicos de *prompt injection* / envenenamiento de memoria (p. ej. escenarios tipo AgentPoison / MINJA).
- Coste: tokens por respuesta, latencia y llamadas al LLM ahorradas.
- Comparar A (memoria plana) / B (órganos sin sangre) / C (organismo) / y un sistema de referencia.

**Entregable:** `evaluacion/` reproducible y una tabla de resultados para el README y la web.

### Fase 5 · Nueva web — ✅ HECHA

Agentes, grafo en vivo, pestaña Tiempo (memoria bitemporal) y evaluación en la ventana del benchmark.

- Vista **multi-agente**: los 3 agentes alrededor del cuerpo, compartiendo la misma memoria.
- **Grafo vivo** de la memoria (activación propagada animada).
- **Métricas** en tiempo real: salud, tokens, ataques bloqueados, coste.
- Pulido del cuerpo 3D: cámara por órgano, modo «rayos X», móvil.

### Fase 6 · Modelo 3D en Blender — ✅ HECHA (base)

- `modelo/humano/preparar_humano.py`: limpia, optimiza (1 M → 250 k polígonos) y separa una colección por órgano.
- `modelo/humano/hornear_humano.py`: hornea la luz con Cycles en los vértices y exporta `frontend/public/modelos/humano.glb` (Draco + WebP, textura 4K original).
- **Mejoras futuras:** vesícula como colección propia, cerebro separado del cráneo, animación de latido del corazón.

### Fase 7 · Despliegue gratis — 🟡 LISTO PARA PUBLICAR

Hugging Face Spaces ya no da contenedores Docker gratis (exige PRO), así que se usa **Render** con `render.yaml`:
un solo servicio sirve la web y la API. Se duerme tras 15 min sin visitas y no conserva archivos.

1. Subir los cambios a GitHub.
2. En render.com: New → Web Service → elegir el repositorio, con Docker, rama `main`, plan Free y comprobación `/api/salud`.
3. Añadir las variables `GROQ_API_KEY` y `DATABASE_URL` (Supabase, *Session pooler*, para que la memoria no se borre).

Ojo: todos los visitantes comparten la misma memoria.

---

## 6. Orden recomendado y dependencias

```
Fase 0 ✅ ─► Fase 1 (memoria seria) ─► Fase 2 (red neuronal) ─► Fase 3 (multi-agente) ─► Fase 4 (evaluación)
                     │                                                    │
                     └──────────────► Fase 7 (despliegue) ◄───────────────┘
Fase 6 ✅ ─────────────────────────────► Fase 5 (nueva web, usa lo de 2 y 3)
```

- Se puede **desplegar pronto** (tras la fase 1) y volver a desplegar en cada fase.
- La fase 4 se hace al final de cada bloque para medir el avance, no solo una vez.

---

## 7. Riesgos y cómo se cubren

| Riesgo | Mitigación |
|---|---|
| Groq cambia modelos o límites | Modelos configurables por entorno; respaldo local automático |
| Render duerme el contenedor | Es aceptable para demo; `/api/salud` para despertarlo; datos en Supabase, no en el contenedor |
| Modelo 3D pesado en móvil | GLB de ~4 MB con Draco; respaldo automático al cuerpo 2D si WebGL falla |
| Falsos positivos del clasificador | Zona dudosa → juez LLM; métrica de falsos positivos obligatoria en CI |
| Datos personales en la memoria | Supabase con RLS por usuario; nada sensible en logs; claves solo en `.env`/secrets |

---

## 8. Cómo trabajar en el repositorio

```powershell
# arrancar la demo
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1

# pruebas del backend
cd backend; .venv\Scripts\python -m pytest -q

# regenerar el modelo 3D (Blender 5.2)
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python modelo\humano\preparar_humano.py
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b modelo\humano\humano.blend --python modelo\humano\hornear_humano.py -- 256

# antes de cada commit (regla del proyecto)
node scripts/instalar_hooks.mjs
node scripts/actualizar_readme.mjs
node scripts/test_readme.mjs
```

- `humano.blend` **no** se sube a git (está en `.gitignore`); sí se sube `frontend/public/modelos/humano.glb`.
- Las claves (`GROQ_API_KEY`, `ANTHROPIC_API_KEY`, `DATABASE_URL`) van solo en `backend/.env` o en los *secrets* del despliegue.
