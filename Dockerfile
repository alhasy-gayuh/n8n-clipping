FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
 && rm -rf /var/lib/apt/lists/*

RUN curl -L https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp \
    -o /usr/local/bin/yt-dlp \
 && chmod a+rx /usr/local/bin/yt-dlp

RUN pip install --no-cache-dir \
    fastapi \
    uvicorn[standard] \
    faster-whisper \
    openai-whisper \
    moviepy \
    pydub \
    numpy \
    pillow

WORKDIR /app

COPY reaction_pipeline.py /app/reaction_pipeline.py
COPY reaction_worker_api.py /app/reaction_worker_api.py

CMD ["uvicorn", "reaction_worker_api:app", "--host", "0.0.0.0", "--port", "8000"]
