# Quickstart

Probado en macOS 27 (Apple Silicon) con Python 3.11.5 y en contenedores **Linux ARM64** (Docker, Python 3.11). Ojo: WNTR 1.5.0 solo trae la biblioteca EPANET para macOS, Linux **x86-64** y Windows. En Linux ARM64 hay que compilar EPANET 2.2 (el `Dockerfile` lo hace solo). No lo hemos probado en Windows.

1. **Entorno**
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.lock
   .venv/bin/pip install -e .
   .venv/bin/python -m playwright install chromium   # solo para PDF y capturas
   ```
   (En Windows: `.venv\Scripts\python` en lugar de `.venv/bin/python`.)
2. **Regenerar todo desde las simulaciones** (~3 min): `.venv/bin/python scripts/run_validation.py`
3. **Pruebas:** `.venv/bin/python -m pytest` → 105 pasadas.
4. **Gemelo en vivo (sistema completo):** desde la carpeta del proyecto (`cd ~/Documents/Proyecto_final_gemelos/AquaTwin-Sentinel`), `./scripts/arrancar_todo.sh`; o doble clic en `Preparar_demo.command` (genera las credenciales la primera vez). Gemelo: http://127.0.0.1:8765, pestaña «0 · En vivo». Panel del activo simulado: http://127.0.0.1:8766. Maqueta: http://127.0.0.1:8765/maqueta.html. Token del operador: `config/secretos/credenciales.env` (`API_TOKEN_OPERADOR`). Parada: `./scripts/parar_todo.sh`. Solo análisis (sin MQTT): `./scripts/run_local.sh`.
   - Prueba de extremo a extremo: `.venv/bin/python scripts/prueba_extremo_a_extremo.py` (~8 min).
   - Recalibración: `.venv/bin/python scripts/campana_calibracion.py` (~5 min).
   - Copia y restauración: `./scripts/copia_seguridad.sh` · `./scripts/restaurar.sh <fichero>`.
   - Con Docker (probado: Linux ARM64, desarrollo y producción con TLS): `docker compose up -d --build` y ver `docs/cap7/07_DESPLIEGUE_Y_OPERACION.md`.
5. **Informes y presentación:** `.venv/bin/python reports/build_reports.py`, `.venv/bin/python scripts/generar_matrices.py && .venv/bin/python reports/build_doc_tecnica.py` y `.venv/bin/python presentation/build_presentation.py`.
6. **Capturas** (con el servidor en marcha): `.venv/bin/python scripts/capture_screens.py`.
7. **AquaBot con LLM (opcional):** copiar `.env.example`, exportar `AQUABOT_LLM=1` y una credencial autorizada de Anthropic; sin ellas funciona en modo offline.

Solo el modelo: `.venv/bin/python model/generar_modelo.py` escribe `model/base_aquatwin.inp`, que también se abre en la interfaz gráfica de EPANET 2.2.
