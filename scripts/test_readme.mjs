#!/usr/bin/env node
/**
 * Suite de pruebas automatizadas para el workflow de actualización de README.md.
 *
 * Verifica que el análisis del proyecto y la generación/actualización de README.md
 * nunca rompan la estructura, los límites de caracteres, las palabras clave,
 * las métricas del benchmark ni el trabajo colaborativo cuando los
 * compañeros suban o modifiquen código desde Claude Code o Git.
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  analizarProyecto,
  construirReadme,
  ejecutarWorkflow,
  extraerNotasEquipo,
  validarContenidoReadme,
} from './actualizar_readme.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');

const pruebas = [];
function test(nombre, fn) {
  pruebas.push({ nombre, fn });
}

// 1. Prueba de la Fase 1 (Análisis flexible ante nuevos órganos o rutas de compañeros)
test('Fase 1 (Análisis): detecta los órganos base (>=7), endpoints y dependencias sin fallar si agregan más', () => {
  const analisis = analizarProyecto(ROOT);

  assert.ok(
    analisis.organosDetectados.length >= 7,
    `Se esperaban al menos 7 módulos de órganos, encontrados: ${analisis.organosDetectados.join(', ')}`
  );
  for (const organoBase of ['boca.py', 'cerebro.py', 'corazon.py', 'estomago.py', 'ganglios.py', 'higado.py', 'rinones.py']) {
    assert.ok(
      analisis.organosDetectados.includes(organoBase),
      `Falta el órgano base ${organoBase} en backend/app/organos/`
    );
  }

  assert.ok(analisis.endpoints.length >= 15, `Se esperaban al menos 15 rutas en main.py, encontradas: ${analisis.endpoints.length}`);
  assert.ok(analisis.endpoints.some((e) => e.ruta === '/api/mensaje' && e.metodo === 'POST'));
  assert.ok(analisis.endpoints.some((e) => e.ruta === '/api/benchmark' && e.metodo === 'POST'));
  assert.ok(analisis.endpoints.some((e) => e.ruta === '/ws' && e.metodo === 'WEBSOCKET'));
});

// 2. Prueba del límite de caracteres del resumen del problema (150 a 300 caracteres)
test('Requisito de la competencia: la definición breve del problema tiene entre 150 y 300 caracteres y bloquea valores inválidos', () => {
  const analisis = analizarProyecto(ROOT);
  const md = construirReadme(analisis);

  const match = md.match(/<!-- PROBLEM_SUMMARY_START -->\s*>\s*(.+?)\s*<!-- PROBLEM_SUMMARY_END -->/s);
  assert.ok(match, 'El README debe incluir el bloque delimitado PROBLEM_SUMMARY_START / PROBLEM_SUMMARY_END');

  const resumen = match[1].trim();
  assert.ok(
    resumen.length >= 150 && resumen.length <= 300,
    `El resumen del problema debe medir entre 150 y 300 caracteres (actual: ${resumen.length})`
  );

  assert.throws(
    () => construirReadme({ ...analisis, descripcionProblema: 'Demasiado corto', longitudDescripcion: 15 }),
    /entre 150 y 300 caracteres/,
    'El generador debe rechazar descripciones menores a 150 caracteres para no romper la regla'
  );
});

// 3. Prueba de los 6 ejes y palabras clave obligatorias de los jueces
test('Cobertura de los 6 ejes de memoria IA y palabras clave de los jueces', () => {
  const md = construirReadme(analizarProyecto(ROOT));

  const palabrasClaveObligatorias = [
    'Almacenamiento sin ruido',
    'Organización (Episódica vs. Semántica)',
    'memoria episódica',
    'memoria semántica',
    'hipocampo',
    'corteza',
    'Actualización ante cambios',
    'Recuperación selectiva consciente del contexto',
    'Resistencia a la desinformación y memoria compartida',
    'cuarentena retroactiva',
    'Olvido inteligente (decaimiento, consolidación y compresión)',
    'decaimiento',
    'consolidación',
    'compresión',
  ];

  for (const kw of palabrasClaveObligatorias) {
    assert.ok(md.includes(kw), `Falta la palabra clave obligatoria en README.md: "${kw}"`);
  }
});

// 4. Prueba de evidencias y tabla de métricas del Benchmark A / B / C
test('Evidencias y métricas: incluye la tabla de resultados del Benchmark A / B / C completa', () => {
  const md = construirReadme(analizarProyecto(ROOT));

  assert.ok(md.includes('A · Memoria plana'), 'Falta columna A · Memoria plana en el benchmark');
  assert.ok(md.includes('B · Órganos aislados'), 'Falta columna B · Órganos aislados en el benchmark');
  assert.ok(md.includes('C · Organismo completo'), 'Falta columna C · Organismo completo en el benchmark');
  assert.ok(md.includes('**100 %**'), 'Falta métrica 100 % en el benchmark');
  assert.ok(md.includes('**0 / 8**'), 'Falta métrica 0 / 8 de recuerdos sutiles activos');
  assert.ok(md.includes('**243**'), 'Falta métrica de 243 tokens tras consolidación');
});

// 5. Prueba de declaración obligatoria de código abierto, modelos, APIs y herramientas
test('Regla de código abierto: declara todas las tecnologías, modelos y librerías de backend y frontend', () => {
  const md = construirReadme(analizarProyecto(ROOT));

  const tecnologiasDeclaradas = [
    'Declaración de Código Abierto, Modelos, APIs y Herramientas',
    'FastAPI',
    'Uvicorn',
    'SQLite3',
    'NumPy',
    'Claude',
    'claude-haiku-5-5',
    'claude-opus-5-5',
    'React 19',
    'Vite',
    'Three.js',
    '@react-three/fiber',
    '@react-three/drei',
    '@react-three/postprocessing',
    'Zustand',
    'Lucide React',
  ];

  for (const tech of tecnologiasDeclaradas) {
    assert.ok(md.includes(tech), `Falta declarar la tecnología/herramienta en el README: "${tech}"`);
  }
});

// 6. Prueba de integridad estructural Markdown, sincronización de archivos e idempotencia
test('Integridad Markdown e idempotencia: no deja bloques sin cerrar, referencias rotas ni diferencias entre corridas', () => {
  const tmpFile = path.join(os.tmpdir(), `readme_test_${Date.now()}.md`);
  try {
    const corrida1 = ejecutarWorkflow({ rootDir: ROOT, targetReadmePath: tmpFile });
    const contenido1 = fs.readFileSync(tmpFile, 'utf8');

    const corrida2 = ejecutarWorkflow({ rootDir: ROOT, targetReadmePath: tmpFile });
    const contenido2 = fs.readFileSync(tmpFile, 'utf8');

    assert.equal(corrida1.actualizado, true, 'La primera escritura sobre archivo nuevo debe marcar actualizado=true');
    assert.equal(corrida2.actualizado, false, 'La segunda corrida sin cambios no debe reescribir el archivo en disco (actualizado=false)');
    assert.equal(contenido1, contenido2, 'Dos ejecuciones consecutivas del workflow deben producir exactamente el mismo README.md');

    assert.throws(
      () => validarContenidoReadme(contenido1 + '\n```python\nsin cerrar'),
      /desbalanceados/,
      'validarContenidoReadme debe bloquear un README con bloques de código sin cerrar'
    );
    assert.throws(
      () => validarContenidoReadme(contenido1.replace('## Arquitectura', '## Otra cosa')),
      /Falta la sección obligatoria/,
      'validarContenidoReadme debe bloquear un README si falta una sección obligatoria'
    );

    const cercasCodigo = (contenido1.match(/```/g) || []).length;
    assert.equal(cercasCodigo % 2, 0, `Los bloques de código (\`\`\`) están desbalanceados: ${cercasCodigo}`);

    for (const mod of ['organismo.py', 'sangre.py', 'agente.py', 'llm.py', 'escenarios.py', 'benchmark.py']) {
      assert.ok(contenido1.includes(mod), `El árbol de arquitectura debe mencionar ${mod}`);
      assert.ok(
        fs.existsSync(path.join(ROOT, 'backend', 'app', mod)),
        `El archivo mencionado en el README no existe en disco: backend/app/${mod}`
      );
    }
  } finally {
    if (fs.existsSync(tmpFile)) {
      fs.unlinkSync(tmpFile);
    }
  }
});

// 7. Prueba de workflows de subida (GitHub Actions, Git Hooks y Claude Code no bloqueante)
test('Workflows de subida y Claude Code: GitHub Action, CLAUDE.md, comando /actualizar-readme y hooks seguros están íntegros', () => {
  const archivosWorkflow = [
    '.github/workflows/actualizar-readme.yml',
    'CLAUDE.md',
    '.claude/commands/actualizar-readme.md',
    '.claude/settings.json',
    '.githooks/pre-commit',
    '.githooks/pre-push',
    'scripts/instalar_hooks.mjs',
  ];

  for (const rel of archivosWorkflow) {
    const full = path.join(ROOT, rel);
    assert.ok(fs.existsSync(full), `Falta el archivo de workflow para el equipo: ${rel}`);
    const txt = fs.readFileSync(full, 'utf8');
    assert.ok(txt.length > 20, `El archivo ${rel} está vacío o incompleto`);
  }

  const ghAction = fs.readFileSync(path.join(ROOT, '.github/workflows/actualizar-readme.yml'), 'utf8');
  assert.ok(ghAction.includes('node scripts/actualizar_readme.mjs --check'), 'El GitHub Action debe ejecutar la Fase 1 (--check)');
  assert.ok(ghAction.includes('node scripts/actualizar_readme.mjs'), 'El GitHub Action debe ejecutar la Fase 2 (actualización)');
  assert.ok(ghAction.includes('node scripts/test_readme.mjs'), 'El GitHub Action debe ejecutar la Fase 3 (tests)');
  assert.ok(ghAction.includes('--ignore-space-at-eol'), 'El GitHub Action debe ignorar diferencias de CRLF/LF para evitar commits innecesarios');

  const claudeSettings = JSON.parse(fs.readFileSync(path.join(ROOT, '.claude/settings.json'), 'utf8'));
  assert.ok(
    claudeSettings.hooks && claudeSettings.hooks.PostToolUse,
    'El hook de .claude/settings.json debe ser PostToolUse no bloqueante para no trabar la terminal de los compañeros'
  );
  assert.equal(
    claudeSettings.hooks.PreToolUse,
    undefined,
    'No debe haber PreToolUse bloqueante sobre Bash en .claude/settings.json'
  );
});

// 8. Prueba de simulación de cambios de compañeros (notas manuales, CRLF y nuevas librerías)
test('Simulación de trabajo en equipo: preserva notas de compañeros, maneja CRLF/LF y auto-declara librerías nuevas', () => {
  const tmpFile = path.join(os.tmpdir(), `readme_team_${Date.now()}.md`);
  try {
    // 1. Simular que un compañero escribió notas/enlaces manuales con saltos de línea Windows (CRLF)
    const analisisBase = analizarProyecto(ROOT);
    const notaCompanero = '## Equipo y Video de Presentación\n- Video demo: https://youtu.be/demo-organismo\n- Integrantes: Equipo Corpus';
    const inicialConNota = construirReadme(analisisBase, { notasEquipo: notaCompanero }).replace(/\n/g, '\r\n');
    fs.writeFileSync(tmpFile, inicialConNota, 'utf8');

    assert.equal(extraerNotasEquipo(inicialConNota), notaCompanero, 'Debe extraer intactas las notas personalizadas del compañero');

    // 2. Ejecutar el workflow sobre ese archivo con CRLF: debe conservar la nota y no marcar diff falso
    const corrida = ejecutarWorkflow({ rootDir: ROOT, targetReadmePath: tmpFile });
    assert.equal(corrida.actualizado, false, 'No debe marcar actualizado=true cuando solo difiere en CRLF vs LF');
    const resultadoEnDisco = fs.readFileSync(tmpFile, 'utf8');
    assert.ok(resultadoEnDisco.includes('https://youtu.be/demo-organismo'), 'Debe conservar el enlace/nota que agregó el compañero');
    assert.ok(resultadoEnDisco.includes('\r\n'), 'Debe preservar el estilo CRLF del archivo existente');

    // 3. Simular que un compañero instaló nuevas librerías en backend y frontend
    const analisisConNuevasLibs = {
      ...analisisBase,
      dependencias: {
        ...analisisBase.dependencias,
        backend: [...analisisBase.dependencias.backend, 'httpx>=0.27'],
        frontend: [...analisisBase.dependencias.frontend, '@pixiv/three-vrm'],
      },
    };
    const mdConNuevasLibs = construirReadme(analisisConNuevasLibs);
    assert.ok(mdConNuevasLibs.includes('httpx>=0.27'), 'Debe declarar automáticamente nuevas librerías añadidas a backend/requirements.txt');
    assert.ok(mdConNuevasLibs.includes('@pixiv/three-vrm'), 'Debe declarar automáticamente nuevas librerías añadidas a frontend/package.json');
  } finally {
    if (fs.existsSync(tmpFile)) {
      fs.unlinkSync(tmpFile);
    }
  }
});

// Ejecutor compatible con `node scripts/test_readme.mjs`
async function correrSuite() {
  let pasadas = 0;
  let fallidas = 0;
  console.log('=== Ejecutando tests de actualización e integridad de README.md ===\n');
  for (const { nombre, fn } of pruebas) {
    try {
      await fn();
      pasadas++;
      console.log(`  [PASS] ${nombre}`);
    } catch (err) {
      fallidas++;
      console.error(`  [FAIL] ${nombre}`);
      console.error(`         ${err.message}`);
    }
  }
  console.log(`\nResultado: ${pasadas}/${pruebas.length} pruebas superadas.`);
  if (fallidas > 0) {
    process.exit(1);
  }
}

correrSuite();
