# Python 3.12 + ffmpeg (비디오/오디오 병합용)
FROM python:3.12-slim

# ffmpeg 설치 — yt-dlp 가 비디오+오디오 병합에 사용
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 의존성 먼저 복사 (캐시 활용)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 앱 코드
COPY app.py .

# Railway 가 PORT 환경변수 주입
ENV PORT=8000
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app:app --host 0.0.0.0 --port $PORT"]
