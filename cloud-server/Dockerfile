FROM rust:1.88-bookworm AS engine-build
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
RUN git init /opt/chimera \
    && cd /opt/chimera \
    && git remote add origin https://github.com/jamesondh/chimera-vocal-synth.git \
    && git fetch --depth 1 origin 720b2412a8bd7bef329e9a6408f6fde0c2cab8b7 \
    && git checkout --detach FETCH_HEAD
WORKDIR /opt/chimera
RUN cargo build --release -p chimera-cli && cp target/release/chimera /usr/local/bin/chimera && rm -rf target

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates ffmpeg && rm -rf /var/lib/apt/lists/*
COPY --from=engine-build /opt/chimera /opt/chimera
COPY --from=engine-build /usr/local/bin/chimera /usr/local/bin/chimera
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
ENV CHIMERA_ROOT=/opt/chimera CHIMERA_BIN=/usr/local/bin/chimera PORT=7860 RENDER_TIMEOUT=300 MAX_CHARS=5000
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port ${PORT:-7860}"]
