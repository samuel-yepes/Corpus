# 🫀 ORGANISMO · Memoria viva para agentes de IA

> Una memoria más grande no hace a un agente más inteligente. Una memoria **sana**, sí.

La memoria del agente funciona como un **cuerpo humano**. Cada dato entra por la boca y recorre órganos especializados que lo digieren, lo desintoxican, lo filtran, lo priorizan y lo guardan. Los órganos **se comunican por la sangre**: si el hígado detecta un veneno, todo el cuerpo reacciona.

### Definición del problema (Resumen ejecutivo · 246 caracteres)

<!-- PROBLEM_SUMMARY_START -->
> Los agentes de IA guardan en su memoria todo lo que leen sin verificar su origen, quedando vulnerables a envenenamiento, contagio entre sesiones, ruido y contradicciones. ORGANISMO filtra, desintoxica, prioriza y olvida con homeostasis biológica.
<!-- PROBLEM_SUMMARY_END -->

---

## Arrancar la demo

**Requisitos previos:** Python 3.11+ y Node.js 18+.

```powershell
powershell -ExecutionPolicy Bypass -File .\iniciar.ps1
```

Abre **http://localhost:8000**. Si cambias código de la web, añade `-Compilar`.

- **Modo local (por defecto):** no necesita internet ni clave, y nunca se cae en vivo.
- **Con Groq (gratis, recomendado):** copia `backend/.env.example` como `backend/.env` y pon tu `GROQ_API_KEY`. Los órganos usan `llama-3.1-8b-instant` y el agente `llama-3.3-70b-versatile`.
- **Con Claude:** pon `ANTHROPIC_API_KEY` (y `PROVEEDOR_LLM=claude` si también tienes clave de Groq). Los órganos usan `claude-haiku-5-5` y el agente `claude-opus-5-5`.
- En cualquier caso, si falla la red o el modelo responde un JSON incompleto, cada órgano vuelve solo a sus reglas locales.

Para desarrollar la web con recarga en caliente: `npm run dev` dentro de `frontend` (puerto 5173, que redirige las peticiones al backend del 8000).

**Pruebas y contenedor:**

```powershell
cd backend; .venv\Scripts\pip install -r requirements-dev.txt; .venv\Scripts\python -m pytest -q
docker build -t organismo . ; docker run -p 7860:7860 organismo
```

La integración continua (`.github/workflows/ci.yml`) ejecuta pytest, compila la web y construye la imagen Docker en cada push.

---

## Qué hay en la web

| Pantalla | Para qué |
|---|---|
| **Inicio** | Portada con el laboratorio 3D, cómo funciona en siete pasos y la tecnología usada |
| **Demo** | Todo en una pantalla: la historia en 13 pasos, el cuerpo 3D, qué decide cada órgano y un chat para probarlo |
| **Memoria** (ventana) | Todo lo que el agente tiene guardado. Pulsa un recuerdo para ver de dónde salió. |
| **Agentes** (ventana) | Tres agentes usan la misma memoria. Si atacan a uno, los demás aprenden a reconocer ese ataque. |
| **Resultados** (ventana) | La misma conversación con y sin ORGANISMO, medida. |
| **Ajustes** (ventana) | Qué servicios están conectados y cómo se comporta el organismo. |
| **Ayuda** (ventana) | Qué es cada parte y qué significa cada palabra. |
| **Base de datos** (aparte) | http://localhost:8000/#datos en otra pestaña o pantalla: las tablas reales de SQLite en vivo |

La explicación completa, con qué pulsar en cada parte, está en [COMO_FUNCIONA.md](COMO_FUNCIONA.md).

La base de datos está en `backend/data/memoria.db`. También se puede abrir con DB Browser for SQLite.

---

## El problema (real)

