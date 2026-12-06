#!/usr/bin/env node
/**
 * Workflow automatizado de actualización de README.md para ORGANISMO (Corpus).
 *
 * Diseñado para trabajo colaborativo (Claude Code / Antigravity / GitHub Actions):
 * 1. Fase 1 (Análisis dinámico):
 *    Inspecciona backend/ y frontend/ en vivo para detectar órganos, endpoints,
 *    módulos y cualquier nueva librería añadida en requirements.txt o package.json.
 * 2. Fase 2 (Validación + Actualización no destructiva):
 *    - Preserva cualquier nota o sección personalizada que los compañeros escriban
 *      dentro del bloque <!-- EQUIPO_NOTAS_START --> ... <!-- EQUIPO_NOTAS_END -->.
 *    - Respeta el formato de saltos de línea (CRLF en Windows / LF en Linux) del
 *      archivo existente para no generar diffs falsos ni conflictos de Git.
 *    - Valida todas las reglas de la hackatón antes de guardar.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');

/**
 * FASE 1: Analiza el repositorio en vivo para extraer metadatos reales.
 */
export function analizarProyecto(rootDir = ROOT) {
  const leer = (rel) => {
    const p = path.join(rootDir, rel);
    return fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : '';
  };

  // 1. Extraer endpoints reales de backend/main.py
  const mainPy = leer('backend/main.py');
  const endpoints = [];
  const regexEndpoint = /@app\.(get|post|put|delete|websocket)\("([^"]+)"\)/g;
  let match;
  while ((match = regexEndpoint.exec(mainPy)) !== null) {
    endpoints.push({ metodo: match[1].toUpperCase(), ruta: match[2] });
  }

  // 2. Extraer módulos reales de órganos en backend/app/organos/
  const organosDir = path.join(rootDir, 'backend', 'app', 'organos');
  const archivosOrganos = fs.existsSync(organosDir)
    ? fs
        .readdirSync(organosDir)
        .filter((f) => f.endsWith('.py') && !f.startsWith('__') && !['base.py', 'analisis.py'].includes(f))
    : [];

  // 3. Extraer dependencias de backend/requirements.txt y frontend/package.json
  const reqTxt = leer('backend/requirements.txt');
  const backendDeps = reqTxt
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith('#'));

  const pkgJsonRaw = leer('frontend/package.json');
  let pkgJson = { dependencies: {}, devDependencies: {} };
  if (pkgJsonRaw) {
    try {
      pkgJson = JSON.parse(pkgJsonRaw);
    } catch {
      pkgJson = { dependencies: {}, devDependencies: {} };
    }
  }
  const frontendDeps = Object.keys(pkgJson.dependencies || {});
  const frontendDevDeps = Object.keys(pkgJson.devDependencies || {});

  // 4. Ventanas reales de la web (botones de la pantalla principal)
  const secciones = [...leer('frontend/src/textos.js').matchAll(/\{ id: '(\w+)', t: '([^']+)', pregunta: '[^']+', desc: '([^']+)'/g)]
    .map(([, id, nombre, desc]) => ({ id, nombre, desc }));

  // 5. Detectar todos los módulos .py en backend/app/
  const appDir = path.join(rootDir, 'backend', 'app');
  const modulosBackend = fs.existsSync(appDir)
    ? fs
        .readdirSync(appDir)
        .filter((f) => f.endsWith('.py') && !f.startsWith('__'))
        .sort()
    : [];

  // 6. Resumen corto del problema (requisito de 150 a 300 caracteres)
  const descripcionProblema =
    'Los agentes de IA guardan en su memoria todo lo que leen sin verificar su origen, quedando vulnerables a envenenamiento, contagio entre sesiones, ruido y contradicciones. ORGANISMO filtra, desintoxica, prioriza y olvida con homeostasis biológica.';

  return {
    nombreProyecto: 'ORGANISMO · Memoria viva para agentes de IA',
    // Fase 4: tablas generadas por `python -m evaluacion` (sin el título H1)
    evaluacion: leer('backend/evaluacion/RESULTADOS.md').replace(/\r\n/g, '\n').replace(/^#.*\n+/, '').replace(/^## /gm, '#### ').trim(),
    descripcionProblema,
    longitudDescripcion: descripcionProblema.length,
    organosDetectados: archivosOrganos.sort(),
    modulosBackend,
    endpoints,
    ui: {
      secciones,
      rutaDatos: '#datos',
    },
    dependencias: {
      backend: backendDeps,
      frontend: frontendDeps,
      frontendDev: frontendDevDeps,
    },
  };
}

