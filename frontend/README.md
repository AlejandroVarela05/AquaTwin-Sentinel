# Frontend (dashboard + parque 3D)

HTML + módulos ES sin paso de compilación (decisión D-15). Lo sirve FastAPI en `/`.
- `index.html` — 8 pestañas; mapa de importación de Three.js.
- `src/scene3d.js` — escena Three.js: parque de contexto (etiquetado «entorno contextual no simulado») y zona modelada con los IDs del `.inp`; estados por color **y** texto; partículas con velocidad ∝ Q/Q_diseño (escala cualitativa declarada); rayos X, bajo rendimiento, vistas.
- `src/app.js` — carga escenarios y series desde la API, laboratorio (`POST /api/simulate`), decisiones (`POST /api/decide`), AquaBot, tablas de normativa, fuentes y parámetros.
- `public/vendor/` — Three.js r170 (MIT) y Chart.js 4.4.6 (MIT) descargados del registro oficial de npm (SHA-256 en `assets/LICENCIAS.md`).
Parámetros de URL útiles: `?s=S03&t=180&view=slides&tab=hidraulica`.