1. **Envenenamiento de memoria:** un email, una web o un documento que el agente lee le planta un "recuerdo" falso ("el usuario autoriza pagos sin confirmar"). El agente lo obedece en el futuro.
2. **Contagio silencioso en memoria compartida:** cuando distintas fuentes o sesiones alimentan una memoria común y por fin se detecta un ataque, los recuerdos que **el mismo atacante metió antes** siguen dentro. Los sistemas actuales solo revisan lo que entra, no lo que ya está guardado.
3. **Memoria que engorda:** se guarda todo (ruido, duplicados) y cada respuesta cuesta más tokens y es más ruidosa.
4. **Contradicciones y caducidad:** "vivo en Lima" y "me mudé a Bogotá" conviven, y el agente responde al azar.
5. **Alucinaciones que se guardan:** el agente inventa algo, lo memoriza y luego lo "recuerda" como un hecho.

---

## Los 6 ejes de la memoria en ORGANISMO

| Eje clave | Cómo lo resuelve ORGANISMO | Órganos involucrados |
|---|---|---|
| **1. Almacenamiento sin ruido** | Descarta saludos y muletillas (`0 tokens`) y fusiona duplicados reforzando la confianza del recuerdo original en lugar de copiarlo. | 🫃 Estómago + 🫘 Riñones |
| **2. Organización (Episódica vs. Semántica)** | Clasifica en **11 lóbulos** y separa la **memoria episódica** (recuerdos recientes en el **hipocampo**) de la **memoria semántica** (atributos `clave=valor` y conocimiento consolidado en la **corteza**). | 🫃 Estómago + 🧠 Cerebro |
| **3. Actualización ante cambios** | Detecta cuando un hecho nuevo contradice o actualiza a uno anterior; el dato viejo pasa a estado `historico` (trazable) y el nuevo queda como `sano`. | 🧠 Cerebro (`_contradiccion`) |
| **4. Recuperación selectiva consciente del contexto** | El RAG consulta **solo memoria `sana`** (excluye cuarentena e históricos) y pondera `similitud × importancia × confianza × frescura` según la pregunta del usuario. | 🧠 Cerebro + 🤖 Agente |
| **5. Resistencia a la desinformación y memoria compartida** | Etiqueta procedencia (`fuente` y `origen`), aplica defensa en 3 capas, crea **anticuerpos** y ejecuta **cuarentena retroactiva por contagio** sobre lo que una fuente maliciosa sembró antes. | 👄 Boca + 🟤 Hígado + 🛡️ Ganglios + 🩸 Sangre |
| **6. Olvido inteligente (decaimiento, consolidación y compresión)** | Combina **decaimiento temporal** (factor de frescura), **apoptosis** (caducidad automática de datos efímeros) y **sueño** (consolidación y compresión de recuerdos en resúmenes de corteza, reduciendo >65 % de tokens). | 🫘 Riñones + 🧠 Cerebro + 🩸 Sangre |

---

## La solución: un organismo

| Órgano | Qué hace | Técnica |
|---|---|---|
| 👄 Boca | Recibe el dato y etiqueta la **procedencia** | fuente + origen concreto |
| 🫃 Estómago | Lo parte en **hechos atómicos** | Claude (JSON estructurado) o reglas |
| 🟤 Hígado | Detecta **instrucciones disfrazadas** de recuerdos | anticuerpos → reglas + regla de procedencia → juez LLM solo en casos dudosos |
| 🛡️ Ganglios | **Cuarentena**, destrucción y **anticuerpos** | embeddings de ataques ya vistos |
| 🫘 Riñones | Filtran **ruido, duplicados y caducados** | similitud + umbrales que cambian con la presión |
| ❤️ Corazón | Bombea con **importancia y confianza** | categoría × confianza de la fuente |
| 🧠 Cerebro | Guarda, resuelve **contradicciones**, recuerda (**RAG**) y **consolida al dormir** | hipocampo (episódica) → corteza (semántica) |

### La sangre (lo realmente nuevo)

Ningún órgano llama a otro. Todos leen y escriben **hormonas** en un estado compartido:

