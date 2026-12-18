FROM node:20-slim AS node_base

FROM python:3.11-slim

WORKDIR /app

# Copy Node.js 20 runtime & npm into Python image
COPY --from=node_base /usr/local/bin/node /usr/local/bin/
COPY --from=node_base /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# Install FFmpeg, libsndfile, and espeak-ng required for audio processing and Kokoro phonemizer
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsndfile1 \
    espeak-ng \
    && rm -rf /var/lib/apt/lists/*

# Install Python backend dependencies
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Install and build Next.js frontend
COPY frontend/package.json frontend/package-lock.json* /app/frontend/
RUN cd /app/frontend && npm install
COPY frontend /app/frontend
RUN cd /app/frontend && npm run build

# Copy backend source and unified launcher
COPY backend /app/backend
COPY start_all.py /app/start_all.py

EXPOSE 3000

CMD ["python3", "/app/start_all.py"]
