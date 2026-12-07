---
description: Analiza el código fuente de Corpus (ORGANISMO), actualiza README.md con las métricas y reglas del repositorio y ejecuta los tests de integridad del README.
---

# Workflow de análisis y actualización automática de `README.md`

Este workflow mantiene `README.md` sincronizado automáticamente con el código fuente (`backend/` y `frontend/`) y con las reglas del repositorio, validando con pruebas automatizadas que la estructura nunca se rompa.

## Pasos

1. **Analizar el estado actual del proyecto (Fase 1 - solo lectura):**
   ```powershell
   & "C:\Program Files\nodejs\node.exe" scripts/actualizar_readme.mjs --check
   ```

2. **Actualizar `README.md` automáticamente (Fase 2 - escritura):**
   ```powershell
   & "C:\Program Files\nodejs\node.exe" scripts/actualizar_readme.mjs
   ```

3. **Ejecutar el test de validación e integridad de `README.md`:**
   ```powershell
   & "C:\Program Files\nodejs\node.exe" scripts/test_readme.mjs
   ```