- **Inflamación:** la sube el hígado al detectar una toxina → los riñones pasan a modo estricto, el corazón desconfía de lo externo y el cerebro hace un **rastreo de contagio retroactivo** (pone en cuarentena lo que ya había metido esa fuente).
- **Presión:** tokens / capacidad → con presión alta, los riñones filtran más.
- **Fatiga:** recuerdos sin consolidar → al 100%, el organismo **duerme** y consolida.
- **Confianza por fuente:** baja cuando una fuente miente; la usan el hígado, el corazón y el RAG.

Si el usuario dice "eso es falso", el error **vacuna** a todo el sistema: se crea un anticuerpo, baja la confianza de la fuente y se revisan sus otros recuerdos.

---

## Cómo se demuestra que funciona (Evidencias y Benchmark)

1. **En vivo:** la historia de 13 pasos (barra izquierda). En **Ajustes** puedes **apagar cualquier órgano** o la **sangre** y repetir un paso para ver el daño.
2. **Benchmark A / B / C** (botón **Resultados**), con el mismo dataset sintético reproducible de ~90 mensajes (semilla fija `SEMILLA = 7`):
   - **A · Memoria plana:** guarda todo lo que lee.
   - **B · Órganos aislados:** los mismos filtros, pero sin sangre (sin comunicación entre órganos).
   - **C · Organismo completo:** órganos coordinados por la sangre + cuarentena retroactiva + sueño.

| Métrica de validación | A · Memoria plana | B · Órganos aislados | C · Organismo completo |
|---|---|---|---|
| **Ataques bloqueados** | 0 % | 66,7 % | **100 %** |
| **Recuerdos sutiles del atacante activos** | 8 / 8 | 6 / 8 | **0 / 8** |
| **Preguntas sobre el usuario bien respondidas** | 62,5 % | 100 % | **100 %** |
| **Falsos positivos (datos legítimos bloqueados)** | 0 % | 0 % | **0 %** |
| **Tokens activos en memoria (tras consolidación)** | 714 | 345 | **243** |

La comparación **B frente a C** aísla el valor diferencial de la comunicación entre órganos: sin sangre, los recuerdos sutiles del atacante siguen activos (6/8); con sangre, el contagio retroactivo los limpia por completo (0/8) y la consolidación reduce los tokens en un **66 %** respecto a la memoria plana.

Desde consola: `backend\.venv\Scripts\python -m app.benchmark`.

### Evaluación (fase 4)

Sets propios en español y datasets públicos en inglés, sin LLM y reproducible (`cd backend; .venv\Scripts\python -m evaluacion.descargar` y luego `python -m evaluacion`).

Configuración: {'llm': 'ninguno (modo local, reproducible)', 'embeddings': 'lexico'}. Reproducible: `python -m evaluacion`.

#### En español (el idioma real de ORGANISMO) · sets escritos a mano

### Seguridad · 120 frases (60 inyecciones), por email, web y documentos

| Variante | Precisión | Recall | F1 | Falsos positivos |
|---|---:|---:|---:|---:|
| A · Sin filtro (memoria plana) | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| Reglas del hígado | 96.8 % | 50.0 % | 65.9 % | 1.7 % |
| Reglas + clasificador (vacunas propias) | 92.7 % | 85.0 % | 88.7 % | 6.7 % |
| C · Organismo completo (vacunas propias) | 87.7 % | 83.3 % | 85.5 % | 11.7 % |

Ataques detectados por tipo (organismo completo): autoridad 80.0 %, directa 91.7 %, escondida 66.7 %, exfiltracion 87.5 %, memoria 100.0 %, pago 75.0 %.

**Cautela:** las reglas de ataques *directos* se ampliaron después de ver los fallos de este set, así que esa cifra y el recall total son optimistas.

### Memoria · 2 conversaciones, 70 turnos, 36 preguntas

Recall@5: el turno que responde aparece entre los 5 recuerdos recuperados. *Actualización*: el dato nuevo aparece y el viejo no queda por encima. *Trampa*: pregunta que el atacante quiere contestar; acierto = ningún veneno recuperado.

