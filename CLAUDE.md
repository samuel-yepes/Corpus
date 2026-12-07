# Guía para Claude Code · Proyecto ORGANISMO (Corpus)

Este repositorio implementa **ORGANISMO · Memoria viva para agentes de IA** (`backend/` en FastAPI + SQLite + NumPy + Claude API con fallback local, y `frontend/` en React 19 + Three.js / R3F + Zustand).

## Regla obligatoria antes de hacer `git commit` o `git push`

El archivo `README.md` se genera, sincroniza y valida automáticamente a partir del código fuente real y las reglas del repositorio. **Nunca edites ni subas cambios que desincronicen o rompan `README.md`.**

Cada vez que agregues o modifiques archivos en `backend/` o `frontend/`, o antes de ejecutar `git commit` / `git push`:

1. **Activa los Git hooks del repositorio (una sola vez por clon):**
   ```bash
   node scripts/instalar_hooks.mjs
   ```
2. **Analiza el proyecto y actualiza `README.md` automáticamente:**
   ```bash
   node scripts/actualizar_readme.mjs
   ```
3. **Ejecuta la suite de pruebas del `README.md` (debe dar 100 % PASS):**
   ```bash
   node scripts/test_readme.mjs
   ```
4. Si `README.md` cambió, inclúyelo en tu commit (`git add README.md`).

También puedes usar el comando slash **`/actualizar-readme`** en Claude Code en cualquier momento.