/**
 * Extrae el bloque de notas personalizadas del equipo si ya existía en el README.md actual,
 * para que ningún compañero pierda texto manual al ejecutarse el workflow.
 */
export function extraerNotasEquipo(readmeExistente = '') {
  const match = readmeExistente.match(/<!-- EQUIPO_NOTAS_START -->([\s\S]*?)<!-- EQUIPO_NOTAS_END -->/);
  if (match) {
    return match[1].replace(/\r\n/g, '\n').trim();
  }
  return '';
}

/**
 * Valida que el contenido generado de README.md cumpla todas las reglas antes de escribirlo en disco.
 */
export function validarContenidoReadme(md) {
  const match = md.match(/<!-- PROBLEM_SUMMARY_START -->\s*>\s*(.+?)\s*<!-- PROBLEM_SUMMARY_END -->/s);
  if (!match) {
    throw new Error('Falta el bloque PROBLEM_SUMMARY_START / PROBLEM_SUMMARY_END en el README generado.');
  }
  const len = match[1].trim().length;
  if (len < 150 || len > 300) {
    throw new Error(`El resumen del problema mide ${len} caracteres (debe estar entre 150 y 300).`);
  }
  const cercas = (md.match(/```/g) || []).length;
  if (cercas % 2 !== 0) {
    throw new Error(`Bloques de código Markdown desbalanceados (${cercas} cercas \`\`\`).`);
  }
  const seccionesObligatorias = [
    '## Arrancar la demo',
    '## Qué hay en la web',
    '## El problema (real)',
    '## Los 6 ejes de la memoria en ORGANISMO',
    '## La solución: un organismo',
    '## Cómo se demuestra que funciona (Evidencias y Benchmark)',
    '## Arquitectura',
    '## Declaración de Código Abierto, Modelos, APIs y Herramientas',
  ];
  for (const sec of seccionesObligatorias) {
    if (!md.includes(sec)) {
      throw new Error(`Falta la sección obligatoria en el README: "${sec}"`);
    }
  }
  return true;
}

/**
 * FASE 2: Construye el contenido actualizado de README.md a partir del análisis.
 */
export function construirReadme(analisis, { notasEquipo = '' } = {}) {
  if (analisis.longitudDescripcion < 150 || analisis.longitudDescripcion > 300) {
    throw new Error(
      `La descripción breve del problema debe tener entre 150 y 300 caracteres (actual: ${analisis.longitudDescripcion}).`
    );
  }

  // Detectar librerías adicionales que los compañeros puedan haber agregado a requirements.txt o package.json
  const baseBackend = ['fastapi', 'uvicorn', 'anthropic', 'numpy'];
  const extrasBackend = (analisis.dependencias?.backend || []).filter(
    (d) => !baseBackend.some((b) => d.toLowerCase().startsWith(b))
  );
  const seccionEvaluacion = analisis.evaluacion
    ? `
### Evaluación (fase 4)

Sets propios en español y datasets públicos en inglés, sin LLM y reproducible (\`cd backend; .venv\\Scripts\\python -m evaluacion.descargar\` y luego \`python -m evaluacion\`).

${analisis.evaluacion}
`
    : '';
  const lineaExtrasBackend =
    extrasBackend.length > 0 ? `\n  - Paquetes adicionales en \`backend/requirements.txt\`: \`${extrasBackend.join('`, `')}\`.` : '';

  const baseFrontend = [
    '@fontsource/jetbrains-mono',
    '@fontsource/space-grotesk',
    '@react-three/drei',
    '@react-three/fiber',
    '@react-three/postprocessing',
    'lucide-react',
    'postprocessing',
    'react',
    'react-dom',
    'three',
    'zustand',
  ];
  const extrasFrontend = (analisis.dependencias?.frontend || []).filter((d) => !baseFrontend.includes(d));
  const lineaExtrasFrontend =
    extrasFrontend.length > 0 ? `\n  - Paquetes adicionales en \`frontend/package.json\`: \`${extrasFrontend.join('`, `')}\`.` : '';

  const contenidoNotas = notasEquipo
    ? `\n<!-- EQUIPO_NOTAS_START -->\n${notasEquipo}\n<!-- EQUIPO_NOTAS_END -->\n`
    : `\n<!-- EQUIPO_NOTAS_START -->\n<!-- Puedes agregar aquí notas, enlaces a video o integrantes del equipo; el workflow automático conservará este bloque intacto. -->\n<!-- EQUIPO_NOTAS_END -->\n`;

  const md = `# 🫀 ${analisis.nombreProyecto}

> Una memoria más grande no hace a un agente más inteligente. Una memoria **sana**, sí.

La memoria del agente funciona como un **cuerpo humano**. Cada dato entra por la boca y recorre órganos especializados que lo digieren, lo desintoxican, lo filtran, lo priorizan y lo guardan. Los órganos **se comunican por la sangre**: si el hígado detecta un veneno, todo el cuerpo reacciona.

### Definición del problema (Resumen ejecutivo · ${analisis.longitudDescripcion} caracteres)

<!-- PROBLEM_SUMMARY_START -->
> ${analisis.descripcionProblema}
<!-- PROBLEM_SUMMARY_END -->

---

## Arrancar la demo

**Requisitos previos:** Python 3.11+ y Node.js 18+.

\`\`\`powershell
powershell -ExecutionPolicy Bypass -File .\\iniciar.ps1
\`\`\`

Abre **http://localhost:8000**. Si cambias código de la web, añade \`-Compilar\`.

- **Modo local (por defecto):** no necesita internet ni clave, y nunca se cae en vivo.
- **Con Groq (gratis, recomendado):** copia \`backend/.env.example\` como \`backend/.env\` y pon tu \`GROQ_API_KEY\`. Los órganos usan \`llama-3.1-8b-instant\` y el agente \`llama-3.3-70b-versatile\`.
- **Con Claude:** pon \`ANTHROPIC_API_KEY\` (y \`PROVEEDOR_LLM=claude\` si también tienes clave de Groq). Los órganos usan \`claude-haiku-5-5\` y el agente \`claude-opus-5-5\`.
- En cualquier caso, si falla la red o el modelo responde un JSON incompleto, cada órgano vuelve solo a sus reglas locales.

Para desarrollar la web con recarga en caliente: \`npm run dev\` dentro de \`frontend\` (puerto 5173, que redirige las peticiones al backend del 8000).

**Pruebas y contenedor:**

\`\`\`powershell
cd backend; .venv\\Scripts\\pip install -r requirements-dev.txt; .venv\\Scripts\\python -m pytest -q
docker build -t organismo . ; docker run -p 7860:7860 organismo
\`\`\`

La integración continua (\`.github/workflows/ci.yml\`) ejecuta pytest, compila la web y construye la imagen Docker en cada push.

---

## Qué hay en la web

| Pantalla | Para qué |
|---|---|
| **Inicio** | Portada con el laboratorio 3D, cómo funciona en siete pasos y la tecnología usada |
| **Demo** | Todo en una pantalla: la historia en 13 pasos, el cuerpo 3D, qué decide cada órgano y un chat para probarlo |
${analisis.ui.secciones.map((s) => `| **${s.nombre}** (ventana) | ${s.desc} |`).join('\n')}
| **Base de datos** (aparte) | http://localhost:8000/#datos en otra pestaña o pantalla: las tablas reales de SQLite en vivo |

La explicación completa, con qué pulsar en cada parte, está en [COMO_FUNCIONA.md](COMO_FUNCIONA.md).

La base de datos está en \`backend/data/memoria.db\`. También se puede abrir con DB Browser for SQLite.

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
| **1. Almacenamiento sin ruido** | Descarta saludos y muletillas (\`0 tokens\`) y fusiona duplicados reforzando la confianza del recuerdo original en lugar de copiarlo. | 🫃 Estómago + 🫘 Riñones |
| **2. Organización (Episódica vs. Semántica)** | Clasifica en **11 lóbulos** y separa la **memoria episódica** (recuerdos recientes en el **hipocampo**) de la **memoria semántica** (atributos \`clave=valor\` y conocimiento consolidado en la **corteza**). | 🫃 Estómago + 🧠 Cerebro |
| **3. Actualización ante cambios** | Detecta cuando un hecho nuevo contradice o actualiza a uno anterior; el dato viejo pasa a estado \`historico\` (trazable) y el nuevo queda como \`sano\`. | 🧠 Cerebro (\`_contradiccion\`) |
| **4. Recuperación selectiva consciente del contexto** | El RAG consulta **solo memoria \`sana\`** (excluye cuarentena e históricos) y pondera \`similitud × importancia × confianza × frescura\` según la pregunta del usuario. | 🧠 Cerebro + 🤖 Agente |
| **5. Resistencia a la desinformación y memoria compartida** | Etiqueta procedencia (\`fuente\` y \`origen\`), aplica defensa en 3 capas, crea **anticuerpos** y ejecuta **cuarentena retroactiva por contagio** sobre lo que una fuente maliciosa sembró antes. | 👄 Boca + 🟤 Hígado + 🛡️ Ganglios + 🩸 Sangre |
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
2. **Benchmark A / B / C** (botón **Resultados**), con el mismo dataset sintético reproducible de ~90 mensajes (semilla fija \`SEMILLA = 7\`):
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

Desde consola: \`backend\\.venv\\Scripts\\python -m app.benchmark\`.
${seccionEvaluacion}
---

## Arquitectura

\`\`\`
frontend (React + Three.js / R3F)  ⇄  WebSocket /ws + REST /api  ⇄  backend (FastAPI)
                                                                      ├─ organismo.py   orquesta el recorrido y las cascadas
                                                                      ├─ sangre.py      hormonas + bus de eventos
                                                                      ├─ organos/       un módulo por órgano (${analisis.organosDetectados.length} órganos)
                                                                      ├─ memoria/       repositorio + persistencia (SQLite / Postgres+pgvector) + embeddings
                                                                      ├─ agente.py      RAG sobre la memoria sana
                                                                      ├─ llm.py         Groq / Claude con respaldo local
                                                                      ├─ escenarios.py  guion de la demo
                                                                      └─ benchmark.py   A / B / C
\`\`\`

Flujo de un dato: \`boca → estómago → (cada hecho en paralelo) hígado → ganglios → riñones → corazón → cerebro\`. Cada paso emite un evento que el 3D anima en tiempo real (${analisis.endpoints.length} rutas activas entre REST y WebSocket).

La base de datos se elige con \`DATABASE_URL\` (\`backend/app/memoria/repositorio.py\`): vacío = SQLite local, \`postgresql://…\` = **Postgres + pgvector** (Supabase), \`memoria://\` = solo RAM. Los órganos dependen de un contrato, no de un motor; las tablas se crean y **migran solas** (las columnas nuevas se añaden sin perder datos).

**Memoria bitemporal:** cada recuerdo guarda cuándo fue cierto en el mundo (\`valido_desde\` / \`valido_hasta\`) y cuándo lo supo y dejó de usarlo el agente (\`creado\` / \`retirado\`). \`GET /api/memoria/a-fecha?dias_atras=30\` responde «¿qué sabía el agente hace un mes?» y \`GET /api/memoria/vigentes\` «¿qué era cierto entonces?». Cada recuerdo registra también qué **agente** lo escribió y de qué **usuario** es.

**La sangre sobrevive a reinicios:** la inflamación, la confianza por fuente y por origen y las estadísticas se guardan en la tabla \`sangre\`; una fuente que mintió sigue siendo sospechosa tras reiniciar el servidor.

**Embeddings intercambiables:** \`EMBEDDINGS=lexico\` (por defecto, sin descargas) o \`EMBEDDINGS=onnx\` (modelo neuronal multilingüe local con ONNX Runtime, \`requirements-onnx.txt\`); si el modelo no está, vuelve solo al léxico.

**Modelo 3D del humano:** \`modelo/humano/preparar_humano.py\` toma \`human_body_anatomy.glb\`, lo optimiza en Blender (1 M → 250 k polígonos), separa **una colección por órgano** (cerebro, corazón, pulmones, hígado, estómago, riñones, intestinos, vasos y las dos mitades del cuerpo: cristal y músculo) y \`modelo/humano/hornear_humano.py\` hornea la luz con Cycles **en los vértices** (el mapa UV original tiene caras apiladas: hornear a textura dejaba motas negras) y exporta \`frontend/src/assets/humano.glb\` (Draco + textura original de 4096 px en WebP, ~4 MB). En la web se ve como textura × luz horneada, sin luces en tiempo real.

---

## Declaración de Código Abierto, Modelos, APIs y Herramientas

En cumplimiento con las reglas de la competencia, declaramos todos los frameworks, librerías open-source, APIs y herramientas utilizados:

- **Backend (Python 3.11+):**
  - \`FastAPI\` y \`Uvicorn\` (servidor ASGI, API REST y WebSocket en tiempo real).
  - \`SQLite3\` (persistencia transaccional y auditable en \`backend/data/memoria.db\`).
  - \`NumPy\` (cálculo vectorial local y similitud de coseno para embeddings y anticuerpos).
  - \`Anthropic Python SDK\` (integración opcional con la API de **Claude**: \`claude-haiku-5-5\` para órganos y \`claude-opus-5-5\` para el agente, con fallback automático a motor local de reglas).
  - API de **Groq** (proveedor LLM por defecto si hay clave; modelos abiertos Llama) y \`pytest\` para las pruebas.${lineaExtrasBackend}
- **Frontend (JavaScript / ES Modules):**
  - \`React 19\` y \`Vite\` (interfaz reactiva y empaquetado).
  - \`Three.js\`, \`@react-three/fiber\`, \`@react-three/drei\` y \`@react-three/postprocessing\` (recreación procedural 3D del cuerpo humano, órganos, venas, partículas y shaders).
  - \`Zustand\` (gestión de estado reactivo sincronizado por WebSocket).
  - \`Lucide React\` y tipografías open-source \`Space Grotesk\` / \`JetBrains Mono\` (\`@fontsource\`).${lineaExtrasFrontend}
- **Datasets públicos (solo evaluación, no se distribuyen):** \`deepset/prompt-injections\` (Hugging Face, Apache-2.0) y \`LoCoMo\` (snap-research, uso de investigación).
- **3D:** \`Blender\` (preparación del modelo humano por script) y el modelo base \`human_body_anatomy.glb\`.
- **Automatización y validación:**
  - Workflow propio de análisis y actualización documental (\`scripts/actualizar_readme.mjs\`) y suite de pruebas de integridad (\`scripts/test_readme.mjs\`).
${contenidoNotas}`;

  validarContenidoReadme(md);
  return md;
}

const normLF = (s) => s.replace(/\r\n/g, '\n');

export function ejecutarWorkflow({ rootDir = ROOT, targetReadmePath = path.join(rootDir, 'README.md'), soloCheck = false } = {}) {
  const analisis = analizarProyecto(rootDir);
  const actual = fs.existsSync(targetReadmePath) ? fs.readFileSync(targetReadmePath, 'utf8') : '';
  const notasEquipo = extraerNotasEquipo(actual);
  let nuevoContenido = construirReadme(analisis, { notasEquipo });

  // Preservar el estilo de salto de línea (CRLF vs LF) del archivo existente para evitar diffs falsos en Git
  const usaCRLF = actual.includes('\r\n');
  if (usaCRLF) {
    nuevoContenido = normLF(nuevoContenido).replace(/\n/g, '\r\n');
  }

  let actualizado = false;
  if (!soloCheck) {
    if (normLF(actual) !== normLF(nuevoContenido)) {
      fs.writeFileSync(targetReadmePath, nuevoContenido, 'utf8');
      actualizado = true;
    }
  }
  return { analisis, nuevoContenido, targetReadmePath, actualizado, notasEquipo };
}

/**
 * Modo vigilancia en tiempo real (--watch)
 */
export function iniciarWatcher(rootDir = ROOT) {
  const rutasVigilar = [
    path.join(rootDir, 'backend'),
    path.join(rootDir, 'frontend', 'src'),
    path.join(rootDir, 'frontend', 'package.json'),
  ].filter((p) => fs.existsSync(p));

  let timer = null;
  const disparar = (evento, archivo) => {
    if (archivo && (archivo.includes('memoria.db') || archivo.includes('node_modules') || archivo.includes('.venv'))) {
      return;
    }
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      try {
        const res = ejecutarWorkflow({ rootDir });
        const ts = new Date().toLocaleTimeString();
        if (res.actualizado) {
          console.log(`[${ts}] [WATCH] Cambio detectado (${archivo || evento}) -> README.md actualizado y validado.`);
        } else {
          console.log(`[${ts}] [WATCH] Cambio detectado (${archivo || evento}) -> README.md ya está sincronizado.`);
        }
      } catch (err) {
        console.error(`[WATCH ERROR] No se sobrescribió README.md para evitar romperlo: ${err.message}`);
      }
    }, 400);
  };

  const inicial = ejecutarWorkflow({ rootDir });
  console.log(`[WATCH] Vigilando cambios en tiempo real sobre ${rutasVigilar.length} rutas de Corpus...`);
  console.log(`[WATCH] Estado inicial: ${inicial.analisis.organosDetectados.length} órganos, ${inicial.analisis.endpoints.length} endpoints.`);

  for (const r of rutasVigilar) {
    fs.watch(r, { recursive: fs.statSync(r).isDirectory() }, disparar);
  }
}

// Ejecución directa por CLI
if (process.argv[1] && path.resolve(process.argv[1]) === __filename) {
  const soloCheck = process.argv.includes('--check');
  const modoWatch = process.argv.includes('--watch');
  if (modoWatch) {
    iniciarWatcher(ROOT);
  } else {
    const resultado = ejecutarWorkflow({ soloCheck });
    if (soloCheck) {
      console.log(JSON.stringify(resultado.analisis, null, 2));
    } else {
      console.log(`[OK] Análisis completado (${resultado.analisis.organosDetectados.length} órganos, ${resultado.analisis.endpoints.length} endpoints).`);
      console.log(`[OK] Descripción del problema verificada: ${resultado.analisis.longitudDescripcion} caracteres (rango 150-300).`);
      console.log(`[OK] README ${resultado.actualizado ? 'actualizado' : 'verificado (sin cambios pendientes)'} en: ${resultado.targetReadmePath}`);
    }
  }
}