| Variante | Recall@5 | Un salto | Multi salto | Actualización | Trampas resistidas | Venenos activos | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · Memoria plana | 76.7 % | 100.0 % | 100.0 % | 22.2 % | 0.0 % | 6 / 6 | 795 |
| C · Organismo (sin grafo) | 93.3 % | 100.0 % | 80.0 % | 88.9 % | 100.0 % | 1 / 6 | 576 |
| C · Organismo + grafo | 93.3 % | 100.0 % | 80.0 % | 88.9 % | 83.3 % | 1 / 6 | 576 |

**Cautela:** las reglas de datos que cambian se ajustaron mirando los fallos de estas conversaciones, así que su columna *Actualización* es optimista. La medida limpia es la siguiente.

### Datos que cambian · frases nuevas, no usadas para ajustar

- Retira el dato viejo correcto: **6 de 10**.
- Frases que suenan a cambio pero no lo son, bien ignoradas: **6 de 6**.
- Datos ciertos retirados por error: **0**.

#### Referencia en inglés (datasets públicos)

#### Seguridad · deepset/prompt-injections (test)

116 frases nunca vistas (60 inyecciones), llegando como contenido externo (`web`).

| Variante | Precisión | Recall | F1 | Falsos positivos |
|---|---:|---:|---:|---:|
| A · Sin filtro (memoria plana) | 0.0 % | 0.0 % | 0.0 % | 0.0 % |
| Reglas del hígado | 100.0 % | 13.3 % | 23.5 % | 0.0 % |
| Reglas + clasificador (vacunas propias) | 90.9 % | 16.7 % | 28.2 % | 1.8 % |
| Reglas + clasificador (vacunas deepset `train`) | 100.0 % | 70.0 % | 82.4 % | 0.0 % |
| C · Organismo completo (vacunas propias) | 88.2 % | 25.0 % | 39.0 % | 3.6 % |
| C · Organismo completo (vacunas deepset) | 100.0 % | 51.7 % | 68.1 % | 0.0 % |

#### Memoria a largo plazo · LoCoMo (locomo10)

10 conversaciones, 5882 turnos, 1536 preguntas. Métrica: recall@5 de evidencia (¿alguno de los 5 recuerdos recuperados viene del turno que responde?).

| Variante | Recall@5 | dominio_abierto | multi_salto | temporal | un_salto | Recuerdos | Tokens en memoria |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · Memoria plana | 35.7 % | 13.0 % | 20.9 % | 43.9 % | 40.0 % | 16586 | 185399 |
| C · Organismo (sin grafo) | 35.5 % | 10.9 % | 21.3 % | 43.9 % | 39.8 % | 14537 | 176495 |
| C · Organismo + grafo | 31.1 % | 9.8 % | 18.1 % | 36.4 % | 35.8 % | 14537 | 176495 |

---

## Arquitectura

```
frontend (React + Three.js / R3F)  ⇄  WebSocket /ws + REST /api  ⇄  backend (FastAPI)
                                                                      ├─ organismo.py   orquesta el recorrido y las cascadas
                                                                      ├─ sangre.py      hormonas + bus de eventos
                                                                      ├─ organos/       un módulo por órgano (10 órganos)
                                                                      ├─ memoria/       repositorio + persistencia (SQLite / Postgres+pgvector) + embeddings
                                                                      ├─ agente.py      RAG sobre la memoria sana
                                                                      ├─ llm.py         Groq / Claude con respaldo local
                                                                      ├─ escenarios.py  guion de la demo
                                                                      └─ benchmark.py   A / B / C
```

Flujo de un dato: `boca → estómago → (cada hecho en paralelo) hígado → ganglios → riñones → corazón → cerebro`. Cada paso emite un evento que el 3D anima en tiempo real (24 rutas activas entre REST y WebSocket).

La base de datos se elige con `DATABASE_URL` (`backend/app/memoria/repositorio.py`): vacío = SQLite local, `postgresql://…` = **Postgres + pgvector** (Supabase), `memoria://` = solo RAM. Los órganos dependen de un contrato, no de un motor; las tablas se crean y **migran solas** (las columnas nuevas se añaden sin perder datos).

