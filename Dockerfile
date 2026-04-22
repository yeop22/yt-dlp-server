# Python 3.12 + ffmpeg (yt-dlp 비디오/오디오 병합용)
FROM python:3.12-slim

# ffmpeg 설치
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# Shell form CMD — ${PORT} 를 런타임에 expand (Railway 가 주입)
CMD uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}
