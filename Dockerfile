# Imagen única para los tres servicios (bróker, activo simulado y gemelo); docker-compose.yml elige el
# comando de cada uno. Python 3.11 como en desarrollo; dependencias fijadas en requirements.lock.
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends netcat-openbsd openssl curl \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.lock pyproject.toml ./
# WNTR 1.5.0 no publica rueda para Linux ARM64 (p. ej. Docker en Apple Silicon): se compila y necesita g++.
# El compilador se instala solo para este paso y se retira después (imagen más pequeña).
# Además, WNTR solo incluye la biblioteca EPANET para Linux x86-64 (no carga en ARM64). Si no carga, compilamos EPANET 2.2 (versión de
# código 20200, la misma que usamos en macOS) desde el repositorio oficial de OpenWaterAnalytics, con SHA-256 fijado.
ARG EPANET_SHA256=0deffd034363fd7cf4275fff0a795c88a0eae1ce964c7f4fb95de8a38b892b1b
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake \
    && pip install -r requirements.lock \
    && LIB=$(python -c "import wntr, os; print(os.path.join(os.path.dirname(wntr.__file__), 'epanet', 'libepanet', 'linux-x64'))") \
    && if ! python -c "from wntr.epanet.toolkit import ENepanet; ENepanet()" 2>/dev/null; then \
         curl -fsSL -o /tmp/epanet.tgz https://github.com/OpenWaterAnalytics/EPANET/archive/refs/tags/v2.2.tar.gz \
         && echo "$EPANET_SHA256  /tmp/epanet.tgz" | sha256sum -c - \
         && tar -xzf /tmp/epanet.tgz -C /tmp && cmake -S /tmp/EPANET-2.2 -B /tmp/epb -DCMAKE_BUILD_TYPE=Release \
         && cmake --build /tmp/epb --target epanet2 -j \
         && mkdir -p "$LIB" && cp "$(find /tmp/epb -name 'libepanet2.so' | head -1)" "$LIB/libepanet22.so" \
         && rm -rf /tmp/epanet.tgz /tmp/EPANET-2.2 /tmp/epb; fi \
    && python -c "import ctypes; from wntr.epanet.toolkit import ENepanet; v = ctypes.c_int(); ENepanet().ENlib.ENgetversion(ctypes.byref(v)); print('EPANET', v.value); assert v.value == 20200" \
    && apt-get purge -y build-essential cmake && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*
COPY . .
# EPANET (Linux) crea sus ficheros temporales en el directorio de trabajo: el usuario sin privilegios debe poder escribir en /app
RUN pip install --no-deps -e . && useradd -m -u 10001 aquatwin && mkdir -p data/lake config/secretos run \
    && chown -R aquatwin /app
USER aquatwin
EXPOSE 8765 8766 1883 8883
CMD ["python", "-m", "uvicorn", "--app-dir", "backend/app", "aquatwin.api.main:app", "--host", "0.0.0.0", "--port", "8765"]