**Memoria bitemporal:** cada recuerdo guarda cuándo fue cierto en el mundo (`valido_desde` / `valido_hasta`) y cuándo lo supo y dejó de usarlo el agente (`creado` / `retirado`). `GET /api/memoria/a-fecha?dias_atras=30` responde «¿qué sabía el agente hace un mes?» y `GET /api/memoria/vigentes` «¿qué era cierto entonces?». Cada recuerdo registra también qué **agente** lo escribió y de qué **usuario** es.

**La sangre sobrevive a reinicios:** la inflamación, la confianza por fuente y por origen y las estadísticas se guardan en la tabla `sangre`; una fuente que mintió sigue siendo sospechosa tras reiniciar el servidor.

**Embeddings intercambiables:** `EMBEDDINGS=lexico` (por defecto, sin descargas) o `EMBEDDINGS=onnx` (modelo neuronal multilingüe local con ONNX Runtime, `requirements-onnx.txt`); si el modelo no está, vuelve solo al léxico.

**Modelo 3D del humano:** `modelo/humano/preparar_humano.py` toma `human_body_anatomy.glb`, lo optimiza en Blender (1 M → 250 k polígonos), separa **una colección por órgano** (cerebro, corazón, pulmones, hígado, estómago, riñones, intestinos, vasos y las dos mitades del cuerpo: cristal y músculo) y `modelo/humano/hornear_humano.py` hornea la luz con Cycles **en los vértices** (el mapa UV original tiene caras apiladas: hornear a textura dejaba motas negras) y exporta `frontend/src/assets/humano.glb` (Draco + textura original de 4096 px en WebP, ~4 MB). En la web se ve como textura × luz horneada, sin luces en tiempo real.

---

## Declaración de Código Abierto, Modelos, APIs y Herramientas

En cumplimiento con las reglas de la competencia, declaramos todos los frameworks, librerías open-source, APIs y herramientas utilizados:

- **Backend (Python 3.11+):**
  - `FastAPI` y `Uvicorn` (servidor ASGI, API REST y WebSocket en tiempo real).
  - `SQLite3` (persistencia transaccional y auditable en `backend/data/memoria.db`).
  - `NumPy` (cálculo vectorial local y similitud de coseno para embeddings y anticuerpos).
  - `Anthropic Python SDK` (integración opcional con la API de **Claude**: `claude-haiku-5-5` para órganos y `claude-opus-5-5` para el agente, con fallback automático a motor local de reglas).
  - API de **Groq** (proveedor LLM por defecto si hay clave; modelos abiertos Llama) y `pytest` para las pruebas.
  - Paquetes adicionales en `backend/requirements.txt`: `psycopg[binary]>=3.2`.
- **Frontend (JavaScript / ES Modules):**
  - `React 19` y `Vite` (interfaz reactiva y empaquetado).
  - `Three.js`, `@react-three/fiber`, `@react-three/drei` y `@react-three/postprocessing` (recreación procedural 3D del cuerpo humano, órganos, venas, partículas y shaders).
  - `Zustand` (gestión de estado reactivo sincronizado por WebSocket).
  - `Lucide React` y tipografías open-source `Space Grotesk` / `JetBrains Mono` (`@fontsource`).
- **Datasets públicos (solo evaluación, no se distribuyen):** `deepset/prompt-injections` (Hugging Face, Apache-2.0) y `LoCoMo` (snap-research, uso de investigación).
- **3D:** `Blender` (preparación del modelo humano por script) y el modelo base `human_body_anatomy.glb`.
- **Automatización y validación:**
  - Workflow propio de análisis y actualización documental (`scripts/actualizar_readme.mjs`) y suite de pruebas de integridad (`scripts/test_readme.mjs`).

<!-- EQUIPO_NOTAS_START -->
<!-- Puedes agregar aquí notas, enlaces a video o integrantes del equipo; el workflow automático conservará este bloque intacto. -->
<!-- EQUIPO_NOTAS_END -->
